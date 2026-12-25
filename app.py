from contextlib import contextmanager
from datetime import date, datetime, timedelta, timezone
import hashlib
from html import escape
import json
import math
import os
from pathlib import Path
import re
import secrets
import sqlite3
import time
import urllib.parse
import urllib.request

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import JSONResponse
from fastapi.exception_handlers import http_exception_handler as default_http_exception_handler
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from data_pipeline import dataset_version_bytes, normalize_text
from seed import STATE_COVER_IMAGES, seed

ROOT = Path(__file__).resolve().parent
MONTH_NAMES = ('January', 'February', 'March', 'April', 'May', 'June',
               'July', 'August', 'September', 'October', 'November', 'December')
IST = timezone(timedelta(hours=5, minutes=30))
SITE_URL = os.getenv('SITE_URL', 'https://traveling-ketch.vercel.app').rstrip('/')
UNKNOWN_VALUE = 'Not yet documented.'


def is_documented(value):
    """True when an editorial field has a sourced value rather than a sentinel."""
    return bool(value) and value.strip() != UNKNOWN_VALUE


IMAGE_MANIFEST_PATH = ROOT / 'data' / 'image-manifest.json'
try:
    IMAGE_MANIFEST = json.loads(IMAGE_MANIFEST_PATH.read_text(encoding='utf-8')) if IMAGE_MANIFEST_PATH.exists() else {}
except (OSError, ValueError):
    IMAGE_MANIFEST = {}

CARD_SIZES = '(max-width: 640px) 92vw, (max-width: 1100px) 46vw, 30vw'
GALLERY_SIZES = '(max-width: 760px) 100vw, 68vw'
MARQUEE_SIZES = '260px'


def image_variants(src):
    """Return manifest (width, height, variants) for an indexed /assets/ path."""
    if not isinstance(src, str) or not src.startswith('/assets/'):
        return None
    return IMAGE_MANIFEST.get(src.removeprefix('/assets/'))


def responsive_img(src, alt, *, loading='lazy', sizes=CARD_SIZES, eager=False, fetchpriority=''):
    """Emit intrinsic dimensions and additive WebP <picture> for indexed assets.

    Original JPEG/PNG paths stay in the dataset so image attribution records and
    existing URLs remain untouched; browsers with WebP support get smaller files.
    """
    safe_src = escape(src or '', quote=True)
    safe_alt = escape(alt or '', quote=True)
    attrs = f'loading="{"eager" if eager else loading}" decoding="async"'
    if fetchpriority:
        attrs += f' fetchpriority="{escape(fetchpriority, quote=True)}"'
    entry = image_variants(src)
    if entry:
        width, height, variants = entry
        attrs += f' width="{width}" height="{height}"'
        srcset = ', '.join(f'{escape(url, quote=True)} {vw}w' for vw, _vh, url in variants)
        return (
            f'<picture><source type="image/webp" srcset="{srcset}" sizes="{escape(sizes, quote=True)}">'
            f'<img src="{safe_src}" alt="{safe_alt}" {attrs}></picture>'
        )
    return f'<img src="{safe_src}" alt="{safe_alt}" {attrs}>'


def hero_background(src, prefix=''):
    """Prefer the 960w WebP derivative for CSS hero backgrounds when available."""
    safe_src = escape(src or '', quote=True)
    entry = image_variants(src)
    if entry and entry[2]:
        webp = escape(entry[2][-1][2], quote=True)
        return (
            f'url(\'{safe_src}\');background-image:{prefix}image-set('
            f'url(\'{webp}\') type(\'image/webp\'),url(\'{safe_src}\') type(\'image/jpeg\'))'
        )
    return f'url(\'{safe_src}\')'


# District slugs that predate the canonical directory naming.
DISTRICT_SLUG_ALIASES = {
    'chandigarh-district': 'chandigarh',
    'puducherry-district': 'puducherry',
    'lakshadweep-district': 'lakshadweep',
}


def india_today():
    """Calendar date used for festival status, in Indian Standard Time."""
    return datetime.now(IST).date()


def format_festival_range(starts_on, ends_on):
    if starts_on == ends_on:
        return starts_on.strftime('%d %b %Y')
    if (starts_on.year, starts_on.month) == (ends_on.year, ends_on.month):
        return f'{starts_on.day}–{ends_on.day} {starts_on.strftime("%b %Y")}'
    return f'{starts_on.strftime("%d %b %Y")} to {ends_on.strftime("%d %b %Y")}'


FESTIVAL_SOURCE_LABELS = {
    'official_festival': 'Official festival page ↗',
    'official_announcement': 'Official announcement ↗',
    'reference': 'Reference ↗',
    'state_tourism': 'State tourism site ↗',
}


def festival_source_label(item):
    """Label a festival link by what the linked page actually is."""
    return FESTIVAL_SOURCE_LABELS.get(item.get('source_kind') or '', 'Source ↗')


def festival_date_status(item, today=None):
    """Derive one status from deduplicated recorded dates, never from guesswork."""
    today = today or india_today()
    dated, seen = [], set()
    for occurrence in item.get('occurrences') or []:
        try:
            starts_on = date.fromisoformat(occurrence['starts_on'])
            ends_on = date.fromisoformat(occurrence['ends_on'])
        except (KeyError, TypeError, ValueError):
            continue
        if ends_on < starts_on:
            continue
        key = (starts_on.isoformat(), ends_on.isoformat(), occurrence.get('source_url', ''))
        if key in seen:
            continue
        seen.add(key)
        dated.append((starts_on, ends_on))

    def result(status, label, pair=None):
        info = {'status': status, 'label': label}
        if pair:
            info['starts_on'], info['ends_on'] = pair[0].isoformat(), pair[1].isoformat()
        return info

    if dated:
        ongoing = [pair for pair in dated if pair[0] <= today <= pair[1]]
        if ongoing:
            pair = min(ongoing, key=lambda value: value[1])
            return result('ongoing', f'Ongoing: {format_festival_range(*pair)}', pair)
        upcoming = [pair for pair in dated if pair[0] > today]
        if upcoming:
            pair = min(upcoming, key=lambda value: value[0])
            return result('upcoming', f'Upcoming: {format_festival_range(*pair)}', pair)
        past = [pair for pair in dated if pair[1] < today]
        if past:
            pair = max(past, key=lambda value: value[1])
            return result('past', f'Past confirmed date: {format_festival_range(*pair)}', pair)

    months_str = ', '.join(MONTH_NAMES[m - 1] for m in (item.get('months') or []) if 1 <= m <= 12)
    date_type = item.get('date_type')
    if months_str and date_type == 'lunar':
        return result('recurring', f'Typically in {months_str}; lunar calendar shifts annually')
    if months_str and date_type == 'fixed':
        return result('recurring', f'Observed in {months_str}; fixed season')
    if months_str:
        return result('recurring', f'Typically in {months_str}; dates vary annually')
    return result('undated', 'Recurring seasonal window; exact dates not announced')
DASH_CORRUPTION = re.compile(r'(?:–.){3,}–?')
PLACEHOLDER_ADDRESS = re.compile(r'^Check locally\b', re.I)

# Towns, cities and other area-style records are not single-sight attractions.
CATEGORY_BADGE_LABELS = {
    'heritage': 'Heritage', 'beach': 'Beaches', 'nature': 'Nature',
    'spiritual': 'Spiritual', 'culture': 'Culture', 'wildlife': 'Wildlife',
    'adventure': 'Adventure', 'landmark': 'Landmark',
    'town-and-regional-attraction': 'Town / locality',
    'local-attraction': 'Locality / area', 'city': 'City / town',
    'hill-station': 'Hill station', 'attraction': 'Attraction / area',
}
CATEGORY_FILTER_LABELS = {
    'heritage': '🏛 Heritage & Monuments', 'nature': '🌿 Nature & Gardens',
    'culture': '🎨 Culture & City', 'spiritual': '🙏 Spiritual',
    'beach': '🏖 Beaches', 'wildlife': '🦁 Wildlife',
    'adventure': '🧗 Adventure', 'landmark': '🏟 Landmarks',
    'town-and-regional-attraction': '🏙 Towns & localities',
    'local-attraction': '🏙 Localities & areas', 'city': '🏙 Cities & towns',
    'hill-station': '⛰ Hill stations', 'attraction': '📍 General attractions',
}


def repair_dash_corruption(value):
    """Remove en-dashes inserted between every character by the legacy import."""
    return DASH_CORRUPTION.sub(lambda match: match.group().replace('–', ''), value) if value else value


def repair_odisha_records(db):
    """Persistently repair all display text in stale Odisha database records."""
    for table, columns, where, params in (
        ('regions', ('name', 'description'), 'id=?', (21,)),
        ('districts', ('name', 'description', 'food_notes'), 'region_id=?', (21,)),
        (
            'places',
            ('name', 'description', 'how_to_reach', 'practical_notes', 'entry_fee', 'address'),
            'district_id IN (SELECT id FROM districts WHERE region_id=?)',
            (21,),
        ),
    ):
        selected_columns = ', '.join(
            ('id', 'region_id', *columns) if table == 'districts' else ('id', *columns)
        )
        records = db.execute(f'SELECT {selected_columns} FROM {table} WHERE {where}', params).fetchall()
        for record in records:
            corrected = {column: repair_dash_corruption(record[column]) for column in columns}
            update_columns = [column for column in columns if corrected[column] != record[column]]
            # Old imports can coexist with a correctly named district. Preserve
            # the record in that case; its name is still normalized on response.
            if table == 'districts' and 'name' in update_columns:
                duplicate = db.execute(
                    'SELECT 1 FROM districts WHERE region_id=? AND name=? AND id != ?',
                    (record['region_id'], corrected['name'], record['id']),
                ).fetchone()
                if duplicate:
                    update_columns.remove('name')
            if update_columns:
                assignments = ', '.join(f'{column}=?' for column in update_columns)
                db.execute(
                    f'UPDATE {table} SET {assignments} WHERE id=?',
                    (*[corrected[column] for column in update_columns], record['id']),
                )


def repair_display_text(items, fields):
    """Normalize legacy text before it reaches an API or rendered page."""
    for item in items:
        for field in fields:
            if item.get(field):
                item[field] = normalize_text(item[field])
    return items


def collapse_address_repeats(address):
    """Drop adjacent repeated segments such as "Namsai, Namsai"."""
    parts = []
    for part in address.split(','):
        cleaned = part.strip()
        if cleaned and (not parts or cleaned.casefold() != parts[-1].casefold()):
            parts.append(cleaned)
    return ', '.join(parts)


def display_location(item):
    """Show a real address when present, otherwise the verified district/state."""
    address = collapse_address_repeats((item.get('address') or '').strip())
    if address and not PLACEHOLDER_ADDRESS.match(address):
        return address
    district = (item.get('district') or '').strip()
    state = (item.get('state') or '').strip()
    if district and state and district.casefold() != state.casefold():
        return f'{district}, {state}'
    return district or state or ''


CORRECTION_FIELDS = (
    'description', 'how_to_reach', 'practical_notes', 'entry_fee',
    'address', 'accessibility_notes', 'accommodation_notes',
)

WEATHER_CODES = {
    0: 'Clear sky', 1: 'Mainly clear', 2: 'Partly cloudy', 3: 'Overcast',
    45: 'Fog', 48: 'Depositing rime fog', 51: 'Light drizzle', 53: 'Moderate drizzle',
    55: 'Dense drizzle', 56: 'Light freezing drizzle', 57: 'Dense freezing drizzle',
    61: 'Slight rain', 63: 'Moderate rain', 65: 'Heavy rain',
    66: 'Light freezing rain', 67: 'Heavy freezing rain',
    71: 'Slight snowfall', 73: 'Moderate snowfall', 75: 'Heavy snowfall', 77: 'Snow grains',
    80: 'Slight rain showers', 81: 'Moderate rain showers', 82: 'Violent rain showers',
    85: 'Slight snow showers', 86: 'Heavy snow showers',
    95: 'Thunderstorm', 96: 'Thunderstorm with slight hail', 99: 'Thunderstorm with heavy hail',
}


def weather_condition(code):
    return WEATHER_CODES.get(code, 'Conditions unavailable')


def correction_form_html(slug):
    labels = {
        'description': 'Description', 'how_to_reach': 'How to reach',
        'practical_notes': 'Practical notes', 'entry_fee': 'Entry fee',
        'address': 'Address', 'accessibility_notes': 'Accessibility notes',
        'accommodation_notes': 'Accommodation notes',
    }
    options = ''.join(
        f'<option value="{escape(field)}">{escape(label)}</option>'
        for field, label in labels.items()
    )
    return f'''<details class="correction-panel"><summary>Suggest a correction</summary><form id="correction-form" data-slug="{escape(slug, quote=True)}"><p class="notice">Submit a specific change with a source link. Edits are reviewed before publication; nothing here changes the page instantly.</p><label>Field<select name="field" required>{options}</select></label><label>Suggested text<textarea name="value" rows="3" maxlength="2000" required></textarea></label><label>Why this is wrong (optional)<textarea name="reason" rows="2" maxlength="500"></textarea></label><label>Source URL (optional)<input type="url" name="source_url" maxlength="500" placeholder="https://..."></label><div class="correction-honeypot" aria-hidden="true" inert><label>Leave this blank<input type="text" name="website" tabindex="-1" autocomplete="off"></label></div><button class="button" type="submit">Submit correction</button><p class="correction-status" role="status" aria-live="polite"></p></form></details>'''


def create_app(database_path=None):
    # Vercel preserves /tmp for warm instances across deployments. Version the
    # temporary database from its seed inputs so corrected source data cannot
    # coexist with a stale database created by an older deployment.
    data_version = hashlib.sha256(
        (ROOT / 'schema.sql').read_bytes()
        + (ROOT / 'seed.py').read_bytes()
        + dataset_version_bytes()
    ).hexdigest()[:12]
    default_path = (
        Path(f'/tmp/india-explorer-{data_version}.sqlite3')
        if os.getenv('VERCEL')
        else ROOT / 'data' / 'explorer.sqlite3'
    )
    path = Path(database_path or os.getenv('INDIA_EXPLORER_DB_PATH', default_path))
    path.parent.mkdir(parents=True, exist_ok=True)
    weather_cache = {}

    @contextmanager
    def connection():
        db = sqlite3.connect(path)
        db.row_factory = sqlite3.Row
        db.execute('PRAGMA foreign_keys=ON')
        try:
            yield db
        finally:
            db.close()

    with connection() as db:
        db.executescript((ROOT / 'schema.sql').read_text(encoding='utf-8'))
        region_columns = {row[1] for row in db.execute('PRAGMA table_info(regions)')}
        place_columns = {row[1] for row in db.execute('PRAGMA table_info(places)')}
        heritage_columns = {row[1] for row in db.execute('PRAGMA table_info(heritage_sites)')}
        festival_columns = {row[1] for row in db.execute('PRAGMA table_info(festivals)')}
        if 'cover_image_url' not in region_columns:
            db.execute("ALTER TABLE regions ADD COLUMN cover_image_url TEXT NOT NULL DEFAULT ''")
        if 'image_url' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN image_url TEXT NOT NULL DEFAULT ''")
        if 'entry_fee' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN entry_fee TEXT NOT NULL DEFAULT ''")
        if 'address' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN address TEXT NOT NULL DEFAULT ''")
        if 'accessibility_status' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN accessibility_status TEXT NOT NULL DEFAULT 'unknown'")
        if 'accessibility_notes' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN accessibility_notes TEXT NOT NULL DEFAULT ''")
        if 'accommodation_notes' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN accommodation_notes TEXT NOT NULL DEFAULT ''")
        if 'accommodation_source_url' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN accommodation_source_url TEXT NOT NULL DEFAULT ''")
        if 'accommodation_verified_at' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN accommodation_verified_at TEXT")
        if 'canonical_slug' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN canonical_slug TEXT")
        if 'duplicate_group' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN duplicate_group TEXT")
        if 'is_canonical' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN is_canonical INTEGER NOT NULL DEFAULT 1")
        if 'duplicate_note' not in place_columns:
            db.execute("ALTER TABLE places ADD COLUMN duplicate_note TEXT NOT NULL DEFAULT ''")
        if 'source_kind' not in festival_columns:
            db.execute("ALTER TABLE festivals ADD COLUMN source_kind TEXT NOT NULL DEFAULT ''")
        db.execute('''CREATE TABLE IF NOT EXISTS place_images (
            id INTEGER PRIMARY KEY,
            place_id INTEGER NOT NULL REFERENCES places(id) ON DELETE CASCADE,
            image_url TEXT NOT NULL,
            alt_text TEXT NOT NULL,
            source_page TEXT NOT NULL,
            sort_order INTEGER NOT NULL DEFAULT 0,
            UNIQUE(place_id, image_url)
        )''')
        if 'designation' not in heritage_columns:
            db.execute("ALTER TABLE heritage_sites ADD COLUMN designation TEXT NOT NULL DEFAULT 'world_heritage_site'")
        with db:
            # INSERT OR IGNORE makes this safe for the original two-state DB:
            # existing records are retained while new states and image metadata
            # are added on the next app start.
            seed(db)
            repair_odisha_records(db)

    # Keep the interactive API docs available in local development but not on
    # the public deployment, where they only widen the attack surface.
    is_production = bool(os.getenv('VERCEL'))
    app = FastAPI(
        title='India Explorer',
        version='0.1.0',
        docs_url=None if is_production else '/docs',
        redoc_url=None if is_production else '/redoc',
        openapi_url=None if is_production else '/openapi.json',
    )

    def rows(sql, params=()):
        with connection() as db:
            return [dict(r) for r in db.execute(sql, params)]

    def one(sql, params):
        result = rows(sql, params)
        if not result:
            raise HTTPException(404, 'This destination is not in our pilot directory.')
        return result[0]

    # SQLite's historical SQLITE_MAX_VARIABLE_NUMBER limit is 999. Chunking the
    # IN (...) lookups keeps enrichment working as the directory grows past
    # 1,000 places instead of failing with "too many SQL variables".
    ENRICH_CHUNK_SIZE = 400

    def enrich_places(items):
        if not items:
            return items
        # A prior Odisha import stored a dash after every character in some
        # records. Keep responses readable while old serverless databases drain.
        repair_display_text(items, ('name', 'description', 'how_to_reach', 'practical_notes', 'entry_fee', 'address', 'district', 'state', 'duplicate_note'))
        ids = [item['id'] for item in items]
        months_by_place = {place_id: [] for place_id in ids}
        tags_by_place = {place_id: [] for place_id in ids}
        images_by_place = {place_id: [] for place_id in ids}
        with connection() as db:
            for start in range(0, len(ids), ENRICH_CHUNK_SIZE):
                chunk = ids[start:start + ENRICH_CHUNK_SIZE]
                placeholders = ','.join('?' for _ in chunk)
                for row in db.execute(
                    f'SELECT place_id, month FROM place_months WHERE place_id IN ({placeholders}) ORDER BY month', chunk
                ):
                    months_by_place[row['place_id']].append(row['month'])
                for row in db.execute(
                    f'''SELECT pt.place_id, t.name FROM tags t
                        JOIN place_tags pt ON pt.tag_id=t.id
                        WHERE pt.place_id IN ({placeholders}) ORDER BY t.name''', chunk
                ):
                    tags_by_place[row['place_id']].append(row['name'])
                for image in db.execute(
                    f'''SELECT place_id, image_url, alt_text, source_page, sort_order FROM place_images
                        WHERE place_id IN ({placeholders}) ORDER BY sort_order, id''', chunk
                ):
                    images_by_place[image['place_id']].append(dict(image))
        for item in items:
            item['best_months'] = months_by_place[item['id']]
            item['tags'] = tags_by_place[item['id']]
        for item in items:
            primary = item.get('image_url')
            gallery = images_by_place[item['id']]
            if primary and not any(image['image_url'] == primary for image in gallery):
                gallery.insert(0, {
                    'image_url': primary,
                    'alt_text': f"{item['name']} destination photo",
                    'source_page': '',
                    'sort_order': 0,
                })
            item['images'] = gallery
        return items

    place_select = '''SELECT DISTINCT p.*, d.name AS district, d.slug AS district_slug,
        r.name AS state, r.slug AS state_slug, h.name AS heritage_name, h.unesco_url,
        h.designation AS heritage_designation
        FROM places p JOIN districts d ON d.id=p.district_id
        JOIN regions r ON r.id=d.region_id LEFT JOIN heritage_sites h ON h.id=p.heritage_id'''

    # --- Content-based recommendations (Phase 2) -------------------------
    # Explainable TF-IDF similarity over stored directory fields only. No
    # inferred seasons, fees, accessibility or travel times are introduced.
    INTEREST_KEYWORDS = {
        'heritage': ('heritage', 'fort', 'palace', 'monument', 'museum',
                     'archaeolog', 'cave', 'rock-art', 'historical', 'unesco',
                     'memorial', 'tomb', 'stepwell', 'ruins'),
        'spiritual': ('spiritual', 'temple', 'pilgrim', 'monaster', 'church',
                      'ashram', 'mosque', 'dargah', 'gurudwara', 'buddhist', 'jain'),
        'beach': ('beach', 'coast', 'island'),
        'wildlife': ('wildlife', 'sanctuary', 'zoo', 'bird', 'wetland',
                     'tiger', 'elephant', 'national-park'),
        'nature': ('nature', 'waterfall', 'lake', 'hill-station', 'garden',
                   'river', 'viewpoint', 'forest', 'valley', 'dam', 'reservoir',
                   'barrage', 'park', 'wetland', 'island', 'cave'),
        'culture': ('culture', 'art', 'craft', 'museum', 'festival', 'market',
                    'village', 'town', 'city'),
        'adventure': ('adventure', 'trek', 'cave', 'hill-station', 'viewpoint',
                      'waterfall'),
        'landmark': ('landmark', 'monument', 'city', 'attraction', 'bridge',
                     'dam', 'tower', 'observatory', 'planetarium', 'stadium',
                     'university'),
    }
    INTEREST_LABELS = {
        'heritage': 'heritage and monuments',
        'spiritual': 'spiritual places',
        'beach': 'beaches',
        'wildlife': 'wildlife',
        'nature': 'nature and gardens',
        'culture': 'culture and city life',
        'adventure': 'adventure',
        'landmark': 'landmarks',
    }
    RECOMMENDATION_STOPWORDS = frozenset(
        'the and for with from that this into over under near around across '
        'its it is are was were has have had a an of in on to by at as or'.split()
    )

    def recommendation_tokens(text):
        return [
            token for token in re.findall(r'[a-z0-9]+', (text or '').lower())
            if len(token) > 2 and token not in RECOMMENDATION_STOPWORDS
        ]

    def category_interests(*values):
        haystack = ' '.join(
            (value or '').lower().replace('_', '-').replace('|', ' ') for value in values
        )
        return {
            interest for interest, keywords in INTEREST_KEYWORDS.items()
            if any(keyword in haystack for keyword in keywords)
        }

    recommendation_cache = {'model': None}

    def recommendation_model():
        if recommendation_cache['model'] is not None:
            return recommendation_cache['model']
        with connection() as db:
            records = [dict(row) for row in db.execute('''
                SELECT p.id, p.slug, p.name, p.description, p.category,
                       p.latitude, p.longitude, p.heritage_id,
                       p.verification_status, p.image_url, p.source_url,
                       d.name AS district, d.slug AS district_slug,
                       r.name AS state, r.slug AS state_slug,
                       COALESCE(GROUP_CONCAT(DISTINCT t.name), '') AS tags
                FROM places p
                JOIN districts d ON d.id=p.district_id
                JOIN regions r ON r.id=d.region_id
                LEFT JOIN place_tags pt ON pt.place_id=p.id
                LEFT JOIN tags t ON t.id=pt.tag_id
                GROUP BY p.id ORDER BY p.id''')]

        term_frequencies = []
        document_frequency = {}
        for record in records:
            tokens = []
            tokens.extend(recommendation_tokens(record['name']) * 2)
            tokens.extend(recommendation_tokens(record['category'].replace('-', ' ')) * 2)
            tokens.extend(recommendation_tokens(record['district']))
            tokens.extend(recommendation_tokens(record['state']))
            tokens.extend(recommendation_tokens(record['tags']) * 2)
            tokens.extend(recommendation_tokens(record['description']))
            frequencies = {}
            for token in tokens:
                frequencies[token] = frequencies.get(token, 0) + 1
            term_frequencies.append(frequencies)
            for token in frequencies:
                document_frequency[token] = document_frequency.get(token, 0) + 1

        total_documents = len(records) or 1
        vectors = []
        for frequencies in term_frequencies:
            vector = {
                token: (1 + math.log(count)) * (
                    math.log((1 + total_documents) / (1 + document_frequency[token])) + 1
                )
                for token, count in frequencies.items()
            }
            norm = math.sqrt(sum(value * value for value in vector.values())) or 1.0
            vectors.append({token: value / norm for token, value in vector.items()})

        for record in records:
            record['tags_list'] = [tag for tag in record['tags'].split(',') if tag]
            record['interests'] = category_interests(record['category'], record['tags'])
            record['quality_score'] = round(
                (0.30 if record.get('image_url') else 0)
                + (0.25 if record.get('heritage_id') else 0)
                + (0.20 if record.get('verification_status') == 'verified' else 0)
                + (0.15 if record['tags_list'] else 0)
                + (0.10 if len(record.get('description') or '') >= 240 else 0),
                4,
            )

        recommendation_cache['model'] = {
            'records': records,
            'vectors': vectors,
            'by_slug': {record['slug']: index for index, record in enumerate(records)},
        }
        return recommendation_cache['model']

    def vector_cosine(left, right):
        if not left or not right:
            return 0.0
        if len(left) > len(right):
            left, right = right, left
        return sum(value * right.get(token, 0.0) for token, value in left.items())

    def recommendation_item(record):
        item = dict(record)
        item.pop('interests', None)
        item.pop('tags_list', None)
        item.pop('quality_score', None)
        item.pop('tags', None)
        return item

    def recommend_places(interests=None, saved_slugs=None, recent_slugs=None,
                         exclude_slugs=(), limit=6):
        model = recommendation_model()
        limit = max(1, min(int(limit), 18))
        valid_interests = [
            interest for interest in (interests or []) if interest in INTEREST_KEYWORDS
        ]
        interest_set = set(valid_interests)
        seed_weights, seed_origins = {}, {}
        for slug in list(saved_slugs or [])[:10]:
            seed_weights[slug] = 0.75
            seed_origins[slug] = 'saved'
        for slug in list(recent_slugs or [])[:10]:
            if slug not in seed_weights:
                seed_weights[slug] = 0.35
                seed_origins[slug] = 'viewed'

        seed_indexes = []
        query_vector = {}
        for slug, weight in seed_weights.items():
            index = model['by_slug'].get(slug)
            if index is None:
                continue
            seed_indexes.append((index, weight))
            for token, value in model['vectors'][index].items():
                query_vector[token] = query_vector.get(token, 0.0) + value * weight
        norm = math.sqrt(sum(value * value for value in query_vector.values()))
        if norm:
            query_vector = {token: value / norm for token, value in query_vector.items()}

        excluded = {
            model['by_slug'][slug] for slug in exclude_slugs if slug in model['by_slug']
        }
        excluded.update(index for index, _ in seed_indexes)
        strategy = 'personalised' if query_vector or interest_set else 'directory'

        candidates = []
        for index, record in enumerate(model['records']):
            if index in excluded:
                continue
            content_score = vector_cosine(query_vector, model['vectors'][index])
            matched = record['interests'] & interest_set
            interest_score = len(matched) / len(interest_set) if interest_set else 0.0
            if strategy == 'directory':
                score = record['quality_score']
            else:
                score = (
                    0.56 * min(1.0, content_score * 1.8)
                    + 0.34 * interest_score
                    + 0.10 * record['quality_score']
                )
            candidates.append({
                'index': index,
                'score': score,
                'matched': matched,
            })

        candidates.sort(key=lambda item: (-item['score'], model['records'][item['index']]['name']))
        selected, state_counts, category_counts = [], {}, {}
        for candidate in candidates:
            record = model['records'][candidate['index']]
            if state_counts.get(record['state'], 0) >= 2:
                continue
            if category_counts.get(record['category'], 0) >= 2:
                continue
            state_counts[record['state']] = state_counts.get(record['state'], 0) + 1
            category_counts[record['category']] = category_counts.get(record['category'], 0) + 1
            selected.append(candidate)
            if len(selected) >= limit:
                break

        items = []
        for candidate in selected:
            record = model['records'][candidate['index']]
            item = recommendation_item(record)
            reasons = []
            best_seed, best_similarity = None, 0.0
            for seed_index, _ in seed_indexes:
                similarity = vector_cosine(
                    model['vectors'][seed_index], model['vectors'][candidate['index']]
                )
                if similarity > best_similarity:
                    best_similarity, best_seed = similarity, seed_index
            if best_seed is not None and best_similarity >= 0.12:
                seed_record = model['records'][best_seed]
                origin = seed_origins.get(seed_record['slug'])
                suffix = ', which you saved' if origin == 'saved' else ', which you viewed'
                reasons.append({
                    'kind': 'similar',
                    'label': seed_record['name'],
                    'text': f"Related to {seed_record['name']}{suffix}",
                })
            if candidate['matched']:
                labels = sorted(candidate['matched'])
                label = INTEREST_LABELS.get(labels[0], labels[0])
                reasons.append({
                    'kind': 'interest',
                    'label': labels[0],
                    'text': f'Matches your {label} interest',
                })
            if not reasons:
                reasons.append({
                    'kind': 'directory',
                    'label': 'documented',
                    'text': 'Source-linked entry with a documented description',
                })
            item['reason'] = reasons[0]['text']
            item['reasons'] = reasons[:2]
            item['matched_interests'] = sorted(candidate['matched'])
            item['recommendation_score'] = round(candidate['score'], 4)
            items.append(item)
        return items, strategy, valid_interests

    def similar_places(record, limit=6):
        model = recommendation_model()
        index = model['by_slug'].get(record.get('slug'))
        if index is None:
            return []
        seed = model['records'][index]
        seed_tags = set(seed['tags_list'])
        candidates = []
        for other_index, other in enumerate(model['records']):
            if other_index == index:
                continue
            similarity = vector_cosine(model['vectors'][index], model['vectors'][other_index])
            if other.get('category') == seed.get('category'):
                similarity += 0.05
            if other.get('district') == seed.get('district'):
                similarity += 0.04
            shared_tags = seed_tags & set(other['tags_list'])
            similarity += 0.02 * len(shared_tags)
            candidates.append((similarity, other_index, shared_tags))
        candidates.sort(key=lambda item: (-item[0], model['records'][item[1]]['name']))

        selected, state_counts = [], {}
        for similarity, other_index, shared_tags in candidates:
            other = model['records'][other_index]
            if state_counts.get(other['state'], 0) >= 2:
                continue
            state_counts[other['state']] = state_counts.get(other['state'], 0) + 1
            selected.append((similarity, other_index, shared_tags))
            if len(selected) >= max(1, min(limit, 12)):
                break

        items = []
        for similarity, other_index, shared_tags in selected:
            other = model['records'][other_index]
            item = recommendation_item(other)
            if other.get('district') == seed.get('district'):
                reason = f"Also in {other['district']}, {other['state']}"
            elif shared_tags:
                reason = f"Shares the {sorted(shared_tags)[0]} theme"
            elif other.get('category') == seed.get('category'):
                label = CATEGORY_BADGE_LABELS.get(
                    other['category'], other['category'].replace('-', ' ').title()
                )
                reason = f'Another {label} place'
            else:
                reason = 'Similar description and setting'
            item['reason'] = reason
            item['similarity'] = round(min(1.0, similarity), 3)
            items.append(item)
        return enrich_places(items)


    def _itinerary_distance(a, b):
        return distance(a, b)

    def _itinerary_path_distance(items):
        return round(sum(_itinerary_distance(items[i - 1], items[i]) for i in range(1, len(items))), 1)

    def _nearest_neighbor_order(items, start=None):
        remaining = list(items)
        if not remaining:
            return []
        if start is None:
            ordered = [min(remaining, key=lambda p: (p['latitude'], p['longitude']))]
        else:
            ordered = [start]
        remaining = [p for p in remaining if p['slug'] != ordered[0]['slug']]
        while remaining:
            current = ordered[-1]
            nxt = min(remaining, key=lambda p: (_itinerary_distance(current, p), p['name']))
            ordered.append(nxt)
            remaining = [p for p in remaining if p['slug'] != nxt['slug']]
        return ordered

    def _two_opt(items):
        best = list(items)
        if len(best) < 4:
            return best
        improved = True
        while improved:
            improved = False
            for i in range(1, len(best) - 2):
                for j in range(i + 1, len(best)):
                    if j - i == 1:
                        continue
                    candidate = best[:i] + best[i:j][::-1] + best[j:]
                    if _itinerary_path_distance(candidate) < _itinerary_path_distance(best):
                        best = candidate
                        improved = True
        return best

    def _balanced_geo_clusters(items, day_count):
        remaining = list(items)
        if not remaining:
            return []
        day_count = max(1, min(day_count, len(remaining)))
        seeds = [min(remaining, key=lambda p: (p['latitude'], p['longitude']))]
        remaining = [p for p in remaining if p['slug'] != seeds[0]['slug']]
        while len(seeds) < day_count and remaining:
            nxt = max(
                remaining,
                key=lambda p: min(_itinerary_distance(p, s) for s in seeds),
            )
            seeds.append(nxt)
            remaining = [p for p in remaining if p['slug'] != nxt['slug']]
        clusters = {seed['slug']: [seed] for seed in seeds}
        max_size = math.ceil(len(items) / day_count)
        for place in sorted(remaining, key=lambda p: (p['latitude'], p['longitude'])):
            options = sorted(
                seeds,
                key=lambda s: (
                    len(clusters[s['slug']]) >= max_size,
                    _itinerary_distance(place, s),
                    len(clusters[s['slug']]),
                ),
            )
            clusters[options[0]['slug']].append(place)
        return [clusters[seed['slug']] for seed in seeds if clusters[seed['slug']]]

    def optimize_itinerary(slugs, requested_days=None):
        slugs = [slug for slug in dict.fromkeys(slugs) if slug]
        if not slugs:
            return {'error': 'Select at least one saved destination.'}
        placeholders = ','.join('?' for _ in slugs)
        items = enrich_places(rows(place_select + f' WHERE p.slug IN ({placeholders})', slugs))
        by_slug = {item['slug']: item for item in items}
        ordered_input = [by_slug[slug] for slug in slugs if slug in by_slug]
        if len(ordered_input) < 2:
            return {'error': 'Need at least two saved destinations to build an itinerary.'}

        n = len(ordered_input)
        if requested_days is None:
            day_count = min(n, max(1, math.ceil(n / 3)))
        else:
            day_count = max(1, min(int(requested_days), n, 14))
        clusters = _balanced_geo_clusters(ordered_input, day_count)
        clusters.sort(key=lambda cluster: (min(p['latitude'] for p in cluster), min(p['longitude'] for p in cluster)))

        days = []
        previous_end = None
        total_distance = 0.0
        for cluster in clusters:
            start = min(cluster, key=lambda p: _itinerary_distance(previous_end, p)) if previous_end else None
            ordered = _two_opt(_nearest_neighbor_order(cluster, start=start))
            leg_km = []
            for i in range(1, len(ordered)):
                leg_km.append(round(_itinerary_distance(ordered[i - 1], ordered[i]), 1))
            day_distance = round(sum(leg_km), 1)
            total_distance += day_distance
            categories = sorted({p['category'] for p in ordered if p.get('category')})
            states = sorted({p['state'] for p in ordered if p.get('state')})
            days.append({
                'stops': [p['slug'] for p in ordered],
                'stop_count': len(ordered),
                'distance_km': day_distance,
                'categories': categories,
                'states': states,
                'mixed_states': len(states) > 1,
            })
            previous_end = ordered[-1]

        stop_counts = [day['stop_count'] for day in days] or [0]
        mean_stops = sum(stop_counts) / len(stop_counts)
        balance = 1.0
        if len(stop_counts) > 1 and mean_stops:
            variance = sum((count - mean_stops) ** 2 for count in stop_counts) / len(stop_counts)
            balance = max(0.0, 1.0 - (math.sqrt(variance) / mean_stops))
        all_categories = {category for day in days for category in day['categories']}
        diversity = (len(all_categories) / n) if n else 0.0
        warnings = []
        if any(day['mixed_states'] for day in days):
            warnings.append('Some days include stops in different states. Check transport and border/route feasibility before relying on that grouping.')
        warnings.append('Distances are straight-line estimates between coordinates, not road, rail, ferry or travel-time routes.')

        return {
            'days': days,
            'day_count': len(days),
            'stop_count': n,
            'total_distance_km': round(total_distance, 1),
            'average_leg_km': round(total_distance / max(1, n - len(days)), 1),
            'category_diversity': round(diversity, 3),
            'day_balance': round(balance, 3),
            'warnings': warnings,
            'method': 'Balanced geographic clustering + nearest-neighbour ordering with 2-opt improvement (straight-line distance only).',
        }
    @app.get('/api/itinerary/optimize')
    def itinerary_optimize_api(
        slugs: str = Query('', max_length=4000),
        days: int = Query(0, ge=0, le=14),
    ):
        slug_list = [item.strip() for item in slugs.split(',') if item.strip()][:30]
        plan = optimize_itinerary(slug_list, requested_days=days or None)
        if 'error' in plan:
            return plan
        by_slug = {
            item['slug']: item
            for item in enrich_places(rows(
                place_select + " WHERE p.slug IN ({})".format(','.join('?' for _ in slug_list)),
                slug_list,
            )) if slug_list
        }
        plan['days'] = [
            {
                **day,
                'stops': [by_slug[slug] for slug in day['stops'] if slug in by_slug],
            }
            for day in plan['days']
        ]
        plan['generated_from'] = 'stored place coordinates, categories and location fields'
        return plan

    @app.get('/api/recommendations')
    def recommendations_api(
        interests: str = Query('', max_length=200),
        saved: str = Query('', max_length=800),
        recent: str = Query('', max_length=800),
        exclude: str = Query('', max_length=400),
        limit: int = Query(6, ge=1, le=18),
    ):
        def slug_list(value, cap):
            return [item.strip() for item in value.split(',') if item.strip()][:cap]

        items, strategy, valid_interests = recommend_places(
            interests=[item.strip() for item in interests.split(',') if item.strip()][:8],
            saved_slugs=slug_list(saved, 10),
            recent_slugs=slug_list(recent, 10),
            exclude_slugs=slug_list(exclude, 20),
            limit=limit,
        )
        return {
            'items': enrich_places(items),
            'strategy': strategy,
            'interests': valid_interests,
            'generated_from': 'stored directory fields',
        }

    # --- Grounded semantic search (Phase 3) -------------------------------
    # Retrieval is TF-IDF over stored names, descriptions, categories, tags,
    # locations and the fields already published on each directory entry. The
    # answer layer only quotes those fields and always attaches citations.
    SEARCH_KIND_LABELS = {
        'place': 'Destination',
        'district': 'District',
        'region': 'State / UT',
        'festival': 'Festival',
        'circuit': 'Travel trail',
    }
    SEARCH_KIND_ORDER = {'place': 0, 'district': 1, 'region': 2, 'festival': 3, 'circuit': 4}
    SEARCH_KIND_ICONS = {
        'place': '📍',
        'district': '🗺',
        'region': '🏛',
        'festival': '🎉',
        'circuit': '🧭',
    }
    SEARCH_STOPWORDS = frozenset(set(RECOMMENDATION_STOPWORDS) | {
        'about', 'after', 'before', 'between', 'could', 'during', 'every',
        'from', 'good', 'have', 'india', 'indian', 'into', 'most', 'near',
        'place', 'places', 'show', 'some', 'than', 'that', 'their', 'there',
        'these', 'they', 'this', 'through', 'travel', 'trip', 'under', 'visit',
        'visiting', 'what', 'when', 'where', 'which', 'while', 'with', 'would',
        'you', 'your',
    })
    search_cache = {'model': None}

    def search_phrase(text):
        return ' '.join(re.findall(r'[a-z0-9]+', (text or '').lower()))

    def search_phrase_in(phrase, text):
        return bool(phrase) and f' {phrase} ' in f' {text} '

    def search_tokens(text):
        return [
            token for token in re.findall(r'[a-z0-9]+', (text or '').lower())
            if len(token) > 2 and token not in SEARCH_STOPWORDS
        ]

    def search_external_url(value):
        value = (value or '').strip()
        if value.lower().startswith(('http://', 'https://')):
            return value
        return ''

    def first_sentences(text, limit=2, max_chars=360):
        clean = re.sub(r'\s+', ' ', (text or '')).strip()
        if not clean:
            return ''
        parts = re.split(r'(?<=[.!?])\s+', clean)
        out = ' '.join(parts[:limit]).strip()
        if len(out) > max_chars:
            out = out[:max_chars].rsplit(' ', 1)[0].rstrip(' ,;:') + '…'
        return out

    def search_snippet(document, terms, max_chars=180):
        text = re.sub(r'\s+', ' ', document.get('summary') or '').strip()
        if not text:
            return ''
        lowered = text.lower()
        positions = []
        for term in terms or []:
            position = lowered.find(term)
            if position >= 0:
                positions.append(position)
        start = max(0, min(positions) - 55) if positions else 0
        snippet = text[start:start + max_chars]
        if start:
            snippet = '…' + snippet
        if start + max_chars < len(text):
            snippet = snippet.rstrip(' ,;:') + '…'
        return snippet

    def search_document(kind, slug, name, url, summary, location='', category='',
                        source_url='', image_url='', tags='', extra='', **fields):
        tokens = []
        tokens.extend(search_tokens(name) * 3)
        tokens.extend(search_tokens(category.replace('-', ' ')) * 2)
        tokens.extend(search_tokens(location) * 2)
        tokens.extend(search_tokens(tags) * 2)
        tokens.extend(search_tokens(extra))
        tokens.extend(search_tokens(summary))
        tokens.extend(search_tokens(SEARCH_KIND_LABELS.get(kind, kind)))
        return {
            'kind': kind,
            'slug': slug,
            'name': name,
            'url': url,
            'name_phrase': search_phrase(name),
            'name_tokens': set(re.findall(r'[a-z0-9]+', (name or '').lower())),
            'location': location,
            'location_phrase': search_phrase(location),
            'category': category,
            'summary': summary or '',
            'source_url': search_external_url(source_url),
            'image_url': image_url or '',
            'tokens': tokens,
            'token_set': set(tokens),
            **fields,
        }

    def search_model():
        if search_cache['model'] is not None:
            return search_cache['model']
        documents = []
        with connection() as db:
            for row in db.execute('''
                SELECT p.id, p.slug, p.name, p.description, p.category, p.image_url,
                       p.source_url, d.name AS district, d.slug AS district_slug,
                       r.name AS state, r.slug AS state_slug,
                       COALESCE(GROUP_CONCAT(DISTINCT t.name), '') AS tags
                FROM places p
                JOIN districts d ON d.id=p.district_id
                JOIN regions r ON r.id=d.region_id
                LEFT JOIN place_tags pt ON pt.place_id=p.id
                LEFT JOIN tags t ON t.id=pt.tag_id
                WHERE COALESCE(p.is_canonical, 1) = 1
                GROUP BY p.id ORDER BY p.name'''):
                location = f"{row['district']}, {row['state']}"
                documents.append(search_document(
                    'place', row['slug'], row['name'], f"/place/{row['slug']}",
                    row['description'], location=location, category=row['category'],
                    source_url=row['source_url'], image_url=row['image_url'],
                    tags=row['tags'], district=row['district'],
                    district_slug=row['district_slug'], state=row['state'],
                    state_slug=row['state_slug'],
                ))

            for row in db.execute('''
                SELECT d.id, d.slug, d.name, d.description, d.source_url,
                       r.name AS state, r.slug AS state_slug
                FROM districts d JOIN regions r ON r.id=d.region_id
                ORDER BY d.name'''):
                documents.append(search_document(
                    'district', row['slug'], row['name'], f"/district/{row['slug']}",
                    row['description'], location=row['state'], category='District',
                    source_url=row['source_url'], state=row['state'],
                    state_slug=row['state_slug'],
                ))

            for row in db.execute('''
                SELECT id, slug, name, kind, description, source_url, cover_image_url
                FROM regions ORDER BY name'''):
                kind_label = 'Union Territory' if row['kind'] == 'union_territory' else 'State'
                documents.append(search_document(
                    'region', row['slug'], row['name'], f"/state/{row['slug']}",
                    row['description'], location='India', category=kind_label,
                    source_url=row['source_url'], image_url=row['cover_image_url'],
                    region_kind=kind_label,
                ))

            for row in db.execute('''
                SELECT f.id, f.name, f.description, f.source_url,
                       COALESCE(GROUP_CONCAT(DISTINCT fm.month), '') AS months,
                       COALESCE(GROUP_CONCAT(DISTINCT d.name), '') AS district_names
                FROM festivals f
                LEFT JOIN festival_months fm ON fm.festival_id=f.id
                LEFT JOIN festival_districts fd ON fd.festival_id=f.id
                LEFT JOIN districts d ON d.id=fd.district_id
                GROUP BY f.id ORDER BY f.name'''):
                months = sorted({
                    int(value) for value in str(row['months']).split(',')
                    if value.strip().isdigit() and 1 <= int(value) <= 12
                })
                district_names = [
                    name.strip() for name in str(row['district_names']).split(',') if name.strip()
                ]
                shown_districts = ', '.join(district_names[:4])
                if len(district_names) > 4:
                    shown_districts += '…'
                month_text = ' '.join(MONTH_NAMES[month - 1] for month in months)
                documents.append(search_document(
                    'festival', str(row['id']), row['name'], '/festivals',
                    row['description'], location=shown_districts or 'Pan-India',
                    category='Festival', source_url=row['source_url'],
                    extra=f"{month_text} {shown_districts}",
                    months=months, district_names=shown_districts,
                ))

            for row in db.execute('''
                SELECT c.id, c.slug, c.name, c.tagline, c.description, c.duration,
                       c.best_season, c.cover_image_url,
                       (SELECT COUNT(*) FROM circuit_places cp WHERE cp.circuit_id=c.id) AS stop_count
                FROM circuits c ORDER BY c.name'''):
                documents.append(search_document(
                    'circuit', row['slug'], row['name'], f"/circuit/{row['slug']}",
                    row['description'], location=f"{row['stop_count']} stops",
                    category='Travel trail', image_url=row['cover_image_url'],
                    extra=f"{row['tagline']} {row['duration']} {row['best_season']}",
                    tagline=row['tagline'], duration=row['duration'],
                    best_season=row['best_season'], stop_count=row['stop_count'],
                ))

        term_frequencies = []
        document_frequency = {}
        for document in documents:
            frequencies = {}
            for token in document['tokens']:
                frequencies[token] = frequencies.get(token, 0) + 1
            term_frequencies.append(frequencies)
            for token in frequencies:
                document_frequency[token] = document_frequency.get(token, 0) + 1

        total_documents = len(documents) or 1
        vectors = []
        for frequencies in term_frequencies:
            vector = {
                token: (1 + math.log(count)) * (
                    math.log((1 + total_documents) / (1 + document_frequency[token])) + 1
                )
                for token, count in frequencies.items()
            }
            norm = math.sqrt(sum(value * value for value in vector.values())) or 1.0
            vectors.append({token: value / norm for token, value in vector.items()})

        search_cache['model'] = {
            'documents': documents,
            'vectors': vectors,
            'document_frequency': document_frequency,
            'total_documents': total_documents,
        }
        return search_cache['model']

    def search_query_vector(tokens, document_frequency, total_documents):
        frequencies = {}
        for token in tokens:
            frequencies[token] = frequencies.get(token, 0) + 1
        vector = {
            token: (1 + math.log(count)) * (
                math.log((1 + total_documents) / (1 + document_frequency.get(token, 0))) + 1
            )
            for token, count in frequencies.items()
        }
        norm = math.sqrt(sum(value * value for value in vector.values())) or 1.0
        return {token: value / norm for token, value in vector.items()}

    def public_search_result(item):
        return {
            'kind': item['kind'],
            'kind_label': SEARCH_KIND_LABELS[item['kind']],
            'slug': item['slug'],
            'name': item['name'],
            'url': item['url'],
            'summary': item['summary'],
            'snippet': search_snippet(item, item['matched_terms']),
            'location': item['location'],
            'category': item['category'],
            'image_url': item['image_url'],
            'source_url': item['source_url'],
            'score': round(item['score'], 4),
            'matched_terms': item['matched_terms'],
            'months': item.get('months', []),
            'district': item.get('district'),
            'district_slug': item.get('district_slug'),
            'state': item.get('state'),
            'state_slug': item.get('state_slug'),
        }

    def grounded_answer(item):
        if not item.get('name_match') and item['score'] < 0.2:
            return None
        kind = item['kind']
        name = item['name']
        summary = first_sentences(item.get('summary'))
        if kind == 'place':
            label = CATEGORY_BADGE_LABELS.get(
                item.get('category'), (item.get('category') or 'destination').replace('-', ' ').title()
            )
            text = f"{name} is listed as a {label} destination in {item.get('location') or 'India'}."
        elif kind == 'district':
            text = f"{name} is a district in {item.get('state') or 'India'}."
        elif kind == 'region':
            text = f"{name} is a {item.get('region_kind', 'region').lower()} in the directory."
        elif kind == 'festival':
            details = []
            if item.get('district_names'):
                details.append(f"linked with {item['district_names']}")
            if item.get('months'):
                details.append('recorded in ' + ', '.join(
                    MONTH_NAMES[month - 1] for month in item['months']
                ))
            text = f"{name} is a festival entry" + (
                f" {'; '.join(details)}" if details else ''
            ) + '.'
        elif kind == 'circuit':
            text = f"{name} is a curated travel trail with {item.get('stop_count', 0)} stops."
        else:
            text = f"{name} is a directory entry."
        if summary:
            text = f"{text} {summary}"
        citations = [{
            'label': f"{SEARCH_KIND_LABELS[kind]}: {name}",
            'url': item['url'],
            'external': False,
        }]
        if item.get('source_url'):
            citations.append({
                'label': 'Official source',
                'url': item['source_url'],
                'external': True,
            })
        return {
            'text': text.strip(),
            'kind': kind,
            'name': name,
            'url': item['url'],
            'citations': citations,
            'grounded_in': ['stored name', 'stored description', 'stored location'],
        }

    def search_directory(query, kinds=None, limit=12):
        query = ' '.join((query or '').split()).strip()
        if not query:
            return [], None, [], {}
        tokens = search_tokens(query)
        if not tokens:
            return [], None, [], {}
        model = search_model()
        query_vector = search_query_vector(
            tokens, model['document_frequency'], model['total_documents']
        )
        phrase = search_phrase(query)
        allowed = set(kinds) if kinds else None
        candidates = []
        for document, vector in zip(model['documents'], model['vectors']):
            if allowed and document['kind'] not in allowed:
                continue
            score = vector_cosine(query_vector, vector)
            name_match = False
            if phrase:
                if phrase == document['name_phrase']:
                    score += 1.6
                    name_match = True
                elif search_phrase_in(phrase, document['name_phrase']):
                    score += 0.8
                    name_match = True
                if search_phrase_in(phrase, document['location_phrase']):
                    score += 0.22
            if tokens and all(token in document['name_tokens'] for token in tokens):
                score += 0.35
                name_match = True
            score += 0.03 * sum(
                1 for token in tokens
                if any(name_token.startswith(token) for name_token in document['name_tokens'])
            )
            if document['kind'] == 'place':
                score += 0.01
            if score < 0.035:
                continue
            matched_terms = [
                token for token in dict.fromkeys(tokens) if token in document['token_set']
            ][:6]
            candidates.append({
                **document,
                'score': score,
                'name_match': name_match,
                'matched_terms': matched_terms,
            })

        candidates.sort(key=lambda item: (
            -item['score'], SEARCH_KIND_ORDER.get(item['kind'], 9), item['name']
        ))
        facet_counts = {}
        for candidate in candidates:
            facet_counts[candidate['kind']] = facet_counts.get(candidate['kind'], 0) + 1
        answer = grounded_answer(candidates[0]) if candidates else None
        shown = candidates[:max(1, min(int(limit), 40))]
        return (
            [public_search_result(item) for item in shown],
            answer,
            tokens,
            {kind: facet_counts[kind] for kind in SEARCH_KIND_ORDER if facet_counts.get(kind)},
        )

    @app.get('/api/search')
    def search_api(
        q: str = Query('', max_length=160),
        kind: str = Query('', max_length=60),
        limit: int = Query(12, ge=1, le=40),
    ):
        kinds = [item.strip() for item in kind.split(',') if item.strip() in SEARCH_KIND_LABELS]
        results, answer, tokens, facets = search_directory(q, kinds, limit)
        return {
            'query': ' '.join(q.split()),
            'mode': 'semantic',
            'generated_from': 'stored directory fields',
            'tokens': tokens,
            'results': results,
            'answer': answer,
            'facets': facets,
            'total': sum(facets.values()),
            'notice': 'Ranking and answers use stored directory fields only. Confirm time-sensitive details with the linked official source.',
        }

    @app.get('/api/states')
    def states():
        return rows('''SELECT r.*, COUNT(DISTINCT d.id) AS district_count,
            COUNT(DISTINCT p.id) AS place_count FROM regions r
            LEFT JOIN districts d ON d.region_id=r.id LEFT JOIN places p ON p.district_id=d.id
            WHERE r.kind='state' GROUP BY r.id ORDER BY r.name''')

    @app.get('/api/union-territories')
    def union_territories():
        return rows('''SELECT r.*, COUNT(DISTINCT d.id) AS district_count,
            COUNT(DISTINCT p.id) AS place_count FROM regions r
            LEFT JOIN districts d ON d.region_id=r.id LEFT JOIN places p ON p.district_id=d.id
            WHERE r.kind='union_territory' GROUP BY r.id ORDER BY r.name''')

    @app.get('/api/states/{slug}')
    def state(slug: str):
        result = one('SELECT * FROM regions WHERE slug=?', (slug,))
        repair_display_text([result], ('name', 'description'))
        result['districts'] = repair_display_text(
            rows('SELECT * FROM districts WHERE region_id=? ORDER BY name', (result['id'],)),
            ('name', 'description', 'food_notes'),
        )
        result['places'] = enrich_places(rows(place_select + ' WHERE r.id=? AND COALESCE(p.is_canonical,1)=1 ORDER BY p.name', (result['id'],)))
        seen = set()
        result['places'] = [p for p in result['places'] if p['id'] not in seen and not seen.add(p['id'])]
        return result

    @app.get('/api/districts')
    def districts(region: str = '', kind: str = ''):
        clauses, params = ['1=1'], []
        if region:
            clauses.append('r.slug=?')
            params.append(region)
        if kind:
            clauses.append('r.kind=?')
            params.append('union_territory' if kind in ('ut', 'union-territory') else 'state')
        return rows('''SELECT d.*, r.name AS state, r.slug AS state_slug, r.kind AS region_kind
            FROM districts d JOIN regions r ON r.id=d.region_id WHERE ''' + ' AND '.join(clauses) + ' ORDER BY r.name, d.name', params)

    @app.get('/api/food')
    def food_notes():
        """Searchable local-food notes, one compact record per district."""
        results = rows('''SELECT d.name AS district, d.slug, d.food_notes,
                r.name AS state, r.slug AS state_slug
            FROM districts d JOIN regions r ON r.id=d.region_id
            WHERE d.food_notes IS NOT NULL AND TRIM(d.food_notes) != ''
            ORDER BY r.name, d.name''')
        repair_display_text(results, ('district', 'food_notes', 'state'))
        return results

    @app.get('/api/weather')
    def weather(lat: float = Query(..., ge=-90, le=90), lon: float = Query(..., ge=-180, le=180)):
        """Short-lived live weather snapshot from Open-Meteo, never a best-season claim."""
        if not (6.0 <= lat <= 36.0 and 68.0 <= lon <= 98.0):
            raise HTTPException(422, 'Coordinates must be within India.')
        key = (round(lat, 2), round(lon, 2))
        cached = weather_cache.get(key)
        if cached and time.time() - cached['cached_at'] < 600:
            return cached['payload']
        params = urllib.parse.urlencode({
            'latitude': key[0], 'longitude': key[1],
            'current': 'temperature_2m,relative_humidity_2m,precipitation,weather_code,wind_speed_10m',
            'daily': 'weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max',
            'timezone': 'Asia/Kolkata', 'forecast_days': 4,
        })
        request = urllib.request.Request(
            'https://api.open-meteo.com/v1/forecast?' + params,
            headers={'User-Agent': 'IndiaExplorer/1.0 (+https://traveling-ketch.vercel.app)'},
        )
        try:
            with urllib.request.urlopen(request, timeout=8) as response:
                raw = json.load(response)
        except Exception as exc:
            raise HTTPException(502, 'Weather service is unavailable right now.') from exc
        current = raw.get('current') or {}
        if current.get('temperature_2m') is None:
            raise HTTPException(502, 'Weather service returned no current conditions.')
        daily = raw.get('daily') or {}
        forecast = []
        for index, day in enumerate(daily.get('time') or []):
            if index >= 3:
                break
            forecast.append({
                'date': day,
                'condition': weather_condition((daily.get('weather_code') or [None] * 4)[index]),
                'max_c': (daily.get('temperature_2m_max') or [None] * 4)[index],
                'min_c': (daily.get('temperature_2m_min') or [None] * 4)[index],
                'rain_chance': (daily.get('precipitation_probability_max') or [None] * 4)[index],
            })
        payload = {
            'temperature_c': current.get('temperature_2m'),
            'humidity_percent': current.get('relative_humidity_2m'),
            'precipitation_mm': current.get('precipitation'),
            'wind_kmh': current.get('wind_speed_10m'),
            'condition': weather_condition(current.get('weather_code')),
            'observed_at': current.get('time'),
            'timezone': raw.get('timezone'),
            'forecast': forecast,
            'is_live': True,
            'attribution': 'Weather data by Open-Meteo.com',
            'attribution_url': 'https://open-meteo.com/',
            'fetched_at': datetime.now(timezone.utc).isoformat(),
        }
        weather_cache[key] = {'cached_at': time.time(), 'payload': payload}
        return payload

    @app.post('/api/corrections')
    async def submit_correction(request: Request):
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(400, 'A JSON body is required.') from exc
        if not isinstance(body, dict):
            raise HTTPException(400, 'A JSON object is required.')
        if str(body.get('website') or '').strip():
            raise HTTPException(400, 'Bot submission rejected.')
        slug = str(body.get('place_slug') or '').strip()
        field = str(body.get('field') or '').strip()
        value = str(body.get('suggested_value') or body.get('value') or '').strip()
        reason = str(body.get('reason') or '').strip()[:500]
        source_url = str(body.get('source_url') or '').strip()[:500]
        if not re.fullmatch(r'[a-z0-9-]+', slug):
            raise HTTPException(422, 'Invalid place slug.')
        if field not in CORRECTION_FIELDS:
            raise HTTPException(422, 'That field cannot be corrected here.')
        if not (5 <= len(value) <= 2000):
            raise HTTPException(422, 'Suggested text must be between 5 and 2000 characters.')
        if source_url and not source_url.startswith(('http://', 'https://')):
            raise HTTPException(422, 'Source URL must start with http:// or https://.')

        created_at = datetime.now(timezone.utc).isoformat()
        with connection() as db:
            if not db.execute('SELECT 1 FROM places WHERE slug=?', (slug,)).fetchone():
                raise HTTPException(404, 'This destination is not in the directory.')
            cutoff = datetime.fromtimestamp(time.time() - 60, timezone.utc).isoformat()
            recent_count = db.execute(
                'SELECT COUNT(*) FROM place_corrections WHERE created_at > ?', (cutoff,)
            ).fetchone()[0]
            if recent_count >= 10:
                raise HTTPException(429, 'Too many corrections submitted recently. Try again shortly.')
            with db:
                cursor = db.execute(
                    '''INSERT INTO place_corrections
                        (place_slug, field, suggested_value, reason, source_url, status, created_at)
                        VALUES (?,?,?,?,?,'pending',?)''',
                    (slug, field, value, reason, source_url, created_at),
                )
            correction_id = cursor.lastrowid

        durable = False
        webhook = os.getenv('CORRECTIONS_WEBHOOK_URL', '').strip()
        if webhook:
            forwarded = json.dumps({
                'id': correction_id, 'place_slug': slug, 'field': field,
                'suggested_value': value, 'reason': reason, 'source_url': source_url,
                'created_at': created_at,
            }).encode('utf-8')
            webhook_request = urllib.request.Request(
                webhook, data=forwarded, method='POST',
                headers={'Content-Type': 'application/json',
                         'User-Agent': 'IndiaExplorer/1.0 (+https://traveling-ketch.vercel.app)'},
            )
            try:
                with urllib.request.urlopen(webhook_request, timeout=8) as response:
                    if response.status >= 400:
                        raise OSError(f'webhook returned {response.status}')
            except Exception as exc:
                with connection() as db:
                    with db:
                        db.execute('DELETE FROM place_corrections WHERE id=?', (correction_id,))
                raise HTTPException(502, 'Correction could not be forwarded for review.') from exc
            with connection() as db:
                with db:
                    db.execute("UPDATE place_corrections SET status='forwarded' WHERE id=?", (correction_id,))
            durable = True

        message = (
            'Sent for editorial review.'
            if durable else
            'Recorded on this server instance. Configure a moderation webhook for durable review storage.'
        )
        return JSONResponse(status_code=201, content={
            'id': correction_id, 'status': 'forwarded' if durable else 'pending',
            'durable': durable, 'message': message,
        })

    @app.get('/api/corrections')
    def review_corrections(request: Request, token: str = Query(''), status: str = Query('pending')):
        admin_token = os.getenv('CORRECTIONS_ADMIN_TOKEN', '')
        supplied_token = request.headers.get('x-admin-token') or token
        if not admin_token or not secrets.compare_digest(supplied_token, admin_token):
            raise HTTPException(403, 'Moderation access is not configured or the token is invalid.')
        if status not in ('pending', 'forwarded', 'accepted', 'rejected', 'all'):
            raise HTTPException(422, 'Invalid status filter.')
        if status == 'all':
            return rows('SELECT * FROM place_corrections ORDER BY created_at DESC LIMIT 500')
        return rows('SELECT * FROM place_corrections WHERE status=? ORDER BY created_at DESC LIMIT 500', (status,))

    @app.get('/api/districts/{slug}')
    def district(slug: str):
        result = one('''SELECT d.*, r.name AS state, r.slug AS state_slug
            FROM districts d JOIN regions r ON r.id=d.region_id WHERE d.slug=?''', (slug,))
        repair_display_text([result], ('name', 'description', 'food_notes', 'state'))
        result['places'] = enrich_places(rows(place_select + ' WHERE d.id=? AND COALESCE(p.is_canonical,1)=1 ORDER BY p.name', (result['id'],)))
        seen = set()
        result['places'] = [p for p in result['places'] if p['id'] not in seen and not seen.add(p['id'])]
        result['festivals'] = festivals(month=None, district=slug)
        return result

    def query_places(q='', state='', district='', month=None, category='', unesco=False, limit=None, offset=0, accessibility='', canonical_only=False):
        clauses, params = ['1=1'], []
        if canonical_only:
            clauses.append("COALESCE(p.is_canonical, 1) = 1")
        if q.strip():
            search = q.strip().replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
            clauses.append('''(p.name LIKE ? ESCAPE '\\' OR p.description LIKE ? ESCAPE '\\'
                OR d.name LIKE ? ESCAPE '\\')''')
            params.extend(['%' + search + '%'] * 3)
        for column, value in [('r.slug', state), ('d.slug', district), ('p.category', category)]:
            if value:
                clauses.append(column + '=?')
                params.append(value)
        if month is not None:
            clauses.append('EXISTS (SELECT 1 FROM place_months pm WHERE pm.place_id=p.id AND pm.month=?)')
            params.append(month)
        if unesco:
            clauses.append('p.heritage_id IS NOT NULL')
        if accessibility in ('unknown', 'accessible', 'partial', 'not_accessible'):
            clauses.append('p.accessibility_status=?')
            params.append(accessibility)
        sql = place_select + ' WHERE ' + ' AND '.join(clauses) + ' ORDER BY p.name'
        if limit is not None:
            sql += ' LIMIT ? OFFSET ?'
            params.extend([limit, offset])
        elif offset:
            sql += ' LIMIT -1 OFFSET ?'
            params.append(offset)
        return enrich_places(rows(sql, params))

    def _empty_to_none(value: str | None):
        if value is None:
            return None
        if isinstance(value, str) and value.strip() == '':
            return None
        return value

    def _month_param(month: str | None = Query(default=None)):
        month = _empty_to_none(month)
        if month is None:
            return None
        try:
            month_int = int(month)
        except (TypeError, ValueError):
            raise HTTPException(status_code=422, detail='Invalid month')
        if month_int < 1 or month_int > 12:
            raise HTTPException(status_code=422, detail='Invalid month')
        return month_int

    @app.get('/api/places')
    def places(q: str = Query('', max_length=120), state: str = '', district: str = '',
               month: int | None = Depends(_month_param), category: str = '', unesco: bool = False,
               limit: int | None = Query(None, ge=1, le=5000), offset: int = Query(0, ge=0),
               accessibility: str = '', canonical_only: bool = False):
        # Default keeps all existing records/URLs/count stable (option A).
        # Pass canonical_only=true to hide legacy duplicate records from listing UIs.
        return query_places(q=q, state=state, district=district, month=month, category=category,
                            unesco=unesco, limit=limit, offset=offset, accessibility=accessibility,
                            canonical_only=canonical_only)

    @app.get('/api/places/{slug}')
    def place(slug: str):
        result = enrich_places([one(place_select + ' WHERE p.slug=?', (slug,))])[0]
        coordinates = rows('SELECT id, latitude, longitude FROM places WHERE id != ? AND COALESCE(is_canonical,1)=1', (result['id'],))
        nearest = sorted(
            ((round(distance(result, candidate), 1), candidate['id']) for candidate in coordinates),
            key=lambda item: item[0]
        )[:3]
        nearest_ids = [item[1] for item in nearest]
        if nearest_ids:
            placeholders = ','.join('?' for _ in nearest_ids)
            nearby = enrich_places(rows(place_select + f' WHERE p.id IN ({placeholders}) AND COALESCE(p.is_canonical,1)=1', nearest_ids))
            distances = {place_id: distance_km for distance_km, place_id in nearest}
            for candidate in nearby:
                candidate['distance_km'] = distances[candidate['id']]
            result['nearby'] = sorted(nearby, key=lambda p: p['distance_km'])
        else:
            result['nearby'] = []
        result['similar'] = similar_places(result, limit=6)
        canonical_slug = result.get('canonical_slug')
        if canonical_slug and canonical_slug != result.get('slug'):
            canonical = rows(place_select + ' WHERE p.slug=?', (canonical_slug,))
            if canonical:
                result['canonical'] = enrich_places(canonical)[0]
        return result

    def rows_chunked(sql, ids, chunk_size=400):
        """Run an ``IN (...)`` query in chunks so large id lists stay under SQLite's variable limit."""
        if not ids:
            return []
        out = []
        for start in range(0, len(ids), chunk_size):
            chunk = ids[start:start + chunk_size]
            placeholders = ','.join('?' for _ in chunk)
            out.extend(rows(sql.format(placeholders=placeholders), chunk))
        return out

    @app.get('/api/festivals')
    def festivals(month: int | None = Depends(_month_param), district: str = ''):
        clauses, params = ['1=1'], []
        if month is not None:
            clauses.append('EXISTS (SELECT 1 FROM festival_months fm WHERE fm.festival_id=f.id AND fm.month=?)')
            params.append(month)
        if district:
            clauses.append('''EXISTS (SELECT 1 FROM festival_districts fd JOIN districts d
                ON d.id=fd.district_id WHERE fd.festival_id=f.id AND d.slug=?)''')
            params.append(district)
        result = rows('SELECT f.* FROM festivals f WHERE ' + ' AND '.join(clauses) + ' ORDER BY name', params)
        if not result:
            return result
        ids = [item['id'] for item in result]

        months_by_festival, districts_by_festival, occurrences_by_festival = {}, {}, {}
        for row in rows_chunked(
            'SELECT festival_id, month FROM festival_months WHERE festival_id IN ({placeholders}) ORDER BY month',
            ids,
        ):
            months_by_festival.setdefault(row['festival_id'], []).append(row['month'])
        for row in rows_chunked(
            '''SELECT fd.festival_id, d.name, d.slug, r.name AS state, r.slug AS state_slug
                FROM festival_districts fd
                JOIN districts d ON d.id=fd.district_id
                JOIN regions r ON r.id=d.region_id
                WHERE fd.festival_id IN ({placeholders}) ORDER BY r.name, d.name''',
            ids,
        ):
            districts_by_festival.setdefault(row['festival_id'], []).append(
                {key: row[key] for key in ('name', 'slug', 'state', 'state_slug')}
            )
        occurrence_seen = set()
        for row in rows_chunked(
            '''SELECT festival_id, starts_on, ends_on, source_url, verified_at
                FROM festival_occurrences WHERE festival_id IN ({placeholders}) ORDER BY starts_on''',
            ids,
        ):
            key = (row['festival_id'], row['starts_on'], row['ends_on'], row['source_url'])
            if key in occurrence_seen:
                continue
            occurrence_seen.add(key)
            occurrences_by_festival.setdefault(row['festival_id'], []).append(
                {field: row[field] for field in ('starts_on', 'ends_on', 'source_url', 'verified_at')}
            )
        for item in result:
            item['months'] = months_by_festival.get(item['id'], [])
            item['districts'] = districts_by_festival.get(item['id'], [])
            item['occurrences'] = occurrences_by_festival.get(item['id'], [])
            status = festival_date_status(item)
            item['date_status'] = status['status']
            item['date_label'] = status['label']
            item['source_label'] = festival_source_label(item)
        return result

    CIRCUIT_STOP_FIELDS = ('stop_order', 'notes', 'name', 'slug', 'category', 'image_url',
                           'description', 'how_to_reach', 'district', 'state', 'state_slug',
                           'latitude', 'longitude')

    def circuit_stops(ids):
        stops = {}
        for row in rows_chunked(
            '''SELECT cp.circuit_id, cp.stop_order, cp.notes, p.name, p.slug, p.category, p.image_url,
                p.description, p.how_to_reach, d.name AS district, r.name AS state, r.slug AS state_slug,
                p.latitude, p.longitude
                FROM circuit_places cp
                JOIN places p ON p.id=cp.place_id
                JOIN districts d ON d.id=p.district_id
                JOIN regions r ON r.id=d.region_id
                WHERE cp.circuit_id IN ({placeholders})
                ORDER BY cp.circuit_id, cp.stop_order''',
            ids,
        ):
            stops.setdefault(row['circuit_id'], []).append(
                {key: row[key] for key in CIRCUIT_STOP_FIELDS}
            )
        return stops

    @app.get('/api/circuits')
    def api_circuits():
        circuits_list = rows(
            "SELECT * FROM circuits ORDER BY (slug='char-dham') DESC, id"
        )
        if not circuits_list:
            return circuits_list
        stops = circuit_stops([c['id'] for c in circuits_list])
        for c in circuits_list:
            c['stops'] = stops.get(c['id'], [])
        return circuits_list

    @app.get('/api/circuits/{slug}')
    def api_circuit(slug: str):
        if slug == 'sacred-char-dham-shakti-peethas':
            slug = 'char-dham'
        c = one('SELECT * FROM circuits WHERE slug=?', (slug,))
        c['stops'] = circuit_stops([c['id']]).get(c['id'], [])
        return c

    @app.get('/healthz')
    def health():
        return {'status': 'ok', 'places': rows('SELECT COUNT(*) AS n FROM places')[0]['n']}

    def directory_counts():
        with connection() as db:
            return {
                'states': db.execute("SELECT COUNT(*) FROM regions WHERE kind='state'").fetchone()[0],
                'union_territories': db.execute("SELECT COUNT(*) FROM regions WHERE kind='union_territory'").fetchone()[0],
                'districts': db.execute('SELECT COUNT(*) FROM districts').fetchone()[0],
                'places': db.execute('SELECT COUNT(*) FROM places').fetchone()[0],
            }

    def editorial_status():
        with connection() as db:
            detailed_places = db.execute('SELECT COUNT(*) FROM places').fetchone()[0]
            reviewed_places = db.execute(
                "SELECT COUNT(*) FROM places WHERE verification_status='verified'"
            ).fetchone()[0]
            confirmed_festival_dates = db.execute('''SELECT COUNT(*) FROM (
                SELECT festival_id, starts_on, ends_on, source_url
                FROM festival_occurrences GROUP BY festival_id, starts_on, ends_on, source_url
            )''').fetchone()[0]
            return {
                'detailed_places': detailed_places,
                'reviewed_places': reviewed_places,
                'unreviewed_places': detailed_places - reviewed_places,
                'confirmed_festival_dates': confirmed_festival_dates,
            }

    @app.get('/api/editorial-status')
    def editorial_status_api():
        return editorial_status()

    def insights_data():
        """Aggregate the directory from stored fields only; no inferred values."""
        counts = directory_counts()
        with connection() as db:
            total_festivals = db.execute('SELECT COUNT(*) FROM festivals').fetchone()[0]
            total_circuits = db.execute('SELECT COUNT(*) FROM circuits').fetchone()[0]
            unesco_places = db.execute(
                'SELECT COUNT(*) FROM places WHERE heritage_id IS NOT NULL'
            ).fetchone()[0]
            verified_places = db.execute(
                "SELECT COUNT(*) FROM places WHERE verification_status='verified'"
            ).fetchone()[0]
            source_linked_places = db.execute(
                "SELECT COUNT(*) FROM places WHERE TRIM(source_url) <> ''"
            ).fetchone()[0]
            image_places = db.execute(
                "SELECT COUNT(*) FROM places WHERE TRIM(image_url) <> ''"
            ).fetchone()[0]
            accessibility = {
                row['accessibility_status']: row['n']
                for row in db.execute(
                    'SELECT accessibility_status, COUNT(*) AS n FROM places GROUP BY accessibility_status'
                )
            }
            category_mix = [
                dict(row) for row in db.execute(
                    '''SELECT category, COUNT(*) AS places FROM places
                       GROUP BY category ORDER BY places DESC, category'''
                )
            ]
            top_regions = [
                dict(row) for row in db.execute(
                    '''SELECT r.name, r.slug, r.kind, COUNT(DISTINCT d.id) AS districts,
                              COUNT(p.id) AS places
                       FROM regions r
                       LEFT JOIN districts d ON d.region_id=r.id
                       LEFT JOIN places p ON p.district_id=d.id
                       GROUP BY r.id ORDER BY places DESC, r.name LIMIT 10'''
                )
            ]
            district_row = db.execute(
                '''SELECT COUNT(*) AS total,
                          SUM(CASE WHEN place_count > 0 THEN 1 ELSE 0 END) AS with_places
                   FROM (
                       SELECT d.id, COUNT(p.id) AS place_count
                       FROM districts d LEFT JOIN places p ON p.district_id=d.id
                       GROUP BY d.id
                   )'''
            ).fetchone()
            festival_sources = [
                dict(row) for row in db.execute(
                    '''SELECT source_kind, COUNT(*) AS festivals FROM festivals
                       GROUP BY source_kind ORDER BY festivals DESC, source_kind'''
                )
            ]

        total_places = counts['places']
        documented_accessibility = total_places - accessibility.get('unknown', 0)
        top_five_places = sum(item['places'] for item in top_regions[:5])
        district_total = district_row['total'] or 0
        districts_with_places = district_row['with_places'] or 0
        return {
            **counts,
            'festivals': total_festivals,
            'circuits': total_circuits,
            'unesco_places': unesco_places,
            'verified_places': verified_places,
            'source_linked_places': source_linked_places,
            'image_places': image_places,
            'accessibility': accessibility,
            'accessibility_documented': documented_accessibility,
            'accessibility_documented_pct': round(documented_accessibility / total_places * 100, 1) if total_places else 0,
            'category_mix': category_mix,
            'top_regions': top_regions,
            'top_five_share_pct': round(top_five_places / total_places * 100, 1) if total_places else 0,
            'districts_with_places': districts_with_places,
            'districts_without_places': district_total - districts_with_places,
            'avg_places_per_district': round(total_places / district_total, 1) if district_total else 0,
            'festival_sources': festival_sources,
        }

    @app.get('/api/insights')
    def insights_api():
        return insights_data()

    def page_document(title, content, description='Explore states, districts, heritage, beaches, mountains, culture and festivals across India.', canonical_path='/', json_ld=None, og_image='/assets/state-cover.svg', noindex=False, needs_map=False, active_nav=''):
        counts = directory_counts()
        leaflet_css = '''<link rel="stylesheet" href="/vendor/leaflet/leaflet.css"><link rel="stylesheet" href="/vendor/leaflet/MarkerCluster.css"><link rel="stylesheet" href="/vendor/leaflet/MarkerCluster.Default.css">''' if needs_map else ''
        leaflet_js = '''<script src="/vendor/leaflet/leaflet.js"></script><script src="/vendor/leaflet/leaflet.markercluster.js"></script>''' if needs_map else ''
        hero_preload = ''
        if canonical_path == '/':
            hero_entry = IMAGE_MANIFEST.get('places/puri-jagannath-temple.jpg')
            if hero_entry:
                hero_preload = f'<link rel="preload" as="image" href="{escape(hero_entry[2][-1][2], quote=True)}" type="image/webp" fetchpriority="high">'
        canonical_url = SITE_URL + canonical_path
        robots_meta = '<meta name="robots" content="noindex, follow">' if noindex else ''
        # Avoid titles like "India Explorer · India Explorer" while keeping the
        # brand suffix on every other page.
        page_title = title if 'India Explorer' in title else f'{title} · India Explorer'
        json_ld_html = ''
        if json_ld:
            ld_items = json_ld if isinstance(json_ld, list) else [json_ld]
            json_ld_scripts = []
            for item in ld_items:
                if item:
                    raw_json = json.dumps(item, ensure_ascii=False).replace('</script>', '<\\/script>').replace('<!--', '<\\!--')
                    json_ld_scripts.append(f'<script type="application/ld+json">{raw_json}</script>')
            if json_ld_scripts:
                json_ld_html = '\n' + '\n'.join(json_ld_scripts)
        return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="{escape(description, quote=True)}"><meta property="og:title" content="{escape(title, quote=True)}"><meta property="og:description" content="{escape(description, quote=True)}"><meta property="og:type" content="website"><meta property="og:image" content="{escape(SITE_URL + og_image, quote=True)}"><meta property="og:url" content="{escape(canonical_url, quote=True)}"><meta name="twitter:card" content="summary_large_image"><link rel="canonical" href="{escape(canonical_url, quote=True)}">{robots_meta}{json_ld_html}
<title>{escape(page_title)}</title><meta name="theme-color" content="#244b3c"><link rel="icon" href="data:,"><link rel="stylesheet" href="/style.css?v=20261226-redesign2">{hero_preload}{leaflet_css}</head>
<body data-app="india-explorer" data-server-rendered="true"><a class="skip-link" href="#app">Skip to content</a><header class="nav"><div class="nav-left"><button class="profile-toggle" id="profile-toggle" type="button" aria-label="Open traveler profile" aria-expanded="false" aria-controls="profile-drawer"><span class="profile-toggle-bars" aria-hidden="true"><span></span><span></span><span></span></span></button><a class="brand" href="/" aria-label="IndiaExplorer home"><svg class="brand-emblem" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><circle cx="16" cy="16" r="14.5" stroke="currentColor" stroke-width="1.5" stroke-opacity="0.25"/><circle cx="16" cy="16" r="12" fill="currentColor" fill-opacity="0.06"/><path d="M16 3L18.2 12.8L28 15L18.2 17.2L16 27L13.8 17.2L4 15L13.8 12.8L16 3Z" fill="url(#brandGrad)"/><circle cx="16" cy="16" r="3" fill="var(--surface)"/><circle cx="16" cy="16" r="1.6" fill="var(--orange)"/><defs><linearGradient id="brandGrad" x1="4" y1="3" x2="28" y2="27" gradientUnits="userSpaceOnUse"><stop stop-color="#fecfad"/><stop offset="0.5" stop-color="#9d6752"/><stop offset="1" stop-color="#627b93"/></linearGradient></defs></svg><span class="brand-text">India<span class="brand-highlight">Explorer</span></span></a></div><button class="menu-toggle" id="menu-toggle" aria-label="Open navigation" aria-expanded="false">☰</button>
<nav class="nav-links" id="nav-links" aria-label="Main navigation"><a href="/explore">Explore</a><a href="/area">States</a><a href="/circuits">Travel trails</a><a href="/festivals">Festival calendar</a><a href="/insights">Data insights</a><button type="button" class="nav-search-link" id="spotlight-btn" aria-label="⌕ Search ⌘K destinations">⌕ <span>Search</span> <kbd class="kbd-hint">⌘K</kbd></button><a href="/saved">♡ Favorites <span id="saved-count">0</span></a><a href="/about">About</a><button class="theme-toggle" id="theme-toggle" type="button" aria-label="Light theme">☀ <span>Light</span></button></nav></header>
<div class="profile-scrim" id="profile-scrim" hidden></div>
<aside class="profile-drawer" id="profile-drawer" role="dialog" aria-modal="true" aria-label="Traveler profile" aria-hidden="true" tabindex="-1" inert>
<div class="profile-head"><span class="profile-avatar" id="profile-avatar" aria-hidden="true">🧭</span><div class="profile-identity"><p class="eyebrow">Traveler profile</p><strong id="profile-name-display">Guest traveler</strong><small>Saved on this device</small></div><button class="profile-close" id="profile-close" type="button" aria-label="Close profile">✕</button></div>
<form class="profile-form" id="profile-form">
<label class="profile-field">Display name<input id="profile-name" name="name" type="text" maxlength="40" autocomplete="nickname" placeholder="e.g. Asha"></label>
<fieldset class="profile-avatar-field"><legend>Avatar</legend><div class="profile-avatar-options" id="profile-avatar-options"></div><label class="profile-upload">Upload photo<input id="profile-avatar-upload" type="file" accept="image/*"></label><p class="profile-avatar-hint">Pick an emoji or a small photo. Photos are resized to 128 px and stay on this device.</p></fieldset>
<fieldset class="profile-interests"><legend>Travel interests</legend><div class="profile-chips" id="profile-interests"></div></fieldset>
<button class="button profile-save" type="submit">Save profile</button>
<p class="profile-status" id="profile-status" role="status" aria-live="polite"></p>
</form>
<section class="profile-section"><div class="profile-section-head"><h3>Saved places</h3><span class="profile-badge" id="profile-saved-count">0</span></div><ul class="profile-list" id="profile-saved-list"><li class="profile-empty">No saved places yet. Tap ♡ on any destination.</li></ul></section>
<section class="profile-section"><div class="profile-section-head"><h3>Recently viewed</h3></div><ul class="profile-list" id="profile-recent-list"><li class="profile-empty">Places you view will appear here.</li></ul></section>
<section class="profile-section"><div class="profile-section-head"><h3>Collections</h3></div><form class="profile-collection-form" id="collection-form"><input id="collection-name" maxlength="40" placeholder="New collection name" aria-label="New collection name"><button type="submit">Create</button></form><ul class="profile-collection-list" id="profile-collection-list"></ul><p class="profile-hint">Group saved places, then copy a link that opens the same itinerary anywhere.</p></section>
<div class="profile-actions"><button class="profile-action" id="profile-theme" type="button">☾ Switch to dark mode</button><button class="profile-action profile-reset" id="profile-reset" type="button">Reset local data</button></div>
<p class="profile-footnote">No account needed. Your name, favorites and history stay in this browser only.</p>
</aside>
<main id="app" tabindex="-1">{content}</main><nav class="mobile-bottom-nav" aria-label="Quick navigation"><a href="/" class="{"active" if active_nav == "home" or (not active_nav and canonical_path == "/") else ""}"><span aria-hidden="true">⌂</span>Home</a><a href="/explore" class="{"active" if active_nav == "explore" else ""}"><span aria-hidden="true">⌕</span>Explore</a><a href="/explore?view=map" class="{"active" if active_nav == "map" else ""}"><span aria-hidden="true">◈</span>Map</a><a href="/saved" class="{"active" if active_nav == "saved" or (not active_nav and canonical_path == "/saved") else ""}"><span aria-hidden="true">♡</span>Saved</a><a href="/area" class="{"active" if active_nav == "more" or (not active_nav and (canonical_path.startswith("/state") or canonical_path.startswith("/district") or canonical_path == "/area")) else ""}"><span aria-hidden="true">⋯</span>More</a></nav><div id="spotlight-overlay" class="spotlight-overlay" aria-hidden="true" inert style="display:none;"><div class="spotlight-modal" role="dialog" aria-modal="true" aria-label="Search destinations" aria-describedby="spotlight-hint-text"><div class="spotlight-input-wrap"><span class="spotlight-icon" aria-hidden="true">⌕</span><label class="visually-hidden" for="spotlight-input">Search destinations, districts, states, festivals and local food</label><input type="text" id="spotlight-input" placeholder="Type a destination, district, state, festival or dish... (Esc to close)" autocomplete="off" spellcheck="false" aria-label="Search destinations, districts, states, festivals and local food"><button type="button" id="spotlight-close" class="spotlight-close-btn" aria-label="Close search">✕</button></div><div class="spotlight-tags-strip" aria-label="Trending searches"><span id="spotlight-hint-text">Trending:</span><button type="button" class="spotlight-tag" data-q="Taj Mahal">Taj Mahal</button><button type="button" class="spotlight-tag" data-q="Chandigarh">Chandigarh</button><button type="button" class="spotlight-tag" data-q="Puri">Puri</button><button type="button" class="spotlight-tag" data-q="Goa">Goa</button><button type="button" class="spotlight-tag" data-q="Spiti">Spiti</button><button type="button" class="spotlight-tag" data-q="Sikkim">Sikkim</button></div><div id="spotlight-results" class="spotlight-results" role="region" aria-live="polite" aria-label="Search results"><div class="spotlight-hint">Instant live search across all {counts['places']} destinations, {counts['districts']} districts, {counts['states'] + counts['union_territories']} regions, foods & trails across India...</div></div></div></div><button type="button" id="back-to-top" class="back-to-top" aria-label="Back to top" title="Back to top">↑</button><footer><div class="footer-inner"><div><a class="brand" href="/"><svg class="brand-emblem" viewBox="0 0 32 32" fill="none" xmlns="http://www.w3.org/2000/svg" aria-hidden="true"><circle cx="16" cy="16" r="14.5" stroke="currentColor" stroke-width="1.5" stroke-opacity="0.25"/><circle cx="16" cy="16" r="12" fill="currentColor" fill-opacity="0.06"/><path d="M16 3L18.2 12.8L28 15L18.2 17.2L16 27L13.8 17.2L4 15L13.8 12.8L16 3Z" fill="url(#brandGradF)"/><circle cx="16" cy="16" r="3" fill="var(--surface)"/><circle cx="16" cy="16" r="1.6" fill="var(--orange)"/><defs><linearGradient id="brandGradF" x1="4" y1="3" x2="28" y2="27" gradientUnits="userSpaceOnUse"><stop stop-color="#fecfad"/><stop offset="0.5" stop-color="#9d6752"/><stop offset="1" stop-color="#627b93"/></linearGradient></defs></svg><span class="brand-text">India<span class="brand-highlight">Explorer</span></span></a><p>Find a place to visit. Find a place to belong.</p></div><nav class="footer-links" aria-label="Footer"><a href="/explore">Explore</a><a href="/search">Search</a><a href="/area">States & UTs</a><a href="/circuits">Travel trails</a><a href="/festivals">Festivals</a><a href="/saved">Favorites</a><a href="/about">About</a></nav><small>{counts['states']} states · {counts['union_territories']} union territories · {counts['districts']} district entries · {counts['places']} detailed places<br>Editorial sample: verify schedules and practical details with official sources.</small></div></footer>{leaflet_js}<script src="/app.js?v=20261226-redesign2"></script></body></html>'''

    def server_place_card(item):
        image_url = item.get('image_url') or fallback_image(item.get('state_slug'))
        category = escape(item.get('category') or 'Destination')
        desig = item.get('heritage_designation')
        if desig == 'world_heritage_site':
            badge = 'UNESCO World Heritage'
        elif desig == 'component_site':
            badge = 'UNESCO Component'
        elif desig == 'tentative_list':
            badge = 'UNESCO Tentative List'
        else:
            badge = CATEGORY_BADGE_LABELS.get(item.get('category'), category)
        fee_text = item.get('entry_fee') or ''
        fee_badge = f'<span class="badge fee-badge">🎟 {escape(fee_text)}</span>' if is_documented(fee_text) else ''
        location = display_location(item)
        location_display = f'📍 {escape(location)}' if location else ''
        months = ', '.join(MONTH_NAMES[month - 1] for month in item.get('best_months', []))
        generic_winter_months = {1, 2, 3, 10, 11, 12}
        timing = f'Best in {escape(months)}' if months and set(item.get('best_months', [])) != generic_winter_months else ''
        reason_html = f'<p class="card-reason">{escape(item["reason"])}</p>' if item.get('reason') else ''
        return f'''<article class="card place-card" data-category="{escape(item.get('category',''))}"><a href="/place/{escape(item['slug'])}" class="art">{responsive_img(image_url, f"{item['name']} destination photo")}<span class="badge">{escape(badge)}</span>{fee_badge}</a><div class="card-body"><div class="meta">{location_display}</div><h3><a href="/place/{escape(item['slug'])}">{escape(item['name'])}</a></h3>{reason_html}<p>{escape(item['description'])}</p><div class="card-bottom"><span>{timing}</span><button class="save" data-save="{escape(item['slug'])}" data-name="{escape(item['name'], quote=True)}" aria-pressed="false" aria-label="Save {escape(item['name'])}">♡ Save</button></div></div></article>'''

    def category_filter_strip(places_list):
        if len(places_list) < 4:
            return ''
        cats = sorted(set(p.get('category', '') for p in places_list if p.get('category')))
        pills = [f'<button type="button" class="cat-pill active" data-filter="all">All ({len(places_list)})</button>']
        for c in cats:
            cnt = sum(1 for p in places_list if p.get('category') == c)
            label = CATEGORY_FILTER_LABELS.get(c, c.title())
            pills.append(f'<button type="button" class="cat-pill" data-filter="{c}">{label} ({cnt})</button>')
        return f'<div class="category-filter-strip" id="category-filter-strip">{"".join(pills)}</div>'

    def server_cards(items):
        return '<div class="cards">' + ''.join(server_place_card(item) for item in items) + '</div>' if items else '<p class="empty">No detailed places match this selection yet.</p>'

    def server_search_result(item):
        kind = item['kind']
        label = SEARCH_KIND_LABELS.get(kind, 'Entry')
        icon = SEARCH_KIND_ICONS.get(kind, '•')
        url = escape(item['url'], quote=True)
        name = escape(item['name'])
        image = item.get('image_url') or ''
        if kind == 'place' and image:
            art = f'<a class="search-result-art" href="{url}">{responsive_img(image, f"{item['name']} destination photo")}</a>'
        else:
            art = f'<span class="search-result-icon" aria-hidden="true">{icon}</span>'
        location = item.get('location') or ''
        location_html = f'<span>{escape(location)}</span>' if location else ''
        category = item.get('category') or ''
        kind_text = label
        if kind == 'place' and category:
            category_label = CATEGORY_BADGE_LABELS.get(
                category, category.replace('-', ' ').title()
            )
            kind_text = f'{label} · {category_label}'
        matched = item.get('matched_terms') or []
        matched_html = (
            f'<span class="search-matched">Matched: {escape(", ".join(matched))}</span>'
            if matched else ''
        )
        source = item.get('source_url') or ''
        source_html = (
            f'<a href="{escape(source, quote=True)}" target="_blank" rel="noopener noreferrer">Official source ↗</a>'
            if source else ''
        )
        return f'''<article class="search-result" data-kind="{escape(kind)}">{art}<div class="search-result-body"><div class="meta"><span class="search-kind">{icon} {escape(kind_text)}</span>{location_html}</div><h3><a href="{url}">{name}</a></h3><p>{escape(item.get('snippet') or item.get('summary') or '')}</p><div class="search-result-foot">{matched_html}<span class="search-citations"><a href="{url}">Directory entry</a>{source_html}</span></div></div></article>'''

    def fallback_image(state):
        return STATE_COVER_IMAGES.get(state) or (f'/assets/states/{state}.jpg' if state else '/assets/state-cover.svg')

    def picture_slideshow_html(slides, class_name, label, badge='', element_id=''):
        """Server-rendered twin of public/app.js pictureSlideshowHtml()."""
        def dots_html(active_index):
            return ''.join(
                f'<button type="button" class="hero-dot {"active" if j == active_index else ""}" data-slide-index="{j}" data-picture-slide-dot="true" aria-label="Show slide {j + 1}: {escape(slide[2], quote=True)}"></button>'
                for j, slide in enumerate(slides)
            )
        slides_html = ''.join(
            f'''<div class="hero-slide {'active' if i == 0 else ''}" style="background-image:{hero_background(img, 'linear-gradient(180deg,rgba(13,14,13,0.14) 0%,rgba(13,14,13,0.82) 100%),')}" data-href="{escape(href, quote=True)}" data-picture-slide="true" aria-hidden="{'false' if i == 0 else 'true'}"{' inert' if i != 0 else ''}><div class="hero-art-caption"><a class="hero-art-state-link" href="{escape(state_href, quote=True)}">{escape(sub)}</a><a class="hero-art-place-link" href="{escape(href, quote=True)}">{escape(title)}</a><div class="hero-dots" aria-label="Slideshow navigation">{dots_html(i)}</div></div></div>'''
            for i, (img, sub, title, href, state_href) in enumerate(slides)
        )
        id_attr = f' id="{escape(element_id, quote=True)}"' if element_id else ''
        return f'''<div{id_attr} class="{escape(class_name, quote=True)}" data-picture-slideshow="true" role="region" aria-label="{escape(label, quote=True)}"><div class="hero-slides">{slides_html}</div>{badge}</div>'''

    def server_circuit_slides(c):
        stops = c.get('stops') or []
        if not stops:
            return [(c.get('cover_image_url') or '/assets/state-cover.svg', 'India', c['name'], f"/circuit/{c['slug']}", '/circuits')]
        return [
            (
                s.get('image_url') or fallback_image(s.get('state_slug')),
                f"{s['district']}, {s['state']}",
                s['name'],
                f"/place/{s['slug']}",
                f"/state/{s['state_slug']}" if s.get('state_slug') else '/area',
            )
            for s in stops
        ]

    def server_hero_slideshow():
        slides = [
            ('/assets/places/puri-jagannath-temple.jpg', 'Puri, Odisha', 'Shree Jagannath Temple', '/place/puri-jagannath-temple', '/state/odisha'),
            ('/assets/places/mysuru-palace.jpg', 'Mysuru, Karnataka', 'Mysuru Palace', '/place/mysuru-palace', '/state/karnataka'),
            ('/assets/places/hampi-group-of-monuments.jpg', 'Vijayanagara, Karnataka', 'Hampi Group of Monuments', '/place/hampi-group-of-monuments', '/state/karnataka'),
            ('/assets/places/badami-cave-temples.jpg', 'Bagalkote, Karnataka', 'Badami Cave Temples', '/place/badami-cave-temples', '/state/karnataka'),
            ('/assets/places/gokarna-and-om-beach.jpg', 'Uttara Kannada, Karnataka', 'Gokarna & Om Beach', '/place/gokarna-and-om-beach', '/state/karnataka'),
            ('/assets/places/bandipur-tiger-reserve.jpg', 'Chamarajanagar, Karnataka', 'Bandipur Tiger Reserve', '/place/bandipur-tiger-reserve', '/state/karnataka'),
            ('/assets/places/ananta-basudeva-temple.jpg', 'Bhubaneswar, Odisha', 'Ananta Basudeva Temple', '/place/ananta-basudeva-temple', '/state/odisha'),
            ('/assets/places/barehipani-waterfall.jpg', 'Mayurbhanj, Odisha', 'Barehipani Waterfall', '/place/barehipani-waterfall', '/state/odisha'),
            ('/assets/places/mangalajodi.jpg', 'Khordha, Odisha', 'Mangalajodi', '/place/mangalajodi', '/state/odisha'),
            ('/assets/places/maa-kalijai-temple.jpg', 'Khordha, Odisha', 'Maa Kalijai Temple', '/place/maa-kalijai-temple', '/state/odisha'),
            ('/assets/places/satapada-chilika.jpg', 'Puri, Odisha', 'Satapada (Chilika)', '/place/satapada-chilika', '/state/odisha'),
            ('/assets/places/udayagiri-monastery.jpg', 'Jajpur, Odisha', 'Udayagiri Monastery', '/place/udayagiri-monastery', '/state/odisha'),
        ]
        return picture_slideshow_html(slides, 'hero-art', 'Featured destinations slideshow', element_id='hero-slideshow')

    def server_region_link(region):
        cover = region.get('cover_image_url') or fallback_image(region.get('slug'))
        kind = escape(region['kind'].replace('_', ' ').title())
        places_badge = f"{region['place_count']} destinations covered" if region.get('place_count') else "Directory coverage"
        return f'''<a class="card region-card" href="/state/{escape(region['slug'])}" data-name="{escape(region['name'].lower(), quote=True)}" data-places="{region.get('place_count', 0)}" data-districts="{region.get('district_count', 0)}"><div class="art">{responsive_img(cover, f"{region['name']} destination image")}</div><div class="card-body"><div class="meta">{kind} · {region['district_count']} administrative districts</div><h3>{escape(region['name'])} <span class="arrow">↗</span></h3><p>{escape(region['description'])}</p><div class="card-bottom"><span>📍 {places_badge}</span><span class="source">Explore ↗</span></div></div></a>'''

    def server_festival_card(item):
        locations = []
        for d in item.get('districts', []):
            st = d.get('state', '')
            dt = d.get('name', '')
            locations.append(f'<span class="festival-location">📍 <strong>{escape(st)}</strong>: <a href="/district/{escape(d["slug"])}">{escape(dt)}</a></span>')
        locations_html = ' '.join(locations) if locations else '<span class="festival-location">📍 Pan-India</span>'

        name = item['name'].lower()
        if any(term in name for term in ('music', 'dance', 'utsav', 'hornbill', 'cultural', 'theatre')):
            festival_type = 'Music & Culture'
        elif any(term in name for term in ('bird', 'flamingo', 'kite', 'rose', 'flower', 'waterfall', 'safari', 'nature')):
            festival_type = 'Nature & Outdoors'
        elif any(term in name for term in ('harvest', 'nuakhai', 'pongal', 'onam', 'makar', 'lohri', 'baisakhi')):
            festival_type = 'Harvest'
        elif any(term in name for term in ('fair', 'mela', 'yatra', 'carnival', 'desert', 'procession', 'rally')):
            festival_type = 'Fair & Procession'
        elif any(term in name for term in ('temple', 'pooram', 'jayanti', 'puja', 'shivratri', 'holi', 'diwali', 'navratri', 'garba', 'eid', 'christmas', 'gurpurab', 'sankranti', 'chhath', 'karva', 'raksha', 'dussehra', 'janmashtami', 'ram navami', 'guru', 'sai', 'thai', 'pongala', 'theyyam', 'bihu', 'ambubachi', 'vishu', 'onam')):
            festival_type = 'Religious & Community'
        else:
            festival_type = 'Culture & Heritage'
        kind_badge = f'<span class="badge" style="font-size:11px;padding:2px 8px;">{escape(festival_type)}</span>'

        date_info = f'🗓 {escape(item.get("date_label") or festival_date_status(item)["label"])}'
        source_link = f'<a class="source" href="{escape(item["source_url"], quote=True)}" target="_blank" rel="noopener noreferrer">{escape(festival_source_label(item))}</a>' if item.get('source_url') else ''
        return f'''<article class="card festival-card"><div class="card-body"><div class="meta" style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;">{locations_html}{kind_badge}</div><h3>{escape(item['name'])}</h3><p>{escape(item['description'])}</p><div class="card-bottom"><span>{date_info}</span>{source_link}</div></div></article>'''

    def server_circuit_card(c):
        stops_count = len(c.get('stops', []))
        stops_preview = ' → '.join(escape(s['name']) for s in c.get('stops', [])[:3])
        if stops_count > 3:
            stops_preview += f' and {stops_count - 3} more'
        if c['slug'] == 'char-dham':
            stops_preview += ' · multi-region — plan separate legs'
        badge = f'<a class="badge" href="/circuit/{escape(c["slug"], quote=True)}">🧭 {stops_count} stops</a>'
        art = picture_slideshow_html(server_circuit_slides(c), 'art circuit-art', f'{c["name"]} trail photo slideshow', badge=badge)
        return f'''<article class="card circuit-card">{art}<div class="card-body"><div class="meta">Trail · {stops_count} curated stops</div><h2><a href="/circuit/{escape(c['slug'])}">{escape(c['name'])} <span class="arrow">↗</span></a></h2><p>{escape(c['description'])}</p><div class="circuit-route-preview"><strong>Stops:</strong> {stops_preview}</div><div class="card-bottom"><span>Confirm route details locally</span><a class="button secondary compact" href="/circuit/{escape(c['slug'])}">Explore trail ↗</a></div></div></article>'''

    def month_tabs_html(active_month=None):
        tabs = [f'<a href="/festivals" class="month-tab {"active" if active_month is None else ""}">All Months</a>']
        for i, name in enumerate(MONTH_NAMES, 1):
            is_act = active_month == i
            tabs.append(f'<a href="/festivals?month={i}" class="month-tab {"active" if is_act else ""}">{name[:3]}</a>')
        return f'<nav class="month-selector-tabs" aria-label="Filter festivals by month">{"".join(tabs)}</nav>'

    def server_filters(query):
        params = query.copy()
        options = '<option value="">All states and UTs</option>' + ''.join(f'''<option value="{escape(region['slug'])}" {'selected' if params.get('state') == region['slug'] else ''}>{escape(region['name'])}</option>''' for region in states())
        categories = ['heritage', 'beach', 'nature', 'spiritual', 'culture', 'wildlife', 'adventure', 'landmark']
        category_options = '<option value="">Any interest</option>' + ''.join(f'''<option value="{item}" {'selected' if params.get('category') == item else ''}>{item.title()}</option>''' for item in categories)
        month_options = '<option value="">Any month</option>' + ''.join(f'''<option value="{n}" {'selected' if params.get('month') == str(n) else ''}>{name}</option>''' for n, name in enumerate(MONTH_NAMES, 1))
        return f'''<form method="get" action="/explore" class="filters"><div class="filter-search"><span>⌕</span><input name="q" placeholder="Search places or districts" aria-label="Search places or districts" value="{escape(params.get('q', ''), quote=True)}"></div><select name="state" aria-label="State">{options}</select><select name="month" aria-label="Best travel month">{month_options}</select><select name="category" aria-label="Interest">{category_options}</select><label class="check"><input type="checkbox" name="unesco" value="true" {'checked' if params.get('unesco') == 'true' else ''}> UNESCO only</label><button class="button">Find places</button></form>'''


    REDESIGN_REGIONS = [
        ('North', 'himachal-pradesh', 'Mountains & valleys'),
        ('South', 'karnataka', 'Heritage & coast'),
        ('East', 'odisha', 'Temples & coastline'),
        ('West', 'goa', 'Beaches & culture'),
        ('North-East', 'arunachal-pradesh', 'Himalayan frontiers'),
    ]
    REDESIGN_EXPERIENCES = [
        ('heritage', 'Heritage', 'amber-fort', 'Monuments & forts'),
        ('nature', 'Nature', 'alappuzha-backwaters', 'Valleys & water'),
        ('beach', 'Beaches', 'palolem-beach', 'Coastlines'),
        ('wildlife', 'Wildlife', 'khangchendzonga-national-park', 'Parks & sanctuaries'),
        ('spiritual', 'Spiritual', 'jakhu-temple', 'Temples & traditions'),
        ('culture', 'Culture', 'fontainhas', 'Art & local life'),
    ]

    def redesign_bg(img_path):
        webp = img_path.rsplit('.', 1)[0] + '-960.webp'
        return f"background-image:image-set(url('{webp}') type('image/webp'), url('{img_path}') type('image/jpeg'));"

    def redesign_region_rail():
        tiles = []
        for label, slug, tagline in REDESIGN_REGIONS:
            region = next((r for r in states() if r['slug'] == slug), None)
            name = region['name'] if region else slug.replace('-', ' ').title()
            cover = (region or {}).get('cover_image_url') or fallback_image(slug)
            tiles.append(
                f'<a class="region-tile" href="/state/{escape(slug)}" style="{redesign_bg(cover)}">'
                f'<small>{escape(label)}</small><strong>{escape(name)}</strong>'
                f'<span>{escape(tagline)}</span></a>'
            )
        return '<div class="region-rail">' + ''.join(tiles) + '</div>'

    def redesign_experience_grid():
        tiles = []
        for category, label, place_slug, tagline in REDESIGN_EXPERIENCES:
            cover = f'/assets/places/{place_slug}.jpg'
            tiles.append(
                f'<a class="experience-tile" href="/explore?category={category}" style="{redesign_bg(cover)}">'
                f'<span><strong>{escape(label)}</strong><small>{escape(tagline)}</small></span></a>'
            )
        return '<div class="experience-grid">' + ''.join(tiles) + '</div>'

    def redesign_filter_chips(query):
        labels = [('q', 'Search'), ('state', 'State'), ('month', 'Month'), ('category', 'Interest'), ('unesco', 'UNESCO')]
        chips = []
        for key, label in labels:
            value = query.get(key, '')
            if not value:
                continue
            if key == 'state':
                match = next((r['name'] for r in states() if r['slug'] == value), value)
            elif key == 'month':
                match = MONTH_NAMES[int(value) - 1] if value.isdigit() and 1 <= int(value) <= 12 else value
            elif key == 'unesco':
                match = 'World Heritage only'
            else:
                match = value
            remaining = {k: v for k, v in query.items() if v and k != key}
            qs = urllib.parse.urlencode(remaining)
            href = '/explore' + (f'?{qs}' if qs else '')
            chips.append(f'<a class="filter-chip" href="{escape(href, quote=True)}">{escape(label)}: {escape(match)} <span aria-hidden="true">?</span></a>')
        if chips:
            chips.append('<a class="filter-chip clear" href="/explore">Clear all filters</a>')
            return '<div class="filter-chips" aria-label="Active filters">' + ''.join(chips) + '</div>'
        return ''

    @app.get('/', response_class=HTMLResponse)
    def rendered_home():
        regions = states()
        featured = enrich_places(rows(place_select + ' ORDER BY (p.heritage_id IS NOT NULL) DESC, p.id LIMIT 6'))
        featured_states = [r for r in regions if r['slug'] in ('odisha', 'goa', 'himachal-pradesh', 'arunachal-pradesh', 'karnataka', 'rajasthan')][:6]
        state_cards = ''.join(server_region_link(r) for r in featured_states)
        hero_slideshow = server_hero_slideshow()

        counts = directory_counts()
        featured_festivals = [f for f in festivals(month=None, district='') if f.get('source_url')][:4]
        featured_circuits = api_circuits()[:3]
        region_rail = redesign_region_rail()
        experience_grid = redesign_experience_grid()
        content = f'''<section class="hero hero-immersive">
  {hero_slideshow}
  <div class="hero-immersive-content">
    <p class="eyebrow">Discover India, beautifully</p>
    <h1>Discover Incredible<br><span>India.</span></h1>
    <p class="hero-lead">Every destination has a story.</p>
    <form method="get" action="/explore" class="hero-search" id="home-search"><span>⌕</span><input name="q" placeholder="Search places, states, districts…" aria-label="Search places, states or districts"><button type="submit">Search</button></form>
    <p class="hero-search-note"><a href="/search">Ask the directory →</a> Grounded answers with citations.</p>
    <a class="hero-scroll" href="#explore-regions">Explore India ↓</a>
  </div>
</section>
<section class="stats-strip" aria-label="Directory coverage"><div class="stats-grid">
  <div class="stat-item"><strong>{counts['states']}</strong><span>States</span></div>
  <div class="stat-item"><strong>{counts['union_territories']}</strong><span>Union Territories</span></div>
  <div class="stat-item"><strong>{counts['districts']}</strong><span>Districts</span></div>
  <div class="stat-item"><strong>{counts['places']}</strong><span>Destinations</span></div>
</div><p class="stats-caption">{counts['places']} detailed places, {len(featured_festivals)} featured festivals and {len(featured_circuits)} travel trails · <a href="/insights">source-backed directory insights</a></p></section>
<section class="section" id="explore-regions"><div class="section-head"><div><p class="eyebrow">Explore India</p><h2>Find your region.</h2></div><a href="/area">All {counts['states']} states & {counts['union_territories']} UTs ↗</a></div>{region_rail}</section>
<section class="section personalised-section" id="personalised-section" hidden><div class="section-head"><div><p class="eyebrow">Based on your traveler profile</p><h2 id="personalised-heading">Picked for your interests</h2></div><a href="/explore">View all ↗</a></div><div class="cards" id="personalised-cards"></div></section>
<section class="section"><div class="section-head"><div><p class="eyebrow">Featured destinations</p><h2>Places worth the journey.</h2></div><a href="/explore">View all ↗</a></div><div class="cards featured-mosaic">{''.join(server_place_card(item) for item in featured)}</div></section>
<section class="section recent-section" id="recent-places-section" hidden><div class="section-head"><div><p class="eyebrow">Pick up where you left off</p><h2>Recently viewed destinations</h2></div></div><div class="cards" id="recent-places-cards"></div></section>
<section class="section"><div class="section-head"><div><p class="eyebrow">Explore by experience</p><h2>Travel your way.</h2></div><a href="/explore">Browse all interests ↗</a></div>{experience_grid}</section>
<section class="section"><div class="section-head"><div><p class="eyebrow">Festivals & culture</p><h2>Celebrations across India.</h2></div><a href="/festivals">Festival calendar ↗</a></div><div class="cards two">{''.join(server_festival_card(f) for f in featured_festivals)}</div></section>
<section class="section"><div class="section-head"><div><p class="eyebrow">Travel inspiration</p><h2>Curated journeys.</h2></div><a href="/circuits">All travel trails ↗</a></div><div class="cards two">{''.join(server_circuit_card(c) for c in featured_circuits)}</div></section>
<section class="section"><div class="section-head"><div><p class="eyebrow">The complete directory</p><h2>Explore every state & territory.</h2></div><a href="/area">View full directory ↗</a></div><div class="cards">{state_cards}</div></section>'''
        website_schema = {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "India Explorer",
            "url": SITE_URL,
            "description": "Discover states, cities, monuments, festivals and travel trails across India.",
            "potentialAction": {
                "@type": "SearchAction",
                "target": f"{SITE_URL}/explore?q={{search_term_string}}",
                "query-input": "required name=search_term_string",
            },
        }
        return page_document('India Explorer — Discover somewhere new', content, 'Discover states, districts, destinations, travel trails and festivals across India.', json_ld=website_schema, og_image='/assets/states/odisha.jpg')

    @app.get('/explore', response_class=HTMLResponse)
    def rendered_explore(q: str = '', state: str = '', month: int | None = Depends(_month_param), category: str = '', unesco: bool = False, view: str = ''):
        query = {'q': q, 'state': state, 'month': str(month) if month else '', 'category': category, 'unesco': 'true' if unesco else ''}
        result = query_places(q=q, state=state, month=month, category=category, unesco=unesco, canonical_only=True)
        places_json = json.dumps([{'slug': p['slug'], 'name': p['name'], 'category': p['category'], 'lat': p['latitude'], 'lon': p['longitude'], 'image_url': p.get('image_url') or fallback_image(p.get('state_slug')), 'district': p['district'], 'state': p['state']} for p in result])
        initial = result[:48]
        remaining = len(result) - len(initial)
        map_first = view == 'map'
        load_more = ''
        if remaining > 0:
            qs = urllib.parse.urlencode({k: v for k, v in query.items() if v})
            load_more = f'''<div class="explore-load-more" id="explore-load-more"><p class="muted">Showing <span id="explore-shown-count">{len(initial)}</span> of {len(result)} places.</p><button type="button" class="button secondary" id="explore-load-more-btn" data-offset="{len(initial)}" data-total="{len(result)}" data-query="{escape(qs, quote=True)}">Show more places</button></div>'''
        chips = redesign_filter_chips(query)
        content = f'''<section class="explore-header">
  <p class="eyebrow">Explore India</p>
  <h1>Find your next destination.</h1>
  <div class="explore-tabs" aria-label="Browse by record type">
    <a class="explore-tab {"active" if not q else ""}" href="/explore">All places</a>
    <a class="explore-tab" href="/search?kind=state">States & UTs</a>
    <a class="explore-tab" href="/search?kind=district">Districts</a>
    <a class="explore-tab" href="/explore">Places</a>
  </div>
</section>
<div class="explore-layout">
  <aside class="filters-sidebar" id="explore-filters" aria-label="Destination filters"><div class="filter-drawer-head"><h2>Refine your search</h2><button type="button" class="filter-drawer-close" id="filter-drawer-close" aria-label="Close filters">×</button></div>{server_filters(query)}</aside>
  <div class="explore-results">
    {chips}
    <div class="explore-toolbar"><button type="button" class="filter-drawer-toggle" id="filter-drawer-toggle" aria-expanded="false" aria-controls="explore-filters">⌕ Filters</button><p role="status" aria-live="polite"><strong>{len(result)}</strong> detailed places found <span class="muted" id="explore-map-count" style="font-weight:400;"></span></p><div class="explore-controls"><label class="visually-hidden" for="explore-sort">Sort results</label><select id="explore-sort" class="sort-select"><option value="default">Sort: Directory order</option><option value="name-asc">Name: A to Z</option><option value="name-desc">Name: Z to A</option></select><div class="view-toggles" role="group" aria-label="Explore view"><button type="button" class="view-toggle" id="explore-near-me" aria-pressed="false" title="Use your location to show nearby places on the map (stored coordinates only)">Near me</button><button type="button" class="view-toggle {"active" if not map_first else ""}" id="view-grid-btn" aria-pressed="{"false" if map_first else "true"}">Grid view</button><button type="button" class="view-toggle" id="view-list-btn" aria-pressed="false">List view</button><button type="button" class="view-toggle {"active" if map_first else ""}" id="view-map-btn" aria-pressed="{"true" if map_first else "false"}">Map view</button></div></div></div>
    <div id="explore-map-container" class="explore-map-wrap" style="display:{"block" if map_first else "none"};" data-map-first="{"true" if map_first else "false"}"><p class="muted" id="explore-map-note" style="margin:0 0 .75rem;">Map shows places matching the current filters using stored coordinates. Select a marker to open the destination.</p><div id="explore-leaflet-map" class="explore-leaflet-map" data-places="{escape(places_json, quote=True)}"></div></div>
    <h2 class="visually-hidden">Matching destinations</h2>
    <div id="explore-grid-container" class="cards" style="display:{"none" if map_first else "block"};">{''.join(server_place_card(item) for item in initial)}</div>{load_more}
  </div>
</div>
<div class="filter-backdrop" id="filter-backdrop" hidden></div>'''
        return page_document('Explore destinations', content, 'Search Indian destinations by state, season, category and UNESCO designation.', canonical_path='/explore', needs_map=True, active_nav='map' if map_first else 'explore')

    def breadcrumb_html(label, parent_label=None, parent_url=None):
        if parent_label and parent_url:
            return f'<div class="breadcrumb"><a href="/">Home</a> / <a href="{escape(parent_url)}">{escape(parent_label)}</a> / {escape(label)}</div>'
        return f'<div class="breadcrumb"><a href="/">Home</a> / {escape(label)}</div>'

    def state_marquee_html(places, state_name, fallback_cover):
        with_img = [p for p in places if p.get('image_url')]
        if not with_img:
            return f'''<div class="region-visual"><a href="{escape(fallback_cover, quote=True)}" target="_blank" rel="noopener noreferrer">{responsive_img(fallback_cover, f'{state_name} scenic landmark', sizes=GALLERY_SIZES, eager=True, fetchpriority='high')}<span class="region-visual-caption">📍 {escape(state_name)} · View Photo ↗</span></a></div>'''
        sample = with_img[:24]
        items = list(sample)
        while len(items) < 10:
            items.extend(sample)
        def marquee_card(p, hidden=False):
            extra = ' aria-hidden="true" tabindex="-1" inert' if hidden else ''
            return (
                f'''<a href="/place/{escape(p['slug'])}" class="state-marquee-item"{extra} title="{escape(p['name'])}">'''
                + responsive_img(p['image_url'], p['name'], sizes=MARQUEE_SIZES)
                + f'''<div class="state-marquee-meta"><span class="state-marquee-title">{escape(p['name'])}</span>'''
                f'''<span class="state-marquee-sub">{escape(p.get('district', ''))} · {escape(CATEGORY_BADGE_LABELS.get(p.get('category', ''), p.get('category', '').title()))}</span></div></a>'''
            )
        # The track repeats the card set once so the CSS marquee can loop seamlessly;
        # the duplicate copy is hidden from assistive tech and removed from tab order.
        cards = ''.join(marquee_card(p) for p in items)
        cards_duplicate = ''.join(marquee_card(p, hidden=True) for p in items)
        return f'''<div class="state-marquee-wrap" aria-label="Attractions across {escape(state_name)}"><div class="state-marquee-track">{cards}{cards_duplicate}</div></div>'''

    @app.get('/state/{slug}', response_class=HTMLResponse)
    def rendered_state(slug: str):
        result = one('SELECT * FROM regions WHERE slug=?', (slug,))
        repair_display_text([result], ('name', 'description'))
        result['districts'] = repair_display_text(
            rows('SELECT * FROM districts WHERE region_id=? ORDER BY name', (result['id'],)),
            ('name', 'description', 'food_notes'),
        )
        result['places'] = enrich_places(rows(place_select + ' WHERE r.id=? AND COALESCE(p.is_canonical,1)=1 GROUP BY p.id ORDER BY p.name', (result['id'],)))
        # Deduplicate by id as safety net
        seen = set()
        result['places'] = [p for p in result['places'] if p['id'] not in seen and not seen.add(p['id'])]
        cover = escape(result.get('cover_image_url') or fallback_image(result['slug']), quote=True)
        districts_html = ''.join(f'<a href="/district/{escape(d["slug"])}">{escape(d["name"])} <span>↗</span></a>' for d in result['districts'])
        kind_label = 'Union Territory' if result['kind'] == 'union_territory' else 'State'
        source_link = f'<a href="{escape(result["source_url"], quote=True)}" target="_blank" rel="noopener noreferrer" class="region-source-link">Official Tourism Portal ↗</a>' if result.get('source_url') else ''

        header_html = f'''<header class="region-header"><div class="region-header-top"><span class="region-badge-pill">🏛 {escape(kind_label)} Guide</span></div><h1 class="region-title">{escape(result['name'])}</h1><p class="region-lead">{escape(result['description'])}</p><div class="region-meta-bar"><span class="region-meta-item">🏛 <strong>{len(result['districts'])}</strong> administrative districts</span><span class="region-meta-item">📍 <strong>{len(result['places'])}</strong> curated attractions</span>{source_link}<a href="#destinations" class="region-jump-link">Explore Attractions ↓</a></div></header>'''

        visual_html = state_marquee_html(result['places'], result['name'], cover)

        content = f'''{breadcrumb_html(result['name'], 'States', '/area')}<div class="region-hero"><div class="region-hero-media">{visual_html}</div><div class="region-hero-content">{header_html}</div></div><div class="section-head"><div><p class="eyebrow">Administrative directory</p><h2>All districts in {escape(result['name'])}</h2></div><span class="meta">{len(result['districts'])} district entries</span></div><div class="districts">{districts_html}</div><section class="section" id="destinations"><div class="section-head"><div><p class="eyebrow">Curated field guide</p><h2>Places with a story</h2></div><span class="meta">{len(result['places'])} attractions</span></div>{category_filter_strip(result['places'])}{server_cards(result['places'])}</section>'''
        state_schema = {
            "@context": "https://schema.org",
            "@type": "AdministrativeArea",
            "name": result['name'],
            "description": result['description'],
            "url": f"{SITE_URL}/state/{slug}",
            "image": f"{SITE_URL}{result['cover_image_url']}" if result.get('cover_image_url') else None,
        }
        breadcrumb_schema = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL},
                {"@type": "ListItem", "position": 2, "name": "States", "item": f"{SITE_URL}/area"},
                {"@type": "ListItem", "position": 3, "name": result['name'], "item": f"{SITE_URL}/state/{slug}"},
            ],
        }
        return page_document(result['name'], content, result['description'], canonical_path=f'/state/{slug}', json_ld=[state_schema, breadcrumb_schema], og_image=result.get('cover_image_url') or fallback_image(result['slug']))

    @app.get('/district/{slug}', response_class=HTMLResponse)
    def rendered_district(slug: str):
        # Legacy district slugs carried a redundant "-district" suffix. Redirect
        # them permanently so old links land on the canonical directory entry.
        canonical_slug = DISTRICT_SLUG_ALIASES.get(slug)
        if canonical_slug:
            return RedirectResponse(f'/district/{canonical_slug}', status_code=301)
        result = one('''SELECT d.*, r.name AS state, r.slug AS state_slug FROM districts d JOIN regions r ON r.id=d.region_id WHERE d.slug=?''', (slug,))
        repair_display_text([result], ('name', 'description', 'food_notes', 'state'))
        result['places'] = enrich_places(rows(place_select + ' WHERE d.id=? AND COALESCE(p.is_canonical,1)=1 GROUP BY p.id ORDER BY p.name', (result['id'],)))
        seen = set()
        result['places'] = [p for p in result['places'] if p['id'] not in seen and not seen.add(p['id'])]
        result['festivals'] = festivals(month=None, district=slug)
        cover = escape(fallback_image(result['state_slug']), quote=True)
        festival_html = ''.join(server_festival_card(item) for item in result['festivals']) or '<p class="empty">No festivals recorded for this district yet.</p>'
        source_link = f'<a href="{escape(result["source_url"], quote=True)}" target="_blank" rel="noopener noreferrer" class="region-source-link">Official information ↗</a>' if result.get('source_url') else ''

        header_html = f'''<header class="region-header"><div class="region-header-top"><span class="region-badge-pill">District Field Guide</span><span class="place-region-text"><a href="/state/{escape(result['state_slug'])}">{escape(result['state'])}</a></span></div><h1 class="region-title">{escape(result['name'])}</h1><p class="region-lead">{escape(result['description'])}</p><div class="region-meta-bar"><span class="region-meta-item">📍 <strong>{len(result['places'])}</strong> detailed attractions</span><span class="region-meta-item">🎉 <strong>{len(result['festivals'])}</strong> festivals</span>{source_link}<a href="#destinations" class="region-jump-link">Explore Attractions ↓</a></div></header>'''

        visual_html = state_marquee_html(result['places'], result['name'], cover)

        content = f'''{breadcrumb_html(result['name'], result['state'], f'/state/{result["state_slug"]}')}<div class="region-hero"><div class="region-hero-media">{visual_html}</div><div class="region-hero-content">{header_html}</div></div><div class="band"><div><h3>A taste of the district</h3><p>{escape(result['food_notes'])}</p></div><a class="source" href="{escape(result['source_url'], quote=True)}" target="_blank" rel="noopener noreferrer">Official information ↗</a></div><section class="section" id="destinations"><div class="section-head"><div><p class="eyebrow">Curated attractions</p><h2>Make a day of it</h2></div><span class="meta">{len(result['places'])} attractions in {escape(result['name'])}</span></div>{category_filter_strip(result['places'])}{server_cards(result['places'])}</section><section class="section"><h2>Local celebrations</h2><div class="cards two">{festival_html}</div></section>'''
        return page_document(result['name'], content, result['description'], canonical_path=f'/district/{slug}', og_image=cover)

    @app.get('/place/{slug}', response_class=HTMLResponse)
    def rendered_place(slug: str):
        result = place(slug)
        raw_image_url = result.get('image_url') or fallback_image(result.get('state_slug'))
        image_url = escape(raw_image_url, quote=True)
        months_text = ', '.join(MONTH_NAMES[item - 1] for item in result['best_months'])
        month_pills = []
        if result['best_months']:
            for m in range(1, 13):
                is_best = m in result['best_months']
                label = MONTH_NAMES[m - 1][:3]
                cls = 'pill-best' if is_best else 'pill-off'
                month_pills.append(f'<span class="season-pill {cls}" title="{MONTH_NAMES[m-1]}: {"Curated peak window" if is_best else "Outside curated window"}">{label}</span>')
        season_bar_html = f'<div class="season-pill-strip">{"".join(month_pills)}</div>' if month_pills else ''

        cat = result.get('category')
        cat_tips = {
            'heritage': 'Wear comfortable walking shoes with grip. A licensed monument guide helps unearth historical details.',
            'beach': 'Swim only in designated lifeguard-patrolled zones. High-SPF sunscreen and light cottons recommended.',
            'spiritual': 'Modest attire covering shoulders and knees is strictly required. Remove footwear and deposit electronics outside.',
            'nature': 'Eco-sensitive sanctuary. Carry reusable water bottles, insect repellent, and avoid plastic litter.',
            'culture': 'Support local artisan cooperatives and ask for permission before photographing people or private residences.'
        }
        tip = cat_tips.get(cat, 'Check weather updates and confirm entry schedules with official tourism authorities.')

        unesco_badge = ''
        desig = result.get('heritage_designation')
        if desig == 'world_heritage_site':
            unesco_badge = f'''<div class="unesco-detail-box"><span class="badge">UNESCO World Heritage Site</span><p>Officially inscribed World Heritage property: <a class="source" href="{escape(result['unesco_url'], quote=True)}" target="_blank" rel="noopener noreferrer">{escape(result['heritage_name'])} ↗</a></p></div>'''
        elif desig == 'component_site':
            unesco_badge = f'''<div class="unesco-detail-box"><span class="badge">UNESCO Component Site</span><p>Component of serial World Heritage property: <a class="source" href="{escape(result['unesco_url'], quote=True)}" target="_blank" rel="noopener noreferrer">{escape(result['heritage_name'])} ↗</a></p></div>'''
        elif desig == 'tentative_list':
            unesco_badge = f'''<div class="unesco-detail-box"><span class="badge">UNESCO Tentative List</span><p>Nominated on UNESCO’s Tentative List: <a class="source" href="{escape(result['unesco_url'], quote=True)}" target="_blank" rel="noopener noreferrer">{escape(result['heritage_name'])} ↗</a></p></div>'''

        fee_box = f'''<div class="aside-box"><h2>Official Entry Fee</h2><p class="entry-fee-highlight">🎟 <strong>{escape(result['entry_fee'])}</strong></p></div>''' if is_documented(result.get('entry_fee')) else ''
        location = display_location(result)
        addr_box = f'''<div class="aside-box"><h2>Location / Address</h2><p>📍 {escape(location)}</p></div>''' if location else ''
        fee_pill = f'''<span class="place-meta-item">🎟 <strong>{escape(result["entry_fee"])}</strong></span>''' if is_documented(result.get('entry_fee')) else ''
        addr_pill = f'''<span class="place-meta-item">📍 {escape(location)}</span>'''
        season_pill = (
            f'''<span class="place-meta-item">🗓 Best in <strong>{escape(months_text)}</strong></span>'''
            if months_text else '<span class="place-meta-item">🗓 Seasonal guidance: Not yet documented</span>'
        )
        if result.get('verification_status') == 'verified' and result.get('last_verified_at'):
            verification_note = f'Official-source verified · Last checked: {escape(result["last_verified_at"])}'
        else:
            verification_note = 'Source-linked editorial entry'

        accessibility_labels = {
            'accessible': 'Wheelchair accessible',
            'partial': 'Partial / assisted access',
            'not_accessible': 'Not wheelchair accessible',
            'unknown': 'Not yet documented',
        }
        accessibility_status = result.get('accessibility_status') or 'unknown'
        accessibility_label = accessibility_labels.get(accessibility_status, 'Not yet documented')
        accessibility_note = escape(result.get('accessibility_notes') or '')
        accessibility_box = f'''<div class="aside-box"><h2>Accessibility</h2><p><strong>{accessibility_label}</strong></p><p>{accessibility_note or 'Confirm step-free access, ramps and facilities with the official source before travelling.'}</p></div>'''

        accommodation_notes = escape(result.get('accommodation_notes') or '')
        accommodation_box = ''
        if accommodation_notes:
            stay_source = result.get('accommodation_source_url') or ''
            source_link = (
                f'<a class="source" href="{escape(stay_source, quote=True)}" target="_blank" rel="noopener noreferrer">Stay details on the official page ↗</a>'
                if stay_source.startswith('https://') else ''
            )
            checked = (
                f' Source checked: {escape(result["accommodation_verified_at"])}.'
                if result.get('accommodation_verified_at') else ''
            )
            accommodation_box = f'''<div class="aside-box accommodation-box"><h2>Stay information</h2><p>{accommodation_notes}</p><p class="meta">Only details confirmed on the official destination page.{checked}</p>{source_link}</div>'''

        if months_text:
            season_box = f'''<div class="aside-box"><h2>Best time to visit</h2><p>Curated peak window: <strong>{escape(months_text)}</strong></p>{season_bar_html}<div class="season-legend"><span class="legend-dot best"></span> Curated peak window <span class="legend-dot off"></span> Outside that window</div></div>'''
        else:
            season_box = '<div class="aside-box"><h2>Best time to visit</h2><p>Not yet documented. Check current official or local guidance before travelling.</p></div>'
        weather_box = f'''<div class="aside-box weather-box" id="weather-box" data-lat="{escape(str(result['latitude']), quote=True)}" data-lon="{escape(str(result['longitude']), quote=True)}"><h2>Live weather</h2><p class="weather-loading">Checking current conditions…</p><p class="meta">Current conditions and a short forecast only; seasonal guidance is listed separately.</p></div>'''

        header_html = f'''<header class="place-header"><div class="place-header-top"><span class="place-badge-pill">{escape(result['category'].title())}</span><span class="place-region-text"><a href="/state/{escape(result['state_slug'])}">{escape(result['state'])}</a> · <a href="/district/{escape(result['district_slug'])}">{escape(result['district'])}</a></span></div><h1 class="place-page-title">{escape(result['name'])}</h1><div class="place-meta-bar">{addr_pill}{fee_pill}{season_pill}<button class="save" data-save="{escape(result['slug'])}" data-name="{escape(result['name'], quote=True)}" aria-pressed="false" aria-label="Save {escape(result['name'])}">♡ Save</button></div></header>'''

        gallery_images = result.get('images', [])
        if len(gallery_images) > 1:
            main_image = gallery_images[0]
            side_images = gallery_images[1:3]
            side_html = ''.join(
                f'''<a href="{escape(image['image_url'], quote=True)}" target="_blank" rel="noopener noreferrer">{responsive_img(image['image_url'], image['alt_text'] or '', sizes=GALLERY_SIZES)}<span class="place-gallery-caption">Photo {index + 2} of {len(gallery_images)}</span></a>'''
                for index, image in enumerate(side_images)
            )
            gallery_html = f'''<section class="place-gallery" aria-label="Photo gallery for {escape(result['name'])}"><a class="place-gallery-main" href="{escape(main_image['image_url'], quote=True)}" target="_blank" rel="noopener noreferrer">{responsive_img(main_image['image_url'], main_image['alt_text'] or '', sizes=GALLERY_SIZES, eager=True, fetchpriority='high')}<span class="place-gallery-caption">Photo 1 of {len(gallery_images)}</span></a><div class="place-gallery-side">{side_html}</div></section>'''
        else:
            fallback_img = raw_image_url
            gallery_html = f'''<section class="place-gallery place-gallery-single" aria-label="Photo of {escape(result['name'])}"><a class="place-gallery-main" href="{image_url}" target="_blank" rel="noopener noreferrer">{responsive_img(fallback_img, f"{result['name']} destination photo", sizes=GALLERY_SIZES, eager=True, fetchpriority='high')}</a></section>'''

        duplicate_notice = ''
        canonical_slug = result.get('canonical_slug') or result.get('slug')
        is_canonical = bool(result.get('is_canonical', 1))
        canonical_path = f'/place/{canonical_slug}'
        if not is_canonical and result.get('canonical'):
            canon = result['canonical']
            duplicate_notice = f'''<div class="notice"><strong>Legacy duplicate listing.</strong> This URL is kept for backward compatibility. Use the canonical destination page: <a href="/place/{escape(canon['slug'])}">{escape(canon['name'])}</a>. {escape(result.get('duplicate_note') or '')}</div>'''
        elif result.get('duplicate_group') and is_canonical:
            alt = rows(place_select + ' WHERE p.duplicate_group=? AND p.slug!=? ORDER BY p.name LIMIT 1', (result['duplicate_group'], result['slug']))
            if alt:
                alt = enrich_places(alt)[0]
                duplicate_notice = f'''<div class="notice"><strong>Canonical destination record.</strong> A legacy duplicate URL is retained for link stability: <a href="/place/{escape(alt['slug'])}">{escape(alt['name'])}</a>.</div>'''
        content = f'''{breadcrumb_html(result['name'], 'Destinations', '/explore')}<div class="place-editorial">{header_html}{gallery_html}</div><div class="detail"><div><p class="lead">{escape(result['description'])}</p>{unesco_badge}<h2>How to reach</h2><p>{escape(result['how_to_reach'])}</p><h2>Before you go &amp; practical notes</h2><p>{escape(result['practical_notes'])}</p><div class="travel-tip-card"><strong>💡 Traveler’s Protocol:</strong> {escape(tip)}</div><p class="notice">{verification_note}. Confirm access, fees and opening hours with the linked source before you travel.</p><a class="source" href="{escape(result['source_url'], quote=True)}" target="_blank" rel="noopener noreferrer">Source reference ↗</a>{correction_form_html(slug)}</div><aside>{fee_box}{addr_box}{season_box}{accessibility_box}{accommodation_box}{weather_box}<div class="aside-box"><h2>Coordinates</h2><p><a class="source" href="https://www.openstreetmap.org/?mlat={result['latitude']}&mlon={result['longitude']}" target="_blank" rel="noopener noreferrer">Open on OpenStreetMap ↗</a></p><button class="save" data-save="{escape(result['slug'])}" data-name="{escape(result['name'], quote=True)}" aria-pressed="false" aria-label="Save {escape(result['name'])}">♡ Save</button></div></aside></div><section class="section"><h2>A little further along</h2><p class="muted">Nearby places are sorted by straight-line distance, not road travel time.</p>{server_cards(result['nearby'])}</section><section class="section"><h2>Similar places</h2><p class="muted">Ranked by stored description, category, tags and location fields — never paid placement.</p>{server_cards(result.get('similar') or [])}</section>'''
        place_schema = {
            "@context": "https://schema.org",
            "@type": "TouristAttraction",
            "name": result['name'],
            "description": result['description'],
            "url": f"{SITE_URL}/place/{slug}",
            "image": f"{SITE_URL}{image_url}" if image_url else None,
            "geo": {
                "@type": "GeoCoordinates",
                "latitude": result['latitude'],
                "longitude": result['longitude'],
            },
            "address": {
                "@type": "PostalAddress",
                "addressLocality": result['district'],
                "addressRegion": result['state'],
                "addressCountry": "IN",
            },
        }
        if is_documented(result.get('entry_fee')):
            place_schema['isAccessibleForFree'] = any(
                term in result['entry_fee'].lower()
                for term in ('free', 'no entry fee', 'nil')
            )
        if accessibility_status in ('accessible', 'partial', 'not_accessible'):
            place_schema['accessibilityFeature'] = accessibility_label
        breadcrumb_schema = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL},
                {"@type": "ListItem", "position": 2, "name": result['state'], "item": f"{SITE_URL}/state/{result['state_slug']}"},
                {"@type": "ListItem", "position": 3, "name": result['district'], "item": f"{SITE_URL}/district/{result['district_slug']}"},
                {"@type": "ListItem", "position": 4, "name": result['name'], "item": f"{SITE_URL}/place/{slug}"},
            ],
        }
        og_image = result.get('image_url') or fallback_image(result.get('state_slug'))
        # Social scrapers do not render SVG, so a place that only has vector
        # artwork should share the raster state cover instead of the illustration.
        if og_image.endswith('.svg'):
            og_image = fallback_image(result.get('state_slug'))
            if og_image.endswith('.svg'):
                og_image = '/assets/states/odisha.jpg'
        page_canonical = f'/place/{canonical_slug}' if canonical_slug else f'/place/{slug}'
        return page_document(result['name'], content, result['description'], canonical_path=page_canonical, json_ld=[place_schema, breadcrumb_schema], og_image=og_image)

    @app.get('/circuits', response_class=HTMLResponse)
    def rendered_circuits():
        circuits_list = api_circuits()
        cards_html = f'<div class="cards two">{"".join(server_circuit_card(c) for c in circuits_list)}</div>'
        content = f'''{breadcrumb_html('Curated travel circuits')}<section class="page-hero" style="background-image:image-set(url('/assets/places/puri-jagannath-temple-960.webp') type('image/webp'), url('/assets/places/puri-jagannath-temple.jpg') type('image/jpeg'));"><div class="page-hero-inner"><p class="eyebrow">Themed journeys</p><h1>Curated travel trails.</h1><p class="lead">Follow hand-crafted routes connecting iconic landmarks, sacred heritage, clifftop sea bastions, and high Himalayan valleys across India.</p></div></section>{cards_html}'''
        return page_document('Curated travel trails', content, 'Plan themed journeys across India with route maps, transport guidance and destination stops.', canonical_path='/circuits', og_image='/assets/places/puri-jagannath-temple.jpg')

    @app.get('/circuit/{slug}', response_class=HTMLResponse)
    def rendered_circuit(slug: str):
        if slug == 'sacred-char-dham-shakti-peethas':
            return RedirectResponse('/circuit/char-dham', status_code=308)
        c = api_circuit(slug)
        stops_html = []
        for s in c['stops']:
            stops_html.append(f'''<div class="timeline-stop"><div class="stop-badge">Stop {s['stop_order']}</div><div class="stop-content"><h3><a href="/place/{escape(s['slug'])}">{escape(s['name'])} ↗</a></h3><div class="meta">{escape(s['district'])} · {escape(s['state'])} · {escape(s['category'].title())}</div><p>{escape(s['description'])}</p><div class="stop-note">💡 <strong>Trail note:</strong> {escape(s['notes'])}</div><div class="stop-note">🚆 <strong>Getting there:</strong> Check locally for current transport guidance.</div></div></div>''')
        header_html = f'''<header class="region-header"><div class="region-header-top"><span class="region-badge-pill">Curated Trail</span></div><h1 class="region-title">{escape(c['name'])}</h1><p class="region-lead">{escape(c['tagline'])}</p><div class="region-meta-bar"><span class="region-meta-item">🧭 <strong>{len(c['stops'])}</strong> curated stops</span><span class="region-meta-item">Confirm route details locally</span></div></header>'''
        visual_badge = f'<span class="region-visual-caption">📍 {escape(c["name"])} · {len(c["stops"])} stops</span>'
        visual_html = picture_slideshow_html(server_circuit_slides(c), 'region-visual circuit-visual', f'{c["name"]} trail photo slideshow', badge=visual_badge)

        route_notes = {
            'char-dham': 'Plan four separate legs: Badrinath via Jolly Grant Airport or Rishikesh rail, Dwarka via rail or Porbandar/Jamnagar airports, Puri via Odisha road and rail, and Rameswaram via buses from major Tamil Nadu cities. No shrine-to-shrine through route is asserted.',
            'chota-char-dham-uttarakhand': 'Check locally for the current Himalayan road route, seasonal opening and any registration requirements.',
            'tropical-island-corals': 'Check locally for current ferry and island road arrangements; there is no rail link to the Andamans.',
            'lakshadweep-atolls': 'Fly from Kochi to Agatti, then continue by helicopter or vessel; there is no rail or road link to Lakshadweep.',
        }
        transport_note = route_notes.get(
            slug,
            'Confirm current transport options with the linked official sources before travel.',
        )
        validation_note = '<p class="notice">Route distances, road conditions, travel times, seasonal closures and transport options have not been validated; confirm them with official sources before travel.</p>'
        logistics_html = f'''<div class="trail-logistics-bar"><div class="trail-logistics-card"><span class="logistics-icon">🚆</span><div><strong>Transport</strong><p>{escape(transport_note)}</p></div></div><div class="trail-logistics-card"><span class="logistics-icon">💳</span><div><strong>Trip costs</strong><p>Not estimated — confirm current costs with local operators.</p></div></div><div class="trail-logistics-card"><span class="logistics-icon">⏱</span><div><strong>Pace</strong><p>Not estimated — plan the pace of this trail locally.</p></div></div></div><p class="muted">Confirm current routes, costs, schedules and access with the linked official sources before travel.</p>'''

        char_dham_html = ''
        if slug == 'char-dham':
            shrine_details = {
                'badrinath-temple': ('Badrinath', 'North', 'Uttarakhand', 'Lord Vishnu'),
                'dwarkadhish-temple': ('Dwarka', 'West', 'Gujarat', 'Lord Krishna'),
                'puri-jagannath-temple': ('Puri', 'East', 'Odisha', 'Lord Jagannath (Krishna)'),
                'rameswaram': ('Rameswaram', 'South', 'Tamil Nadu', 'Lord Shiva'),
            }
            shrine_items = ''.join(
                f'<li><strong>{escape(label)}</strong> ({escape(direction)}, {escape(state)}) – Dedicated to {escape(deity)}.</li>'
                for s in c['stops'] if s['slug'] in shrine_details
                for label, direction, state, deity in [shrine_details[s['slug']]]
            )
            char_dham_html = f'''<section class="section char-dham-shrines"><h2>Four cardinal-direction shrines</h2><p class="lead">Established across India’s four cardinal directions and associated with Adi Shankaracharya, these four shrines are:</p><ul class="char-dham-list">{shrine_items}</ul><p class="muted">This is not the Chota Char Dham yatra in Uttarakhand (Yamunotri → Gangotri → Kedarnath → Badrinath). For the compact Himalayan route, see <a href="/circuit/chota-char-dham-uttarakhand">Chota Char Dham, Uttarakhand</a>.</p></section>'''

        stops_json = json.dumps([
            {
                'order': s['stop_order'],
                'name': s['name'],
                'slug': s['slug'],
                'lat': s['latitude'],
                'lon': s['longitude'],
                'district': s['district'],
                'state': s['state'],
                'image_url': s.get('image_url') or fallback_image(s.get('state_slug')),
                'category': CATEGORY_BADGE_LABELS.get(s.get('category', ''), s.get('category', '').title()),
            }
            for s in c['stops'] if s.get('latitude') and s.get('longitude')
        ])
        map_html = f'''<section class="section"><h2>Stop locations</h2><p class="muted">Dashed lines connect stop coordinates in straight lines; they are not road, rail, ferry or flight routes.</p><div class="circuit-map-wrap"><div id="circuit-leaflet-map" class="circuit-leaflet-map" data-stops="{escape(stops_json, quote=True)}" style="height:380px;border-radius:12px;overflow:hidden;border:1px solid var(--line);box-shadow:0 4px 16px rgba(0,0,0,0.06);"></div></div></section>'''

        content = f'''{breadcrumb_html(c['name'], 'Travel trails', '/circuits')}<div class="region-hero"><div class="region-hero-media">{visual_html}</div><div class="region-hero-content">{header_html}</div></div>{logistics_html}{validation_note}<p class="lead">{escape(c['description'])}</p>{char_dham_html}{map_html}<section class="section"><h2>Itinerary & stops</h2><div class="circuit-timeline">{''.join(stops_html)}</div></section><section class="section"><h2>Destinations on this trail</h2>{server_cards([dict(s, district_slug='', state_slug=s.get('state_slug','')) for s in c['stops']])}</section>'''
        trip_schema = {
            "@context": "https://schema.org",
            "@type": "TouristTrip",
            "name": c['name'],
            "description": c['description'],
            "touristType": "Cultural Tourism",
            "itinerary": {
                "@type": "ItemList",
                "numberOfItems": len(c['stops']),
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": s['stop_order'],
                        "name": s['name'],
                        "url": f"{SITE_URL}/place/{s['slug']}",
                    }
                    for s in c['stops']
                ],
            },
        }
        breadcrumb_schema = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL},
                {"@type": "ListItem", "position": 2, "name": "Travel trails", "item": f"{SITE_URL}/circuits"},
                {"@type": "ListItem", "position": 3, "name": c['name'], "item": f"{SITE_URL}/circuit/{slug}"},
            ],
        }
        return page_document(c['name'], content, c['description'], canonical_path=f'/circuit/{slug}', json_ld=[trip_schema, breadcrumb_schema], og_image=c.get('cover_image_url') or '/assets/state-cover.svg', needs_map=True)

    def festival_schema(festival_items, month):
        """Event markup only for dated, source-backed festival occurrences."""
        repair_display_text(festival_items, ('name', 'description'))
        graph = []
        for festival in festival_items:
            seen_events = set()
            for occurrence in (festival.get('occurrences') or []):
                starts_on = occurrence.get('starts_on') or ''
                ends_on = occurrence.get('ends_on') or ''
                source_url = occurrence.get('source_url') or ''
                if not source_url:
                    continue
                if festival_date_status(
                    {**festival, 'occurrences': [occurrence]}
                )['status'] not in ('ongoing', 'upcoming'):
                    continue
                event_key = (starts_on, ends_on, source_url)
                if event_key in seen_events:
                    continue
                seen_events.add(event_key)
                if month:
                    occurrence_months = set(festival.get('months') or [])
                    for value in (starts_on, ends_on):
                        if re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
                            occurrence_months.add(int(value[5:7]))
                    if month not in occurrence_months:
                        continue
                if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', starts_on):
                    continue
                event = {
                    '@type': 'Event',
                    'name': festival['name'],
                    'description': festival.get('description') or '',
                    'startDate': starts_on,
                    'eventAttendanceMode': 'https://schema.org/OfflineEventAttendanceMode',
                    'eventStatus': 'https://schema.org/EventScheduled',
                }
                if re.fullmatch(r'\d{4}-\d{2}-\d{2}', ends_on) and ends_on >= starts_on:
                    event['endDate'] = ends_on
                if occurrence.get('source_url'):
                    event['sameAs'] = occurrence['source_url']
                districts = festival.get('districts') or []
                if districts:
                    place = districts[0]
                    event['location'] = {
                        '@type': 'Place',
                        'name': place.get('name') or '',
                        'address': {
                            '@type': 'PostalAddress',
                            'addressLocality': place.get('name') or '',
                            'addressRegion': place.get('state') or '',
                            'addressCountry': 'IN',
                        },
                    }
                event['url'] = f"{SITE_URL}/festivals?month={int(starts_on[5:7])}"
                graph.append(event)
                if len(graph) >= 12:
                    break
            if len(graph) >= 12:
                break
        graph.append({
            '@type': 'FAQPage',
            'mainEntity': [
                {
                    '@type': 'Question',
                    'name': 'Are festival dates exact?',
                    'acceptedAnswer': {
                        '@type': 'Answer',
                        'text': 'Festival months show recurring seasonal windows. Only ongoing or upcoming dated entries are published as events; confirm exact dates, venues and schedules with the linked source before travelling.',
                    },
                },
                {
                    '@type': 'Question',
                    'name': 'How can I plan a trip around a festival?',
                    'acceptedAnswer': {
                        '@type': 'Answer',
                        'text': 'Choose a month, open a district from a festival card, then save places to build a day-by-day route. The planner shows straight-line distance estimates and editable start times; check official transport and entry rules separately.',
                    },
                },
            ],
        })
        return {'@context': 'https://schema.org', '@graph': graph}

    @app.get('/festivals', response_class=HTMLResponse)
    def rendered_festivals(month: int | None = Query(None, ge=1, le=12)):
        result = festivals(month=month)
        month_name = MONTH_NAMES[month - 1] if month else ''
        title = f'Festivals in {month_name}' if month else 'Festivals Across India'
        eyebrow = f'India in {month_name}' if month else 'Cultural calendar'
        heading = f'Festivals in {month_name}.' if month else 'Celebrations across India.'
        lead = f'Explore traditional festivals, fairs and celebrations observed in {month_name} across Indian states and districts.' if month else 'Select a month to explore vibrant traditional festivals, fairs and celebrations across Indian states and districts.'
        tabs = month_tabs_html(month)
        if month is None:
            by_month = {value: [] for value in range(1, 13)}
            for item in result:
                for value in item['months']:
                    by_month[value].append(item)
            sections = []
            for value, name in enumerate(MONTH_NAMES, 1):
                entries = by_month[value]
                if entries:
                    sections.append(f'''<section class="festival-month-group"><div class="section-head"><h2>{name}</h2><span class="meta">{len(entries)} celebrations</span></div><div class="cards two">{"".join(server_festival_card(item) for item in entries)}</div></section>''')
            unscheduled = [item for item in result if not item.get('months')]
            if unscheduled:
                sections.append(f'''<section class="festival-month-group"><div class="section-head"><h2>Date not yet recorded</h2><span class="meta">{len(unscheduled)} celebrations</span></div><div class="cards two">{"".join(server_festival_card(item) for item in unscheduled)}</div></section>''')
            cards_html = ''.join(sections)
        else:
            cards_html = f'<div class="cards two">{"".join(server_festival_card(item) for item in result)}</div>' if result else '<p class="empty">No festivals recorded for this selection yet.</p>'
        notice = '<p class="notice">Festival months represent recurring seasonal windows. Dated entries are labelled past, ongoing or upcoming from their recorded dates; always verify exact dates, venues and schedules with the linked source. Links labelled “State tourism site” lead to a general portal, not a festival-specific announcement.</p>'
        content = f'''{breadcrumb_html('Festival calendar')}<section class="page-hero" style="background-image:image-set(url('/assets/states/odisha-960.webp') type('image/webp'), url('/assets/states/odisha.jpg') type('image/jpeg'));"><div class="page-hero-inner"><p class="eyebrow">{eyebrow}</p><h1>{heading}</h1><p class="lead">{lead}</p></div></section>{tabs}{notice}<p><strong>{len(result)}</strong> celebrations found across India</p>{cards_html}'''
        festival_description = f'Festivals and celebrations typically observed in {month_name} across India.' if month else 'Browse Indian festivals month by month, with district context and linked source references.'
        return page_document(title, content, festival_description, canonical_path=f'/festivals{f"?month={month}" if month else ""}', json_ld=festival_schema(result, month), og_image='/assets/states/odisha.jpg')

    @app.get('/month/{value}')
    def rendered_month(value: int):
        if value < 1 or value > 12:
            raise HTTPException(422, 'Choose a month from January to December.')
        # /festivals?month=N is the canonical page; /month/N is a legacy alias.
        return RedirectResponse(url=f'/festivals?month={value}', status_code=301)

    @app.get('/saved', response_class=HTMLResponse)
    def rendered_saved():
        skeleton = '<div class="cards skeleton-cards" aria-hidden="true">' + ''.join('<div class="skeleton-card"><div class="skeleton skeleton-image"></div><div class="skeleton skeleton-line"></div><div class="skeleton skeleton-line short"></div></div>' for _ in range(3)) + '</div>'
        content = f'''{breadcrumb_html('Saved places')}<section class="page-hero page-hero-solid"><div class="page-hero-inner"><p class="eyebrow">Trip planning &amp; favorites</p><h1>Your saved collection.</h1><p class="lead">Save destinations across India as you explore. Turn your collection into a day-by-day travel itinerary, see straight-line distance estimates, and share directly to WhatsApp.</p></div></section><div id="saved-itinerary-builder"><div class="skeleton skeleton-line" style="height:120px;margin:1rem 0"></div></div><div id="saved-cards-container" style="min-height:320px">{skeleton}</div>'''
        return page_document('Saved places', content, 'Save and revisit destinations while planning your trip across India.', canonical_path='/saved', noindex=True, needs_map=True)

    @app.get('/area', response_class=HTMLResponse)
    def rendered_area():
        regions = states()
        territories = union_territories()
        state_links = ''.join(server_region_link(region) for region in regions)
        territory_links = ''.join(server_region_link(region) for region in territories)
        sort_bar = '''<div class="area-filter-bar"><div class="state-search-box"><span>⌕</span><input type="text" id="state-filter-input" placeholder="Quick find a state, territory or keyword..." aria-label="Filter states"></div><div class="area-sort-wrap"><label for="state-sort-select">Sort by:</label><select id="state-sort-select" aria-label="Sort regions"><option value="name">Name (A–Z)</option><option value="places">Most Destinations</option><option value="districts">Most Districts</option></select></div></div>'''
        content = f'''{breadcrumb_html('Explore by region')}<section class="page-hero" style="background-image:image-set(url('/assets/states/karnataka-960.webp') type('image/webp'), url('/assets/states/karnataka.jpg') type('image/jpeg'));"><div class="page-hero-inner"><p class="eyebrow">Start close to home</p><h1>Every corner has a story.</h1><p class="lead">Choose a state or union territory, then select a district for places, local food and celebrations.</p></div></section>{sort_bar}<div id="states-group-wrap"><section class="section"><p class="eyebrow">States</p><h2>All 28 States</h2><div class="cards">{state_links}</div></section><section class="section"><p class="eyebrow">Union territories</p><h2>All 8 Union Territories</h2><div class="cards">{territory_links}</div></section></div>'''
        breadcrumb_schema = {
            "@context": "https://schema.org",
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL},
                {"@type": "ListItem", "position": 2, "name": "States & Union Territories", "item": f"{SITE_URL}/area"},
            ],
        }
        return page_document('Explore states and union territories', content, 'Browse all Indian states and union territories by administrative district and destination coverage.', canonical_path='/area', json_ld=breadcrumb_schema, og_image='/assets/states/odisha.jpg')

    @app.get('/about', response_class=HTMLResponse)
    def rendered_about():
        content = f'''{breadcrumb_html('About')}<p class="eyebrow">Built for curious travellers</p><h1>Travel deeper,<br>one district at a time.</h1><p class="lead">India Explorer helps you move beyond a checklist of famous landmarks. Find the local context, heritage, celebrations and practical starting points that make a destination memorable.</p><div class="about-grid"><div><h3>Explore with context</h3><p>Browse India’s states and union territories, then follow the directory into districts and detailed places.</p></div><div><h3>Save your ideas</h3><p>Favorites and recently viewed places stay on this device, so planning feels personal without an account.</p></div><div><h3>Travel responsibly</h3><p>Tourism details and festival dates can change. Use the linked official sources to confirm plans before you go.</p></div></div>'''
        about_schema = {
            '@context': 'https://schema.org',
            '@type': 'FAQPage',
            'mainEntity': [
                {
                    '@type': 'Question',
                    'name': 'Where does India Explorer get its information?',
                    'acceptedAnswer': {
                        '@type': 'Answer',
                        'text': 'Each place links to editorial or official source pages. Verified entries are checked against an exact source page and download URL; all other entries remain source-linked editorial records and should be confirmed before travel.',
                    },
                },
                {
                    '@type': 'Question',
                    'name': 'Are route distances road distances?',
                    'acceptedAnswer': {
                        '@type': 'Answer',
                        'text': 'No. The planner reports straight-line distance estimates between saved stops. Road distance and travel time vary with routes and conditions; confirm them with a routing service or local transport authority.',
                    },
                },
            ],
        }
        return page_document('About India Explorer', content, 'India Explorer is an editorial travel-discovery directory for India’s states, districts, festivals and landmarks.', canonical_path='/about', json_ld=about_schema, og_image='/assets/states/odisha.jpg')

    @app.get('/insights', response_class=HTMLResponse)
    def rendered_insights():
        data = insights_data()
        total = data['places'] or 1

        def percent(value, denominator=total):
            return round(value / denominator * 100, 1) if denominator else 0

        def bar_rows(items, value_key, label_key, href=None):
            max_value = max((item[value_key] for item in items), default=0) or 1
            rows = []
            for item in items:
                width = max(2, round(item[value_key] / max_value * 100))
                label = escape(str(item[label_key]))
                value = f'{item[value_key]:,}'
                fill = f'<span class="insight-bar-fill" style="width:{width}%"></span>'
                if href:
                    row_href = escape(href(item), quote=True)
                    rows.append(
                        f'<a class="insight-bar-row" href="{row_href}"><span class="insight-bar-label">{label}</span>'
                        f'<span class="insight-bar-track">{fill}</span><span class="insight-bar-value">{value}</span></a>'
                    )
                else:
                    rows.append(
                        f'<div class="insight-bar-row"><span class="insight-bar-label">{label}</span>'
                        f'<span class="insight-bar-track">{fill}</span><span class="insight-bar-value">{value}</span></div>'
                    )
            return ''.join(rows)

        def coverage_row(label, count, denominator, note=''):
            value = percent(count, denominator)
            return (
                f'<div class="coverage-row"><div class="coverage-row-head"><span>{escape(label)}</span>'
                f'<strong>{count:,} / {denominator:,} · {value:.1f}%</strong></div>'
                f'<div class="coverage-track"><span style="width:{max(1, value):.1f}%"></span></div>'
                f'{f"<p>{escape(note)}</p>" if note else ""}</div>'
            )

        metric_cards = [
            ('Detailed places', f'{data["places"]:,}', 'Across the live directory', '/explore'),
            ('Administrative districts', f'{data["districts"]:,}', f'{data["districts_with_places"]:,} have at least one place', None),
            ('Regions covered', f'{data["states"] + data["union_territories"]}', f'{data["states"]} states + {data["union_territories"]} UTs', '/area'),
            ('Festivals indexed', f'{data["festivals"]:,}', 'Classified by source type', '/festivals'),
            ('Curated trails', f'{data["circuits"]:,}', 'Route-validation caveats included', '/circuits'),
            ('UNESCO-linked places', f'{data["unesco_places"]:,}', f'{percent(data["unesco_places"]):.1f}% of places', None),
            ('Source-linked entries', f'{data["source_linked_places"]:,}', f'{percent(data["source_linked_places"]):.1f}% of places', None),
            ('Accessibility documented', f'{data["accessibility_documented"]:,}', f'{data["accessibility_documented_pct"]:.1f}% of places', None),
        ]
        def metric_card(label, value, note, href=None):
            inner = (
                f'<span class="insight-value">{value}</span>'
                f'<span class="insight-label">{escape(label)}</span>'
                f'<span class="insight-note">{escape(note)}</span>'
            )
            if href:
                return f'<a class="insight-card" href="{escape(href, quote=True)}">{inner}</a>'
            return f'<div class="insight-card">{inner}</div>'

        metric_html = ''.join(metric_card(*card) for card in metric_cards)

        region_bars = bar_rows(data['top_regions'], 'places', 'name', lambda item: f'/state/{item["slug"]}')
        category_items = [
            {'label': CATEGORY_BADGE_LABELS.get(item['category'], item['category'].replace('-', ' ').title()), 'places': item['places']}
            for item in data['category_mix']
        ]
        category_bars = bar_rows(category_items, 'places', 'label')
        source_items = [
            {'label': FESTIVAL_SOURCE_LABELS.get(item['source_kind'], item['source_kind'] or 'Unclassified').replace(' ↗', ''), 'festivals': item['festivals']}
            for item in data['festival_sources']
        ]
        source_bars = bar_rows(source_items, 'festivals', 'label')

        content = f'''{breadcrumb_html('Data insights')}<p class="eyebrow">Directory analytics</p><h1>The shape of the directory.</h1><p class="lead">A live, source-linked view of what is documented, where coverage is concentrated, and which data gaps remain.</p><div class="insights-grid">{metric_html}</div><div class="insights-split"><section class="insight-panel"><div class="section-head"><div><p class="eyebrow">Regional concentration</p><h2>Top states by place count</h2></div><span class="meta">Top 10</span></div>{region_bars}<p class="insight-footnote">The top five states account for <strong>{data["top_five_share_pct"]:.1f}%</strong> of all detailed places. This reflects editorial coverage, not destination quality.</p></section><section class="insight-panel"><div class="section-head"><div><p class="eyebrow">Interest mix</p><h2>What travellers can explore</h2></div><span class="meta">{len(data["category_mix"])} categories</span></div>{category_bars}</section></div><div class="insights-split"><section class="insight-panel"><div class="section-head"><div><p class="eyebrow">Provenance</p><h2>Festival source mix</h2></div><span class="meta">{data["festivals"]:,} records</span></div>{source_bars}<p class="insight-footnote">Official festival pages and announcements are kept distinct from general state tourism portals.</p></section><section class="insight-panel"><div class="section-head"><div><p class="eyebrow">Data quality</p><h2>Documentation coverage</h2></div><span class="meta">Live checks</span></div><div class="coverage-list">{coverage_row('Places with a source link', data['source_linked_places'], total)} {coverage_row('Places with a primary image', data['image_places'], total)} {coverage_row('Districts with at least one place', data['districts_with_places'], data['districts'])} {coverage_row('Places with documented accessibility', data['accessibility_documented'], total, 'Unknown stays unknown; no accessibility claims are inferred.')} {coverage_row('Places verified against an official source', data['verified_places'], total, 'The directory remains an editorial, source-linked pilot.')}</div></section></div><section class="section"><div class="section-head"><div><p class="eyebrow">Coverage snapshot</p><h2>How evenly is the directory distributed?</h2></div></div><div class="insight-stat-grid"><div class="insight-stat"><span>Average places per district</span><strong>{data["avg_places_per_district"]}</strong><p>Across all {data["districts"]:,} administrative districts.</p></div><div class="insight-stat"><span>Districts without a detailed place</span><strong>{data["districts_without_places"]:,}</strong><p>Coverage gaps are explicit rather than filled with invented entries.</p></div><div class="insight-stat"><span>UNESCO-linked share</span><strong>{percent(data["unesco_places"]):.1f}%</strong><p>{data["unesco_places"]:,} places link to a heritage record.</p></div></div></section><p class="notice">This dashboard aggregates stored fields from the same SQLite directory. It does not infer seasons, costs, accessibility or travel times; missing data remains missing until a source is added.</p>'''
        insights_schema = {
            '@context': 'https://schema.org',
            '@type': 'Dataset',
            'name': 'India Explorer directory coverage insights',
            'description': 'Aggregated counts and documentation coverage for places, districts, festivals and trails in India Explorer.',
            'url': f'{SITE_URL}/insights',
            'isAccessibleForFree': True,
        }
        return page_document('Data insights', content, 'Live directory analytics for place coverage, festival provenance and data quality across India Explorer.', canonical_path='/insights', json_ld=insights_schema, og_image='/assets/states/odisha.jpg')

    @app.get('/search', response_class=HTMLResponse)
    def rendered_search(q: str = Query('', max_length=160), kind: str = Query('', max_length=60)):
        query = ' '.join(q.split())
        kinds = [item.strip() for item in kind.split(',') if item.strip() in SEARCH_KIND_LABELS]
        results, answer, tokens, facets = search_directory(query, kinds, 24)
        total_matches = sum(facets.values())
        active_kind = kinds[0] if len(kinds) == 1 else ''

        def search_href(kind_value='', term=None):
            params = {}
            if term is not None:
                params['q'] = term
            elif query:
                params['q'] = query
            if kind_value:
                params['kind'] = kind_value
            return '/search' + (('?' + urllib.parse.urlencode(params)) if params else '')

        filter_items = [
            ('', 'All'), ('place', 'Destinations'), ('district', 'Districts'),
            ('region', 'States & UTs'), ('festival', 'Festivals'), ('circuit', 'Trails'),
        ]
        filter_html = ''.join(
            f'<a class="search-filter {"active" if kind_value == active_kind else ""}" href="{escape(search_href(kind_value), quote=True)}">{escape(label)}</a>'
            for kind_value, label in filter_items
        )
        hidden_kind = (
            f'<input type="hidden" name="kind" value="{escape(kind, quote=True)}">'
            if kinds else ''
        )
        form_html = f'''<form class="search-form" action="/search" method="get" role="search"><span class="search-form-icon" aria-hidden="true">⌕</span><input type="search" name="q" value="{escape(query, quote=True)}" placeholder="Try “beaches in Goa”, “Puri temples” or “UNESCO caves”…" aria-label="Search the directory"><button class="button" type="submit">Search directory</button>{hidden_kind}</form>'''

        search_schema = {
            '@context': 'https://schema.org',
            '@type': 'SearchResultsPage',
            'name': f'Search results for {query}' if query else 'Search the directory',
            'url': f'{SITE_URL}{search_href()}',
            'isAccessibleForFree': True,
        }

        if not query:
            counts = directory_counts()
            festival_count = rows('SELECT COUNT(*) AS n FROM festivals')[0]['n']
            circuit_count = rows('SELECT COUNT(*) AS n FROM circuits')[0]['n']
            examples = [
                ('Beaches in Goa', 'beaches in Goa'),
                ('UNESCO caves', 'UNESCO caves'),
                ('Puri temples', 'Puri temples'),
                ('Wildlife in Assam', 'wildlife in Assam'),
                ('Kerala festivals', 'Kerala festivals'),
            ]
            example_html = ''.join(
                f'<a class="search-example" href="{escape(search_href(term=term), quote=True)}">{escape(label)}</a>'
                for label, term in examples
            )
            content = f'''{breadcrumb_html('Search')}<section class="search-hero"><p class="eyebrow">Grounded semantic search</p><h1>Ask the directory.</h1><p class="lead">Search across {counts['places']:,} detailed places, {counts['districts']:,} districts, {counts['states'] + counts['union_territories']} regions, {festival_count:,} festivals and {circuit_count:,} travel trails. Ranking uses only stored directory fields.</p>{form_html}<div class="search-examples" aria-label="Example searches">{example_html}</div><div class="search-answer search-answer-method"><p class="eyebrow">How it works</p><h2>Grounded, not generated.</h2><p>Results are retrieved with TF-IDF similarity over stored names, descriptions, categories, tags and locations. When an entry clearly matches, the answer quotes its stored description and shows citations. There are no invented places, dates, fees, routes or accessibility claims.</p><p class="search-answer-note">Missing details stay unknown. Confirm time-sensitive details with the linked official source.</p></div><p class="search-method">Try a destination name, a district, a state, a festival, a theme such as “caves”, or a travel trail.</p></section>'''
            return page_document(
                'Search the directory', content,
                'Grounded semantic search across India Explorer destinations, districts, regions, festivals and trails.',
                canonical_path='/search', json_ld=search_schema,
                og_image='/assets/states/odisha.jpg',
            )

        answer_html = ''
        if answer:
            def citation_link(citation):
                attrs = (
                    ' target="_blank" rel="noopener noreferrer"'
                    if citation.get('external') else ''
                )
                return f'<a href="{escape(citation["url"], quote=True)}"{attrs}>{escape(citation["label"])}</a>'

            citations_html = ' · '.join(citation_link(item) for item in answer['citations'])
            answer_html = f'''<section class="search-answer" aria-labelledby="grounded-answer"><p class="eyebrow">Grounded answer</p><h2 id="grounded-answer">From the directory</h2><p>{escape(answer['text'])}</p><p class="search-answer-sources">Sources: {citations_html}</p><p class="search-answer-note">Quotes stored fields only. Confirm time-sensitive details with the linked official source.</p></section>'''
        elif results:
            answer_html = '<p class="search-method">No single entry is a confident enough match for a grounded answer. The closest stored entries are listed below.</p>'

        if results:
            results_html = ''.join(server_search_result(item) for item in results)
        else:
            results_html = (
                f'<div class="search-empty" role="status">No stored entry matched “{escape(query)}”. '
                'Try a simpler place, district, state, festival or theme, or browse '
                '<a href="/explore">Explore destinations</a>.</div>'
            )
        match_word = 'entry' if total_matches == 1 else 'entries'
        content = f'''{breadcrumb_html('Search')}<section class="search-hero"><p class="eyebrow">Grounded semantic search</p><h1>Results for “{escape(query)}”</h1><p class="lead">{total_matches:,} stored {match_word} matched this query. Every result links to its directory record and, where available, its official source.</p>{form_html}<div class="search-filters" aria-label="Filter results by directory type">{filter_html}</div></section>{answer_html}<section class="section"><div class="section-head"><div><p class="eyebrow">Retrieved records</p><h2>Directory matches</h2></div><span class="meta">Showing {len(results)} of {total_matches:,}</span></div><div class="search-results">{results_html}</div></section><p class="search-method">Ranking uses TF-IDF similarity over stored names, descriptions, categories, tags and locations. Answers quote those fields and cite the entry and, where available, its official source. Missing details stay unknown.</p>'''
        return page_document(
            'Search the directory', content,
            f'Grounded semantic search results for {query} across India Explorer destinations, districts, regions, festivals and trails.',
            canonical_path='/search', json_ld=search_schema,
            og_image='/assets/states/odisha.jpg', noindex=True,
        )

    # Captured once per process so sitemap lastmod is stable rather than changing
    # on every request.
    SITEMAP_LASTMOD = datetime.now(timezone.utc).date().isoformat()

    @app.get('/sitemap.xml', response_class=Response)
    def sitemap():
        # /saved is private and client-only, and /month/* now redirects to
        # /festivals?month=N, so neither belongs in the sitemap.
        urls = ['/', '/explore', '/area', '/circuits', '/festivals', '/insights', '/search', '/about']
        urls.extend(f"/circuit/{item['slug']}" for item in rows('SELECT slug FROM circuits'))
        urls.extend(f"/state/{item['slug']}" for item in rows('SELECT slug FROM regions'))
        urls.extend(f"/district/{item['slug']}" for item in rows('SELECT slug FROM districts'))
        urls.extend(f"/place/{item['slug']}" for item in rows('SELECT slug FROM places'))
        urls.extend(f'/festivals?month={month}' for month in range(1, 13))
        body = ''.join(
            f'<url><loc>{escape(SITE_URL + url)}</loc><lastmod>{SITEMAP_LASTMOD}</lastmod></url>'
            for url in urls
        )
        return Response(
            content=f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>',
            media_type='application/xml',
        )

    @app.get('/robots.txt', response_class=PlainTextResponse)
    def robots():
        return f'User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n'

    @app.exception_handler(StarletteHTTPException)
    async def html_aware_http_exception(request: Request, exc: StarletteHTTPException):
        """Render a real page for missing HTML routes, keep JSON for API/static paths."""
        path = request.url.path
        accept = request.headers.get('accept', '')
        prefers_html = 'text/html' in accept or accept in ('*/*', '')
        is_api_or_asset = path.startswith(('/api/', '/assets/')) or '.' in path.rsplit('/', 1)[-1]
        if exc.status_code == 404 and prefers_html and not is_api_or_asset:
            content = '''<section class="section"><p class="eyebrow">Error 404</p><h1>This trail leads nowhere.</h1><p class="lead">We could not find that page. It may have moved, or the destination is not in the directory yet.</p><p><a class="button" href="/explore">Explore destinations</a> <a class="button" href="/">Back home</a></p></section>'''
            return HTMLResponse(
                page_document(
                    'Page not found',
                    content,
                    'The page you requested does not exist.',
                    canonical_path=path,
                    noindex=True,
                ),
                status_code=404,
                headers={'X-Robots-Tag': 'noindex'},
            )
        return await default_http_exception_handler(request, exc)

    # Vercel serves public/ directly from its CDN. Local development still
    # mounts the same files so the app remains runnable without Vercel.
    if not os.getenv('VERCEL'):
        app.mount('/', StaticFiles(directory=ROOT / 'public', html=True), name='website')
    return app


def distance(a, b):
    """Straight-line kilometres, not road distance or journey time."""
    lat1, lat2 = map(math.radians, [a['latitude'], b['latitude']])
    delta_lat = lat2 - lat1
    delta_lon = math.radians(b['longitude'] - a['longitude'])
    h = math.sin(delta_lat / 2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(delta_lon / 2)**2
    return 6371 * 2 * math.asin(min(1, math.sqrt(h)))


app = create_app()
