"""Canonical state-data loading, normalization, validation, and import reporting."""

import html
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
DATA_DIR = ROOT / 'data'
STATE_DATA_DIR = DATA_DIR / 'states'
PLACE_FIELDS = (
    'slug', 'name', 'district_id', 'category', 'latitude', 'longitude', 'description',
    'how_to_reach', 'practical_notes', 'source_url', 'image_url', 'id',
)
TEXT_FIELDS = ('name', 'description', 'how_to_reach', 'practical_notes', 'entry_fee', 'address')
DASH_CORRUPTION = re.compile(r'(?:\u2013.){3,}\u2013?')
MOJIBAKE = re.compile(r'(?:Ã.|Â.|â.|\ufffd)')
LEGACY_HTML_PREFIX = re.compile(r'^\s*class="tab-pane[^"]*"\s+data-id="[^"]*">\s*', re.I)
LEADING_TAG_FRAGMENT = re.compile(r'^\s*[^>\n]{0,160}data-id="[^"]*">\s*', re.I)
HTML_COMMENT = re.compile(r'<!--[\s\S]*?-->')
UNCLOSED_HTML_COMMENT = re.compile(r'<!--[^>]*$')
HTML_TAG = re.compile(r'<[^>]*>')
ORPHAN_TAG_FRAGMENT = re.compile(r'^\s*">\s*')
UNCLOSED_HTML_TAG = re.compile(r'</?[A-Za-z][^>]*$')
EXCESS_BLANK_LINES = re.compile(r'\n{3,}')
HTML_ENTITY = re.compile(r'&(?:#\d+|#x[0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]+);')
ODD_CHARACTERS = re.compile(r'[\ufeff\u00ad]')
INDIA_BOUNDS = (6.0, 38.5, 68.0, 98.5)
UNKNOWN_OBSERVATION = 'Not yet documented.'

# Sentences that assert an unsourced fee, clock schedule, self-verification date
# or an editorial "ideal duration" are removed instead of being shown as facts.
UNSOURCED_SENTENCE = re.compile(
    r'₹|\bRs\.?\s*\d'
    r'|\b\d{1,2}(?:[:.]\d{2})?\s*(?:AM|PM)\b'
    r'|\bverif(?:ied|ication)\b|\blast verified\b'
    r'|\b(?:timings?|visiting hours|opening hours)\b'
    r'|\b(?:entry fee|entry charges|tickets?|fees?)\b'
    r'|\b(?:ideal duration|seasonal closure)\b'
    r'|^\s*(?:open|closed|tickets?)\b'
    r'|^\s*check (?:locally|local|current)'
    r'|^\s*confirm (?:locally|local|current)',
    re.I,
)
PLACEHOLDER_GUIDANCE = re.compile(r'^\s*(?:please\s+)?(?:check|confirm)\s+local(?:ly)?\b', re.I | re.S)


def clean_observations(value):
    """Drop unsourced practical claims while keeping useful visiting advice."""
    if not isinstance(value, str):
        return value
    # Avoid splitting on common abbreviations so price/time fragments stay intact.
    sentences = [part.strip() for part in re.split(r'(?<=[.!?])(?<!\bRs\.)(?<!\bNo\.)(?<!\bSt\.)\s+|\n+', value) if part.strip()]
    kept = [part for part in sentences if not UNSOURCED_SENTENCE.search(part)]
    cleaned = ' '.join(kept).strip()
    return cleaned or (UNKNOWN_OBSERVATION if value.strip() else value)



def sanitize_text(value):
    """Remove legacy HTML fragments left by the original tourism-site import."""
    if not isinstance(value, str):
        return value
    value = LEGACY_HTML_PREFIX.sub('', value)
    value = LEADING_TAG_FRAGMENT.sub('', value)
    value = HTML_COMMENT.sub(' ', value)
    value = UNCLOSED_HTML_COMMENT.sub(' ', value)
    value = HTML_TAG.sub(' ', value)
    value = ORPHAN_TAG_FRAGMENT.sub(' ', value)
    value = UNCLOSED_HTML_TAG.sub(' ', value)
    value = EXCESS_BLANK_LINES.sub('\n\n', value)
    return value.strip()


def normalize_text(value):
    """Normalize Unicode, strip imported markup and repair dash corruption."""
    if not isinstance(value, str):
        return value
    value = unicodedata.normalize('NFC', value)
    value = html.unescape(value).replace('\u00b4', "'")
    value = ODD_CHARACTERS.sub('', value)
    value = sanitize_text(value)
    return DASH_CORRUPTION.sub(lambda match: match.group().replace('\u2013', ''), value).strip()


def asset_path(static_dir, url):
    """Resolve an /assets/... URL to disk, ignoring cache-busting query strings."""
    return static_dir / url.split('?', 1)[0].lstrip('/')


def state_manifest_paths():
    return sorted(STATE_DATA_DIR.glob('*.json')) if STATE_DATA_DIR.exists() else []


def reviewed_shared_coordinate_groups():
    """Return documented shared-coordinate groups keyed by state and point."""
    reviewed = {}
    for path in state_manifest_paths():
        manifest = json.loads(path.read_text(encoding='utf-8'))
        state = manifest.get('slug', path.stem)
        groups = {}
        for group in manifest.get('reviewed_shared_coordinates', []):
            point = (group.get('latitude'), group.get('longitude'))
            groups[point] = {str(slug) for slug in group.get('places', [])}
        reviewed[state] = groups
    return reviewed


def canonical_districts_by_state():
    """Map both state names and state slugs to the canonical district list."""
    source = json.loads((DATA_DIR / 'india-states-districts.json').read_text(encoding='utf-8'))
    by_state = {item['state']: {name.casefold() for name in item['districts']} for item in source}
    for path in state_manifest_paths():
        manifest = json.loads(path.read_text(encoding='utf-8'))
        if manifest.get('name') in by_state:
            by_state[path.stem] = by_state[manifest['name']]
    return by_state


def dataset_version_bytes():
    """Return all canonical data bytes so deployment DB versions change with data."""
    paths = [DATA_DIR / 'india-states-districts.json']
    for manifest_path in state_manifest_paths():
        paths.append(manifest_path)
        try:
            manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
            places_file = manifest.get('places_file')
            if places_file:
                resolved_path = (manifest_path.parent / places_file).resolve()
                if resolved_path.exists():
                    paths.append(resolved_path)
        except Exception:
            pass
    # Include the Odisha places file even when no manifest references it.
    legacy_odisha = DATA_DIR / 'odisha-places.json'
    if legacy_odisha.exists() and legacy_odisha not in paths:
        paths.append(legacy_odisha)
    # Verification overlays must also change the /tmp database version, otherwise
    # a redeploy would keep serving the previous reviewed/unreviewed snapshot.
    verified_overlay = DATA_DIR / 'verified-places.json'
    if verified_overlay.exists() and verified_overlay not in paths:
        paths.append(verified_overlay)
    # Source-checked stay options follow the same version rule as review state.
    accommodation_overlay = DATA_DIR / 'accommodation.json'
    if accommodation_overlay.exists() and accommodation_overlay not in paths:
        paths.append(accommodation_overlay)
    return b''.join(path.read_bytes() for path in paths if path.exists())


def load_state_dataset(state_slug):
    """Load a state manifest and, where configured, its external places document."""
    manifest_path = STATE_DATA_DIR / f'{state_slug}.json'
    if not manifest_path.exists():
        return None
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    if manifest.get('slug') != state_slug:
        raise ValueError(f'{manifest_path} slug does not match its filename')
    places_path = manifest.get('places_file')
    if places_path:
        resolved_path = (manifest_path.parent / places_path).resolve()
        manifest['places'] = json.loads(resolved_path.read_text(encoding='utf-8'))
    manifest.setdefault('places', [])
    return manifest


def load_all_state_datasets():
    """Load all state manifests in alphabetical order."""
    datasets = []
    for path in state_manifest_paths():
        dataset = load_state_dataset(path.stem)
        if dataset:
            datasets.append(dataset)
    return datasets


def normalize_place(place):
    normalized = dict(place)
    for field in TEXT_FIELDS:
        normalized[field] = normalize_text(normalized.get(field, ''))
    if PLACEHOLDER_GUIDANCE.match(normalized.get('how_to_reach', '')):
        normalized['how_to_reach'] = UNKNOWN_OBSERVATION
    normalized['how_to_reach'] = clean_observations(normalized.get('how_to_reach', ''))
    normalized['practical_notes'] = clean_observations(normalized.get('practical_notes', ''))
    return normalized


def validate_state_dataset(dataset, static_dir=ROOT / 'public'):
    """Return data-quality errors and warnings without mutating source data."""
    errors, warnings = [], []
    state = dataset.get('slug', '<unknown>')
    places = dataset.get('places', [])
    if not isinstance(places, list):
        return [f'{state}: places must be a list'], warnings
    slugs = Counter()
    coordinates = Counter()
    coordinate_slugs = {}
    canonical_districts = canonical_districts_by_state().get(state)
    image_sources_path = static_dir / 'assets' / 'places' / 'sources.json'
    image_sources = json.loads(image_sources_path.read_text(encoding='utf-8')) if image_sources_path.exists() else {}
    for index, place in enumerate(places):
        label = f'{state}: places[{index}]'
        missing = [field for field in PLACE_FIELDS if field not in place or place[field] in (None, '')]
        if missing:
            errors.append(f'{label}: missing required fields: {", ".join(missing)}')
            continue
        slug = place['slug']
        slugs[slug] += 1
        if canonical_districts and str(place.get('district_name', '')).casefold() not in canonical_districts:
            errors.append(f'{label}: district_name not in canonical directory: {place.get("district_name")}')
        for field in TEXT_FIELDS:
            value = place.get(field, '')
            if not isinstance(value, str) or DASH_CORRUPTION.search(value) or MOJIBAKE.search(value):
                errors.append(f'{label}: invalid text in {field}')
            elif HTML_ENTITY.search(value) or ODD_CHARACTERS.search(value) or '\u00b4' in value:
                errors.append(f'{label}: unclean text in {field}')
            elif not value:
                warnings.append(f'{label}: missing {field}')
        parsed = urlparse(place['source_url'])
        if parsed.scheme != 'https' or not parsed.netloc:
            errors.append(f'{label}: source_url must be an HTTPS URL')
        latitude, longitude = place['latitude'], place['longitude']
        if not isinstance(latitude, (int, float)) or not isinstance(longitude, (int, float)):
            errors.append(f'{label}: coordinates must be numeric')
        elif not (INDIA_BOUNDS[0] <= latitude <= INDIA_BOUNDS[1] and INDIA_BOUNDS[2] <= longitude <= INDIA_BOUNDS[3]):
            errors.append(f'{label}: coordinates are outside India')
        else:
            point = (latitude, longitude)
            coordinates[point] += 1
            coordinate_slugs.setdefault(point, set()).add(slug)
        image_path = asset_path(static_dir, place['image_url'])
        if not image_path.exists():
            errors.append(f'{label}: image asset does not exist: {place["image_url"]}')
        if slug not in image_sources:
            warnings.append(f'{label}: image attribution is missing')
        for g_img in place.get('gallery_images', []):
            g_path = asset_path(static_dir, g_img['image_url'])
            if not g_path.exists():
                errors.append(f'{label}: gallery image asset does not exist: {g_img["image_url"]}')
            g_key = g_img['image_url'].split('/')[-1].replace('.jpg', '')
            if g_key not in image_sources:
                warnings.append(f'{label}: gallery image attribution is missing for {g_key}')
    errors.extend(f'{state}: duplicate place slug: {slug}' for slug, count in slugs.items() if count > 1)
    reviewed = reviewed_shared_coordinate_groups().get(state, {})
    for (latitude, longitude), count in coordinates.items():
        if count > 1 and reviewed.get((latitude, longitude)) != coordinate_slugs[(latitude, longitude)]:
            warnings.append(f'{state}: duplicated coordinates: {latitude}, {longitude}')
    for (latitude, longitude), reviewed_slugs in reviewed.items():
        if coordinate_slugs.get((latitude, longitude), set()) != reviewed_slugs:
            errors.append(
                f'{state}: reviewed shared coordinate group no longer matches the dataset: '
                f'{latitude}, {longitude}'
            )
    return errors, warnings


def validate_all_state_data():
    """Validate every canonical manifest; Odisha remains the first migrated state."""
    errors, warnings = [], []
    slug_owners = {}
    for path in state_manifest_paths():
        dataset = load_state_dataset(path.stem)
        state = dataset.get('slug', path.stem)
        for place in dataset.get('places', []):
            slug = place.get('slug')
            owner = slug_owners.get(slug)
            if owner and owner != state:
                errors.append(
                    f'cross-state duplicate place slug: {slug} ({owner}, {state})'
                )
            else:
                slug_owners[slug] = state
        state_errors, state_warnings = validate_state_dataset(dataset)
        errors.extend(state_errors)
        warnings.extend(state_warnings)
    return errors, warnings


def validate_database(db, static_dir=ROOT / 'public'):
    """Validate the entire seeded catalogue, including legacy seed records."""
    errors, warnings = [], []
    sources_path = static_dir / 'assets' / 'places' / 'sources.json'
    image_sources = json.loads(sources_path.read_text(encoding='utf-8')) if sources_path.exists() else {}
    regions = db.execute('SELECT id, slug, name, description FROM regions').fetchall()
    region_ids = {region['id'] for region in regions}
    for region in regions:
        for field in ('name', 'description'):
            value = region[field]
            if not value or DASH_CORRUPTION.search(value) or MOJIBAKE.search(value):
                errors.append(f"{region['slug']}: invalid region {field}")
    districts = db.execute('SELECT id, region_id, slug, name, description, food_notes FROM districts').fetchall()
    district_ids = {district['id'] for district in districts}
    seen_districts = Counter()
    for district in districts:
        if district['region_id'] not in region_ids:
            errors.append(f"{district['slug']}: unknown region")
        seen_districts[(district['region_id'], district['name'].casefold())] += 1
        for field in ('name', 'description', 'food_notes'):
            value = district[field]
            if not value or DASH_CORRUPTION.search(value) or MOJIBAKE.search(value):
                errors.append(f"{district['slug']}: invalid district {field}")
    errors.extend(
        f'duplicate district name: {name}' for (_, name), count in seen_districts.items() if count > 1
    )
    places = db.execute('''SELECT id, district_id, slug, name, description, category, latitude, longitude,
        how_to_reach, practical_notes, source_url, image_url, entry_fee, address FROM places''').fetchall()
    seen_slugs, coordinates = Counter(), Counter()
    coordinate_slugs = {}
    reviewed = {}
    for groups in reviewed_shared_coordinate_groups().values():
        for point, slugs in groups.items():
            reviewed[frozenset(slugs)] = point
    for place in places:
        label = place['slug']
        seen_slugs[label] += 1
        if place['district_id'] not in district_ids:
            errors.append(f'{label}: unknown district')
        for field in TEXT_FIELDS:
            value = place[field]
            if DASH_CORRUPTION.search(value) or MOJIBAKE.search(value):
                errors.append(f'{label}: invalid place {field}')
            elif HTML_ENTITY.search(value) or ODD_CHARACTERS.search(value) or '\u00b4' in value:
                errors.append(f'{label}: unclean place {field}')
            elif not value:
                warnings.append(f'{label}: missing place {field}')
        if not place['category']:
            errors.append(f'{label}: missing category')
        parsed = urlparse(place['source_url'])
        if parsed.scheme != 'https' or not parsed.netloc:
            errors.append(f'{label}: source_url must be an HTTPS URL')
        if not (INDIA_BOUNDS[0] <= place['latitude'] <= INDIA_BOUNDS[1] and INDIA_BOUNDS[2] <= place['longitude'] <= INDIA_BOUNDS[3]):
            errors.append(f'{label}: coordinates are outside India')
        point = (place['latitude'], place['longitude'])
        coordinates[point] += 1
        coordinate_slugs.setdefault(point, set()).add(label)
        if not asset_path(static_dir, place['image_url']).exists():
            errors.append(f'{label}: image asset does not exist')
        if label not in image_sources:
            warnings.append(f'{label}: image attribution is missing')
    errors.extend(f'duplicate place slug: {slug}' for slug, count in seen_slugs.items() if count > 1)
    for (latitude, longitude), count in coordinates.items():
        if count > 1 and reviewed.get(frozenset(coordinate_slugs[(latitude, longitude)])) != (latitude, longitude):
            warnings.append(f'duplicated coordinates: {latitude}, {longitude}')
    gallery_rows = db.execute('SELECT place_id, image_url FROM place_images').fetchall()
    for g in gallery_rows:
        if not asset_path(static_dir, g['image_url']).exists():
            errors.append(f"place {g['place_id']}: gallery image asset does not exist: {g['image_url']}")
    return errors, warnings


def import_report():
    """Produce a machine-readable import readiness report for every state dataset."""
    report = {'states': [], 'errors': [], 'warnings': []}
    for path in state_manifest_paths():
        dataset = load_state_dataset(path.stem)
        errors, warnings = validate_state_dataset(dataset)
        places = dataset['places']
        report['states'].append({
            'slug': dataset['slug'],
            'name': dataset.get('name', dataset['slug']),
            'district_count': len({place['district_id'] for place in places}),
            'place_count': len(places),
            'missing_images': sum(not (ROOT / 'public' / place['image_url'].lstrip('/')).exists() for place in places),
            'missing_sources': sum(not place.get('source_url') for place in places),
            'unverified_records': len(places),
            'errors': errors,
            'warnings': warnings,
        })
        report['errors'].extend(errors)
        report['warnings'].extend(warnings)
    return report
