from __future__ import annotations

import json
import sqlite3
import sys
from collections import Counter, defaultdict
from difflib import SequenceMatcher
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from data_pipeline import load_all_state_datasets, normalize_place, reviewed_shared_coordinate_groups  # noqa: E402
from seed import seed  # noqa: E402

UNKNOWN = 'Not yet documented.'
TEXT_FIELDS = ['description', 'how_to_reach', 'practical_notes', 'address']
OPTIONAL_DOC_FIELDS = ['entry_fee']
KNOWN_CATEGORIES = {
    'adventure', 'archaeological-site', 'arts-and-crafts', 'ashram', 'attraction', 'beach',
    'buddhist-heritage-site', 'cave', 'city', 'culture', 'dam-and-reservoir', 'family',
    'fort', 'garden-and-cultural-park', 'heritage', 'heritage-site', 'hill-station', 'lake',
    'landmark', 'local-attraction', 'monastery', 'monument', 'museum', 'national-park',
    'nature', 'palace', 'pilgrimage', 'river-and-nature-site', 'spiritual', 'temple',
    'town-and-regional-attraction', 'viewpoint', 'viewpoint-and-nature-site', 'waterfall',
    'wetland-and-birdwatching', 'wildlife', 'wildlife-sanctuary', 'zoo',
    'archaeological-and-religious-site', 'arts-and-crafts-centre', 'barrage',
    'cave-and-pilgrimage-site', 'cave-and-rock-art', 'church', 'cultural-venue',
    'culture-and-heritage', 'dam', 'forest-and-nature-area', 'fossil-park',
    'heritage-and-spiritual-site', 'heritage-sites', 'hills-and-heritage',
    'historical-monument', 'industrial-attraction', 'jain-pilgrimage-site',
    'natural-phenomenon', 'nature-and-forest-area', 'nature-and-religious-site',
    'nature-and-valley', 'nature-and-viewpoints', 'reservoir', 'river-confluence',
    'rock-art', 'temple-and-archaeological-site', 'temple-and-nature-site',
    'temple-and-waterfall', 'temples', 'university-and-heritage-site',
}

CATEGORY_HINTS = {
    'temple': {'temple', 'spiritual', 'heritage', 'heritage-site', 'pilgrimage', 'jain-pilgrimage-site'},
    'mosque': {'spiritual', 'heritage', 'heritage-site', 'mosque'},
    'church': {'spiritual', 'heritage', 'heritage-site', 'church'},
    'gurudwara': {'spiritual', 'heritage', 'heritage-site'},
    'monastery': {'monastery', 'spiritual', 'heritage', 'buddhist-heritage-site'},
    'fort': {'fort', 'heritage', 'heritage-site'},
    'palace': {'palace', 'heritage', 'heritage-site'},
    'museum': {'museum', 'culture', 'heritage', 'heritage-site'},
    'beach': {'beach', 'nature'},
    'waterfall': {'waterfall', 'nature'},
    'lake': {'lake', 'nature', 'dam-and-reservoir'},
    'dam': {'dam', 'dam-and-reservoir', 'nature', 'barrage'},
    'wildlife': {'wildlife', 'wildlife-sanctuary', 'national-park', 'nature'},
    'sanctuary': {'wildlife-sanctuary', 'wildlife', 'national-park', 'nature', 'wetland-and-birdwatching'},
    'national park': {'national-park', 'wildlife', 'nature'},
    'cave': {'cave', 'nature', 'heritage', 'archaeological-site'},
}


def norm_name(value):
    return ' '.join(''.join(ch.lower() if ch.isalnum() else ' ' for ch in str(value or '')).split())


def token_set(value):
    return {token for token in norm_name(value).split() if len(token) > 2}


def completeness_score(place):
    checks = {
        'description': bool(place.get('description')) and place.get('description') != UNKNOWN,
        'how_to_reach': bool(place.get('how_to_reach')) and place.get('how_to_reach') != UNKNOWN,
        'practical_notes': bool(place.get('practical_notes')) and place.get('practical_notes') != UNKNOWN,
        'address': bool(place.get('address')) and place.get('address') != UNKNOWN,
        'entry_fee_documented': bool(place.get('entry_fee')) and place.get('entry_fee') != UNKNOWN,
        'image_url': bool(place.get('image_url')),
        'source_url': str(place.get('source_url', '')).startswith('https://'),
    }
    score = round(100 * sum(checks.values()) / len(checks), 1)
    return score, checks


def near_duplicate_names(records):
    findings = []
    by_state = defaultdict(list)
    for rec in records:
        by_state[rec['state_slug']].append(rec)
    for state, items in by_state.items():
        buckets = defaultdict(list)
        for rec in items:
            tokens = sorted(token_set(rec['name']))
            key = tokens[0] if tokens else norm_name(rec['name'])[:1]
            buckets[key].append(rec)
        seen = set()
        for bucket in buckets.values():
            for i, left in enumerate(bucket):
                for right in bucket[i + 1:]:
                    pair = tuple(sorted([left['slug'], right['slug']]))
                    if pair in seen:
                        continue
                    a, b = norm_name(left['name']), norm_name(right['name'])
                    if not a or not b:
                        continue
                    ratio = SequenceMatcher(None, a, b).ratio()
                    overlap = token_set(a) & token_set(b)
                    same_district = left.get('district_name') and left.get('district_name') == right.get('district_name')
                    if ratio >= 0.92 or (ratio >= 0.84 and len(overlap) >= 2 and same_district):
                        seen.add(pair)
                        findings.append({
                            'state': state,
                            'left': {'slug': left['slug'], 'name': left['name'], 'district': left.get('district_name')},
                            'right': {'slug': right['slug'], 'name': right['name'], 'district': right.get('district_name')},
                            'similarity': round(ratio, 3),
                            'same_district': bool(same_district),
                        })
    return sorted(findings, key=lambda x: (-x['similarity'], x['state'], x['left']['slug']))


def category_inconsistencies(records):
    findings = []
    for rec in records:
        category = rec.get('category') or ''
        name = rec.get('name') or ''
        lower = name.lower()
        if category and category not in KNOWN_CATEGORIES:
            findings.append({'slug': rec['slug'], 'name': name, 'state': rec['state_slug'], 'category': category, 'issue': 'unknown_category'})
        for hint, allowed in CATEGORY_HINTS.items():
            pattern = r'\b' + re.escape(hint) + r'\b'
            if re.search(pattern, lower) and category and category not in allowed:
                findings.append({
                    'slug': rec['slug'], 'name': name, 'state': rec['state_slug'], 'category': category,
                    'issue': 'name_category_mismatch',
                    'hint': hint,
                    'allowed_examples': sorted(allowed)[:5],
                })
                break
    return findings


def build_report():
    datasets = load_all_state_datasets()
    reviewed = reviewed_shared_coordinate_groups()
    records = []
    for dataset in datasets:
        state = dataset['slug']
        for place in dataset.get('places', []):
            p = normalize_place(place)
            p['state_slug'] = state
            p['state_name'] = dataset.get('name', state)
            records.append(p)

    missing_clusters = defaultdict(int)
    by_state_missing = defaultdict(lambda: Counter())
    completeness = []
    coord_groups = defaultdict(list)
    for rec in records:
        score, checks = completeness_score(rec)
        completeness.append({'slug': rec['slug'], 'name': rec['name'], 'state': rec['state_slug'], 'score': score, 'missing': [k for k, v in checks.items() if not v]})
        for field, ok in checks.items():
            if not ok:
                missing_clusters[field] += 1
                by_state_missing[rec['state_slug']][field] += 1
        coord_groups[(rec['state_slug'], rec['latitude'], rec['longitude'])].append(rec)

    duplicate_coordinates = []
    for (state, lat, lon), items in coord_groups.items():
        if len(items) < 2:
            continue
        slugs = {item['slug'] for item in items}
        reviewed_group = reviewed.get(state, {}).get((lat, lon))
        duplicate_coordinates.append({
            'state': state,
            'latitude': lat,
            'longitude': lon,
            'count': len(items),
            'reviewed': reviewed_group == slugs,
            'slugs': sorted(slugs),
        })
    duplicate_coordinates.sort(key=lambda x: (x['reviewed'], -x['count'], x['state']))

    near_dupes = near_duplicate_names(records)
    inconsistencies = category_inconsistencies(records)
    lowest = sorted(completeness, key=lambda x: (x['score'], x['state'], x['slug']))[:50]

    report = {
        'summary': {
            'canonical_places': len(records),
            'states': len(datasets),
            'near_duplicate_name_pairs': len(near_dupes),
            'duplicate_coordinate_groups': len(duplicate_coordinates),
            'reviewed_duplicate_coordinate_groups': sum(1 for x in duplicate_coordinates if x['reviewed']),
            'unreviewed_duplicate_coordinate_groups': sum(1 for x in duplicate_coordinates if not x['reviewed']),
            'category_inconsistency_flags': len(inconsistencies),
            'average_completeness_score': round(sum(x['score'] for x in completeness) / max(1, len(completeness)), 2),
        },
        'missing_field_clusters': dict(sorted(missing_clusters.items(), key=lambda x: (-x[1], x[0]))),
        'missing_field_clusters_by_state': {
            state: dict(sorted(counter.items(), key=lambda x: (-x[1], x[0])))
            for state, counter in sorted(by_state_missing.items())
        },
        'duplicate_coordinates': duplicate_coordinates,
        'near_duplicate_names': near_dupes[:200],
        'category_inconsistencies': inconsistencies[:200],
        'lowest_completeness': lowest,
    }
    return report


def render_markdown(report):
    s = report['summary']
    lines = [
        '# Data Quality Report',
        '',
        'Generated from canonical state datasets. This report is for editorial review; it does not change data.',
        '',
        '## Summary',
        '',
        f"- Canonical places: {s['canonical_places']}",
        f"- States/UT datasets: {s['states']}",
        f"- Average completeness score: {s['average_completeness_score']}",
        f"- Near-duplicate name pairs: {s['near_duplicate_name_pairs']}",
        f"- Duplicate coordinate groups: {s['duplicate_coordinate_groups']} ({s['reviewed_duplicate_coordinate_groups']} reviewed, {s['unreviewed_duplicate_coordinate_groups']} unreviewed)",
        f"- Category inconsistency flags: {s['category_inconsistency_flags']}",
        '',
        '## Missing field clusters',
        '',
    ]
    for field, count in report['missing_field_clusters'].items():
        lines.append(f'- `{field}`: {count}')
    lines += ['', '## Unreviewed duplicate coordinates', '']
    unreviewed = [g for g in report['duplicate_coordinates'] if not g['reviewed']]
    if not unreviewed:
        lines.append('- None')
    else:
        for g in unreviewed[:50]:
            lines.append(f"- {g['state']} {g['latitude']}, {g['longitude']} ({g['count']}): {', '.join(g['slugs'])}")
    lines += ['', '## Near-duplicate names (review)', '']
    if not report['near_duplicate_names']:
        lines.append('- None')
    else:
        for item in report['near_duplicate_names'][:50]:
            lines.append(f"- {item['state']} [{item['similarity']}] {item['left']['name']} (`{item['left']['slug']}`) <-> {item['right']['name']} (`{item['right']['slug']}`)")
    lines += ['', '## Category inconsistency flags (review)', '']
    if not report['category_inconsistencies']:
        lines.append('- None')
    else:
        for item in report['category_inconsistencies'][:50]:
            hint = f" hint={item['hint']}" if item.get('hint') else ''
            lines.append(f"- {item['state']} `{item['slug']}` ({item['name']}) category={item['category']} issue={item['issue']}{hint}")
    lines += ['', '## Lowest completeness records', '']
    for item in report['lowest_completeness'][:30]:
        lines.append(f"- {item['state']} `{item['slug']}` score={item['score']} missing={','.join(item['missing'])}")
    lines.append('')
    return '\n'.join(lines)


def main():
    report = build_report()
    out_dir = ROOT / 'reports'
    out_dir.mkdir(exist_ok=True)
    json_path = out_dir / 'data-quality-report.json'
    md_path = out_dir / 'data-quality-report.md'
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    md_path.write_text(render_markdown(report), encoding='utf-8')
    print(json.dumps({'json': str(json_path), 'markdown': str(md_path), 'summary': report['summary']}, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
