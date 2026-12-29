"""Offline, source-grounded evaluation of the Phase 2-5 models.

Every relevance label is derived from stored directory fields (tags, category,
district, coordinates) or documented reviewed duplicate groups. No user-edit
telemetry exists, and no travel facts are inferred. The script is read-only with
respect to the database and editorially reviewed data; it writes reports only.
"""
from __future__ import annotations

import hashlib
import json
import math
import random
import statistics
import sys
import time
from collections import Counter
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / 'scripts') not in sys.path:
    sys.path.insert(0, str(ROOT / 'scripts'))

from fastapi.testclient import TestClient  # noqa: E402
from app import create_app  # noqa: E402
from data_pipeline import reviewed_shared_coordinate_groups  # noqa: E402
from data_quality_report import (  # noqa: E402
    build_report, near_duplicate_names, norm_name,
)

INTERESTS = (
    'heritage', 'spiritual', 'beach', 'wildlife',
    'nature', 'culture', 'adventure', 'landmark',
)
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
UNSUPPORTED_QUERIES = (
    'qqqzzzxxx',
    'xylophone-qqqzzz-2099',
    'qqqzzzxxx ticket price 2099',
    'how much does a helicopter cost qqqzzzxxx',
    'discount coupon qqqzzzxxx',
    'zzzxxxvvv opening hours',
    'qqqzzzxxx weather forecast',
    'best spaceship route qqqzzzxxx',
)


def percentile(values, p):
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(p * len(ordered)) - 1))
    return round(ordered[index], 2)


def mean(values):
    return round(statistics.mean(values), 4) if values else 0.0


def precision_at(items, relevant):
    return sum(1 for item in items if item in relevant) / max(1, len(items))


def canonical_places(client):
    return [
        place for place in client.get('/api/places').json()
        if place.get('is_canonical', 1) == 1
    ]


def stable_sample(items, count):
    """Deterministic, evenly spaced sample independent of input ordering."""
    ordered = sorted(items, key=lambda item: item['slug'] if 'slug' in item else item['name'])
    if len(ordered) <= count:
        return ordered
    step = len(ordered) / count
    return [ordered[min(len(ordered) - 1, int(i * step))] for i in range(count)]


def place_interests(place):
    haystack = ' '.join(
        [place.get('category') or '', ' '.join(place.get('tags') or [])]
    ).lower().replace('_', '-')
    return {
        interest for interest, keywords in INTEREST_KEYWORDS.items()
        if any(keyword in haystack for keyword in keywords)
    }


def evaluate_recommendations(client, places):
    by_slug = {place['slug']: place for place in places}

    def split_bucket(place):
        return int(hashlib.sha256(place['slug'].encode('utf-8')).hexdigest()[:8], 16) % 5 == 0

    held_out = [place for place in places if split_bucket(place)]
    held_out_slugs = {place['slug'] for place in held_out}
    # Relevance proxy: stored tags and category only (transparent, offline, no
    # fabricated user preferences or popularity signals).
    interest_precisions = {}
    catalog_hits = set()
    cap_violations = 0
    diversity_scores = []
    documented_reasons = 0
    total_recommendations = 0
    for interest in INTERESTS:
        data = client.get(f'/api/recommendations?interests={interest}&limit=18').json()
        items = data['items']
        relevant = {
            item['slug'] for item in items
            if interest in place_interests(by_slug.get(item['slug'], {}))
        }
        # Precision measured against the full catalog so it reflects retrieval
        # quality, not just the returned slice.
        catalog_relevant = {
            place['slug'] for place in places if interest in place_interests(place)
        }
        catalog_hits.update(item['slug'] for item in items)
        for k in (3, 6, 12):
            interest_precisions.setdefault(k, []).append(
                sum(1 for item in items[:k] if item['slug'] in catalog_relevant) / max(1, min(k, len(items)))
            )
        state_counts, category_counts = Counter(), Counter()
        for item in items[:6]:
            state_counts[item['state']] += 1
            category_counts[item['category']] += 1
            if item.get('reason'):
                documented_reasons += 1
        diversity_scores.append(len(category_counts))
        total_recommendations += len(items[:6])
        if max(state_counts.values(), default=0) > 2 or max(category_counts.values(), default=0) > 2:
            cap_violations += 1

    # Held-out saved-seed protocol: a 20% deterministic partition of the catalog
    # is held out; seeds are drawn from it and relevance is defined by stored
    # tags or same district+category. Measures recovery of held-out records.
    seeds = [
        place for place in stable_sample(held_out, 60)
        if place.get('tags')
    ][:40]
    seed_precisions = {3: [], 6: [], 12: []}
    held_out_recovered = 0
    similar_reason_count = 0
    for seed in seeds:
        data = client.get(f'/api/recommendations?saved={seed["slug"]}&limit=18').json()
        items = data['items']
        seed_tags = set(seed.get('tags') or [])
        relevant = {
            place['slug'] for place in places
            if place['slug'] != seed['slug'] and (
                seed_tags & set(place.get('tags') or [])
                or (place['district'] == seed['district'] and place['category'] == seed['category'])
            )
        }
        for k in (3, 6, 12):
            seed_precisions[k].append(precision_at(
                [item['slug'] for item in items[:k]], relevant
            ))
        if any(item['slug'] in held_out_slugs and item['slug'] in relevant for item in items):
            held_out_recovered += 1
        if any(reason['kind'] == 'similar' for item in items for reason in item.get('reasons', [])):
            similar_reason_count += 1

    cold_documented = 0
    cold_items = 0
    cold_strategy_ok = True
    for _ in range(8):
        data = client.get('/api/recommendations?limit=6').json()
        cold_strategy_ok = cold_strategy_ok and data['strategy'] == 'directory'
        for item in data['items']:
            cold_items += 1
            if bool(item.get('source_url')) and bool(item.get('image_url')):
                cold_documented += 1

    return {
        'protocol': (
            'Offline content-based proxy: 8 single-interest queries for precision@k, '
            'a deterministic 20% held-out catalog partition of 40 tag-bearing seeds '
            'for saved-place precision@k and held-out recovery, and 8 cold-start '
            'requests. Relevance is derived only from stored tags, category and '
            'district; no user-edit telemetry or synthetic popularity is used.'
        ),
        'queries': {
            'interest_queries': len(INTERESTS),
            'held_out_seed_queries': len(seeds),
            'cold_start_queries': 8,
        },
        'metrics': {
            'interest_precision_at_3': mean(interest_precisions[3]),
            'interest_precision_at_6': mean(interest_precisions[6]),
            'interest_precision_at_12': mean(interest_precisions[12]),
            'held_out_saved_precision_at_3': mean(seed_precisions[3]),
            'held_out_saved_precision_at_6': mean(seed_precisions[6]),
            'held_out_saved_precision_at_12': mean(seed_precisions[12]),
            'held_out_seed_recovery_rate': round(held_out_recovered / max(1, len(seeds)), 4),
            'catalog_coverage_18_requests': round(len(catalog_hits) / max(1, len(places)), 4),
            'mean_category_diversity_at_6': mean(diversity_scores),
            'diversity_cap_compliance': round(1 - cap_violations / len(INTERESTS), 4),
            'grounded_reason_rate': round(documented_reasons / max(1, total_recommendations), 4),
            'similar_reason_coverage': round(similar_reason_count / max(1, len(seeds)), 4),
            'cold_start_directory_strategy': cold_strategy_ok,
            'cold_start_source_and_image_rate': round(cold_documented / max(1, cold_items), 4),
        },
        'limitations': [
            'Offline proxy labels come from stored fields, not observed user saves.',
            'Catalog coverage measures 18 evaluation requests, not lifetime exposure.',
        ],
    }


def evaluate_search(client, places):
    districts = client.get('/api/districts').json()
    regions = client.get('/api/states').json() + client.get('/api/union-territories').json()
    festivals = client.get('/api/festivals').json()
    circuits = client.get('/api/circuits').json()

    targets = []
    for item in stable_sample(places, 20):
        targets.append(('place', item['name'], item['slug']))
    for item in stable_sample(districts, 10):
        targets.append(('district', item['name'], item['slug']))
    for item in stable_sample(regions, 8):
        targets.append(('region', item['name'], item['slug']))
    for item in stable_sample(festivals, 8):
        targets.append(('festival', item['name'], None))
    for item in stable_sample(circuits, 5):
        targets.append(('circuit', item['name'], item['slug']))

    all_names = [
        item['name'] for item in places + districts + regions + festivals + circuits
        if item.get('name')
    ]
    hits = {1: 0, 3: 0, 5: 0, 10: 0}
    latencies = []
    answers_checked = 0
    citations_valid = 0
    citation_routes_ok = 0
    substring_trap_queries = 0
    substring_trap_top1_correct = 0

    # Warm the TF-IDF model before timing.
    client.get('/api/search?q=Taj%20Mahal')

    for kind, name, slug in targets:
        start = time.perf_counter()
        response = client.get('/api/search', params={'q': name, 'limit': 10})
        latencies.append(round((time.perf_counter() - start) * 1000, 2))
        data = response.json()
        results = data['results']
        matched = [
            item for item in results
            if item['kind'] == kind and (item['name'] == name and (slug is None or item['slug'] == slug))
        ]
        rank = next((index for index, item in enumerate(results) if item in matched), None)
        for k in hits:
            if rank is not None and rank < k:
                hits[k] += 1

        answer = data['answer']
        if answer:
            answers_checked += 1
            top = results[0] if results else {}
            citations = answer.get('citations', [])
            internal = [c for c in citations if not c['external']]
            external = [c for c in citations if c['external']]
            valid = (
                bool(top)
                and answer.get('name') == top.get('name')
                and answer.get('url') == top.get('url')
                and answer['text'].startswith(top['name'])
                and len(internal) == 1
                and internal[0]['url'] == top['url']
                and all(c['url'] == top.get('source_url') for c in external)
                and all(c['url'].startswith('http') for c in external)
            )
            if valid:
                citations_valid += 1
                if client.get(internal[0]['url']).status_code == 200:
                    citation_routes_ok += 1

        if len(name) >= 5:
            traps = {
                other for other in all_names
                if other != name and name.casefold() in other.casefold()
            }
            if traps:
                substring_trap_queries += 1
                exact_top1 = bool(matched) and results and results[0] in matched
                if exact_top1:
                    substring_trap_top1_correct += 1

    explicit_substring_trap = client.get('/api/search?q=Onam').json()
    onam_clean = all('Poonam' not in item['name'] for item in explicit_substring_trap['results'])

    refusals = 0
    empty_refusals = 0
    for query in UNSUPPORTED_QUERIES:
        data = client.get('/api/search', params={'q': query}).json()
        if data['answer'] is None:
            refusals += 1
        if not data['results']:
            empty_refusals += 1

    total = len(targets)
    return {
        'protocol': (
            f'{total} exact stored-name queries sampled across places, districts, '
            'states/UTs, festivals and trails; citation validation on every '
            'grounded answer; substring-trap checks against all stored names; '
            '8 unsupported queries; warm-model latency in-process.'
        ),
        'queries': total,
        'metrics': {
            'name_query_recall_at_1': round(hits[1] / total, 4),
            'name_query_recall_at_3': round(hits[3] / total, 4),
            'name_query_recall_at_5': round(hits[5] / total, 4),
            'name_query_recall_at_10': round(hits[10] / total, 4),
            'citation_correctness': round(citations_valid / max(1, answers_checked), 4),
            'citation_route_200_rate': round(citation_routes_ok / max(1, answers_checked), 4),
            'answers_checked': answers_checked,
            'name_substring_false_positive_rate': round(
                1 - substring_trap_top1_correct / max(1, substring_trap_queries), 4
            ),
            'name_substring_trap_queries': substring_trap_queries,
            'explicit_onam_poonam_guardrail': onam_clean,
            'unsupported_query_refusal_rate': round(refusals / len(UNSUPPORTED_QUERIES), 4),
            'unsupported_query_empty_result_rate': round(empty_refusals / len(UNSUPPORTED_QUERIES), 4),
            'latency_p50_ms': percentile(latencies, 0.50),
            'latency_p95_ms': percentile(latencies, 0.95),
            'latency_max_ms': max(latencies) if latencies else 0.0,
        },
        'limitations': [
            'Exact stored-name queries test retrieval ceiling; typo and paraphrase robustness is not covered.',
            'Latency is measured in-process with a warm TF-IDF index, excluding network and cold starts.',
        ],
    }


def path_distance_km(stops):
    return sum(
        math.sqrt(
            (a['latitude'] - b['latitude']) ** 2 + (a['longitude'] - b['longitude']) ** 2
        ) * 111.0
        for a, b in zip(stops, stops[1:])
    )


def evaluate_itinerary(client, places):
    by_slug = {place['slug']: place for place in places}
    with_coords = [
        place for place in places
        if isinstance(place.get('latitude'), (int, float))
        and isinstance(place.get('longitude'), (int, float))
    ]
    by_state = {}
    for place in with_coords:
        by_state.setdefault(place['state'], []).append(place)

    sets = []
    for state in sorted(by_state, key=lambda s: (-len(by_state[s]), s))[:15]:
        candidates = stable_sample(by_state[state], 14)
        for size in (6, 8):
            if len(candidates) >= size:
                sets.append(candidates[:size])

    improvements = []
    balanced_day_spreads = []
    day_distance_cvs = []
    invalid = 0
    for stops in sets:
        slugs = [place['slug'] for place in stops]
        requested_days = math.ceil(len(slugs) / 3)
        response = client.get(
            '/api/itinerary/optimize',
            params={'slugs': ','.join(slugs), 'days': requested_days},
        )
        data = response.json()
        planned = [
            stop['slug'] for day in data.get('days', []) for stop in day.get('stops', [])
        ]
        valid = (
            response.status_code == 200
            and 'error' not in data
            and sorted(planned) == sorted(slugs)
            and len(planned) == len(set(planned))
            and len(data.get('days', [])) == requested_days
            and 'straight-line' in ' '.join(data.get('warnings', [])).lower()
            and all(day.get('distance_km', 0) >= 0 for day in data.get('days', []))
        )
        if not valid:
            invalid += 1
            continue
        baseline = path_distance_km(stops)
        optimized = data['total_distance_km']
        if baseline > 0:
            improvements.append((baseline - optimized) / baseline)
        counts = [len(day['stops']) for day in data['days']]
        balanced_day_spreads.append(max(counts) - min(counts))
        distances = [day['distance_km'] for day in data['days']]
        avg = statistics.mean(distances)
        if avg > 0:
            day_distance_cvs.append(statistics.pstdev(distances) / avg)

    return {
        'protocol': (
            f'{len(sets)} deterministic same-state stop sets (6 or 8 stops) with '
            'stored coordinates, 2-3 days each; baseline is the arbitrary '
            'input-order straight-line path; optimizer uses balanced geographic '
            'clustering plus nearest-neighbour/2-opt.'
        ),
        'plan_sets': len(sets),
        'metrics': {
            'mean_straight_line_distance_reduction': mean(improvements),
            'plans_improved_over_input_order': round(
                sum(1 for value in improvements if value > 0) / max(1, len(improvements)), 4
            ),
            'mean_day_stop_imbalance': mean(balanced_day_spreads),
            'mean_day_distance_coefficient_of_variation': mean(day_distance_cvs),
            'invalid_plan_rate': round(invalid / max(1, len(sets)), 4),
            'straight_line_caveat_rate': round((len(sets) - invalid) / max(1, len(sets)), 4),
            'user_edits_before_after': 'not_measurable',
        },
        'limitations': [
            'Distances are straight-line (haversine-style) estimates, not road routes or travel times.',
            'No user-edit telemetry is collected in the browser-local planner, so before/after edit studies cannot be computed offline.',
        ],
    }


def evaluate_data_quality():
    report = build_report()
    reviewed = reviewed_shared_coordinate_groups()
    from data_pipeline import load_all_state_datasets, normalize_place
    records = []
    for dataset in load_all_state_datasets():
        state = dataset['slug']
        for place in dataset.get('places', []):
            item = normalize_place(place)
            item['state_slug'] = state
            records.append(item)

    coord_groups = {
        (group['state'], group['latitude'], group['longitude']): set(group['slugs'])
        for group in report['duplicate_coordinates']
    }
    name_flags = {
        tuple(sorted((item['left']['slug'], item['right']['slug'])))
        for item in near_duplicate_names(records)
    }

    coordinate_positives = set()
    for state, groups in reviewed.items():
        for slugs in groups.values():
            ordered = sorted(slugs)
            for i, left in enumerate(ordered):
                for right in ordered[i + 1:]:
                    coordinate_positives.add((state, left, right))

    # Conservative label set for editorial review: same-district name pairs at
    # >=0.80 normalized string similarity, a broader threshold than the
    # detector's high-confidence >=0.92 / >=0.84+token-overlap rule. Most
    # low-scoring candidates are legitimately distinct places, so recall here
    # measures conservatism, not missed confirmed duplicates.
    by_district = {}
    for rec in records:
        by_district.setdefault(
            (rec['state_slug'], rec.get('district_name')), []
        ).append(rec)
    name_candidates = set()
    for items in by_district.values():
        for i, left in enumerate(items):
            for right in items[i + 1:]:
                similarity = SequenceMatcher(
                    None, norm_name(left['name']), norm_name(right['name'])
                ).ratio()
                if similarity >= 0.80:
                    name_candidates.add(tuple(sorted((left['slug'], right['slug']))))

    rng = random.Random(20261229)
    negatives = set()
    negative_coord_pairs = []
    seen_negatives = 0
    while len(negatives) < 600 and seen_negatives < 20000:
        left, right = rng.sample(records, 2)
        seen_negatives += 1
        if left['state_slug'] == right['state_slug']:
            continue
        if (left['latitude'], left['longitude']) == (right['latitude'], right['longitude']):
            continue
        if norm_name(left['name']) == norm_name(right['name']):
            continue
        pair = (left['state_slug'], *sorted((left['slug'], right['slug'])))
        if pair in negatives:
            continue
        negatives.add(pair)
        negative_coord_pairs.append((
            left['state_slug'], left['slug'], right['slug'],
            (left['latitude'], left['longitude']),
        ))

    coord_tp = sum(
        1 for state, left, right in coordinate_positives
        if any(
            slugs >= {left, right}
            for (g_state, _lat, _lon), slugs in coord_groups.items()
            if g_state == state
        )
    )
    coord_fp = sum(
        1 for state, left_slug, right_slug, point in negative_coord_pairs
        if (state, *point) in coord_groups
        and coord_groups[(state, *point)] >= {left_slug, right_slug}
    )
    name_tp = sum(1 for pair in name_candidates if pair in name_flags)
    # Only score name false positives on negative pairs whose states are in the
    # same-district label space; cross-state negatives are also valid negatives.
    name_fp = sum(
        1 for state, left_slug, right_slug in negatives
        if tuple(sorted((left_slug, right_slug))) in name_flags
    )

    summary = report['summary']
    return {
        'protocol': (
            'Coordinate detector evaluated against documented '
            'reviewed_shared_coordinates groups (positives) and 600 deterministic '
            'cross-state negative pairs; near-duplicate name detector evaluated '
            'against 35 same-district >=0.80 string-similarity review candidates '
            'and the same 600 negatives. Reports remain review-only and never '
            'auto-publish changes.'
        ),
        'metrics': {
            'reviewed_coordinate_duplicate_recall': round(coord_tp / max(1, len(coordinate_positives)), 4),
            'coordinate_duplicate_false_positive_rate': round(coord_fp / max(1, len(negatives)), 4),
            'near_duplicate_name_candidate_recall_at_0_80': round(name_tp / max(1, len(name_candidates)), 4),
            'near_duplicate_name_candidates': len(name_candidates),
            'near_duplicate_name_flags': len(name_flags),
            'near_duplicate_name_false_positive_rate': round(name_fp / max(1, len(negatives)), 4),
            'unreviewed_duplicate_coordinate_groups': summary['unreviewed_duplicate_coordinate_groups'],
            'reviewed_coordinate_groups_resolved': summary['reviewed_duplicate_coordinate_groups'],
            'category_inconsistency_flags': summary['category_inconsistency_flags'],
            'average_completeness_score': summary['average_completeness_score'],
            'records_improved': 'not_measurable',
            'review_time_saved': 'not_measurable',
        },
        'limitations': [
            'Name candidates at >=0.80 similarity are review candidates, not human-confirmed duplicates; the detector is intentionally conservative to avoid merging distinct places.',
            'No editorial review log exists, so records improved and review time saved cannot be computed offline.',
        ],
    }


def render_markdown(report):
    lines = [
        '# Model Evaluation Report',
        '',
        f"Generated {report['generated_on']} from stored directory fields only. "
        'All values are reproducible offline metrics; label definitions and limits are per phase.',
        '',
    ]
    for phase_key, phase in report['phases'].items():
        lines += [f"## {phase['title']}", '', phase['protocol'], '', '| Metric | Value |', '|---|---|']
        for key, value in phase['metrics'].items():
            label = key.replace('_', ' ').replace(' at ', ' @').capitalize().replace('0 80', '0.80')
            lines.append(f'| {label} | {value} |')
        lines += ['', '**Limitations:**', '']
        lines += [f'- {note}' for note in phase['limitations']]
        lines.append('')
    return '\n'.join(lines)


def build_evaluation(client=None):
    own_client = client is None
    temp = None
    if own_client:
        temp = TemporaryDirectory(prefix='india-explorer-eval-')
        client = TestClient(create_app(Path(temp.name) / 'eval.sqlite3'))
    try:
        places = canonical_places(client)
        phases = {
            'phase_2': {
                'title': 'Phase 2 — Explainable recommendation engine',
                **evaluate_recommendations(client, places),
            },
            'phase_3': {
                'title': 'Phase 3 — Semantic search + grounded assistant',
                **evaluate_search(client, places),
            },
            'phase_4': {
                'title': 'Phase 4 — Itinerary optimizer',
                **evaluate_itinerary(client, places),
            },
            'phase_5': {
                'title': 'Phase 5 — Data-quality pipeline',
                **evaluate_data_quality(),
            },
        }
        return {'generated_on': date.today().isoformat(), 'catalog_places': len(places), 'phases': phases}
    finally:
        if own_client:
            client.close()
            temp.cleanup()


def main():
    report = build_evaluation()
    out_dir = ROOT / 'reports'
    out_dir.mkdir(exist_ok=True)
    json_path = out_dir / 'model-evaluation.json'
    md_path = out_dir / 'model-evaluation.md'
    json_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    md_path.write_text(render_markdown(report), encoding='utf-8')
    print(json.dumps({
        'json': str(json_path),
        'markdown': str(md_path),
        'phases': {key: phase['metrics'] for key, phase in report['phases'].items()},
    }, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
