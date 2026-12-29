# India Explorer — Data Science & AI Roadmap

Goal: add intermediate-level, source-grounded data science and AI features without inventing travel facts. Every model output must trace back to stored directory fields or an explicit “Not yet documented” state.

## Existing data we can use

| Source | Useful fields |
|---|---|
| `places` | name, description, category, latitude, longitude, district, state, source URL, image, heritage link, accessibility status, verification status |
| `districts` | name, slug, region, description, food notes |
| `regions` | state/UT name, kind, description, cover image |
| `festivals` | name, description, date type, months, districts, source kind, source URL, occurrences |
| `circuits` / `circuit_places` | trail name, tagline, stops, stop order, notes |
| Browser-local profile | interests, saved places, recently viewed, collections, theme |
| Browser-local planner | saved-place order, days, start times, notes |

## Phase 1 — Directory insights dashboard (implemented)

**Outcome:** a live `/insights` page and `/api/insights` endpoint.

- Aggregate place counts by state, category, district coverage and festival source mix.
- Show documentation coverage: source links, images, accessibility, verification.
- Show concentration: top states, top-five share, average places per district.
- Use only stored fields; no inferred seasons, costs or accessibility claims.

**Skills demonstrated:** SQL aggregation, EDA, data storytelling, coverage analysis, FastAPI endpoint design, SSR dashboard, accessible charts.

## Phase 2 — Explainable recommendation engine (implemented)

**Outcome:** `/api/recommendations`, an upgraded "Recommended for you" home row, and "Similar places" on every destination page.

- Builds a TF-IDF matrix from `description`, `name`, `category`, `tags`, state and district.
- Scores with cosine similarity, then reranks with interest matching and a two-per-state, two-per-category diversity cap.
- Uses saved/recent/interest signals from the existing browser-local profile.
- Returns a grounded reason per item: matched interest, related saved/viewed place, shared theme, same district or documented-entry fallback.
- Cold start falls back to documentation quality (source link, image, heritage link, verification), not invented popularity.

**Evaluation:** precision@k on held-out saved places, catalog coverage, category diversity, cold-start fallback to popular but source-linked places.

**Skills demonstrated:** feature engineering, content-based filtering, similarity search, ranking evaluation, explainable ML.

## Phase 3 — Semantic search + grounded assistant (implemented)

**Outcome:** `/api/search` and a server-rendered `/search` page covering places, districts, states, festivals and trails.

- Builds a TF-IDF index from stored names, descriptions, categories, tags and locations, with name and phrase boosts.
- Retrieves top-k records, then produces an extractive answer only when a stored entry is a clear match.
- Every answer cites the directory entry and, where available, its official source; unsupported questions return no answer.
- Falls back to retrieval-only results when no confident match exists, so no model key or external service is required.

**Evaluation:** retrieval recall@k, citation correctness, false-positive checks on name substrings, refusal behaviour for unsupported queries, latency.

**Skills demonstrated:** text retrieval, TF-IDF/cosine ranking, retrieval-augmented answer grounding, citation design, guardrails, evaluation.

## Phase 4 — Itinerary optimizer (implemented)

**Outcome:** draft day-wise plans from saved places.

- Cluster stops by coordinates and trip days.
- Order stops with a nearest-neighbour/TSP-style heuristic.
- Score plans for travel distance, category diversity and day balance.
- Keep existing straight-line distance caveat and route-validation warning.

**Evaluation:** total straight-line distance, balance across days, user edits before/after, invalid-plan rate.

**Skills demonstrated:** geospatial analysis, clustering, optimization heuristics, product-focused ML.

## Phase 5 — Data-quality pipeline (implemented)

**Outcome:** repeatable report for editorial review.

- Detect near-duplicate names, duplicate coordinates and missing-field clusters.
- Score records by documentation completeness.
- Flag possible tag/category inconsistencies for human review.
- Emit JSON/Markdown reports; never auto-publish changes.

**Evaluation:** duplicate recall, false-positive rate, number of records improved, review time saved.

**Skills demonstrated:** data cleaning, anomaly detection, NLP-assisted labelling, human-in-the-loop workflow.

## Evaluation results (2026-12-30)

Reproduce with `python scripts/evaluate_models.py`, which writes
`reports/model-evaluation.json` and `reports/model-evaluation.md`. All labels
come from stored directory fields or documented reviewed coordinate groups; no
user-edit telemetry or synthetic popularity is invented. Full protocol,
definitions and limitations are recorded in the report.

| Phase | Metric | Result |
|---|---|---|
| 2 — Recommendations | Interest precision@3 / @6 / @12 | 0.9583 / 0.9167 / 0.8333 |
| 2 | Held-out saved-seed precision@3 / @6 / @12 | 0.5093 / 0.3241 / 0.1667 |
| 2 | Held-out seed recovery rate (top-18) | 0.3333 |
| 2 | Catalog coverage (18 evaluation requests) | 0.0227 |
| 2 | Mean category diversity@6 / diversity-cap compliance | 3.75 / 1.0 |
| 2 | Grounded reason rate / cold-start source+image rate | 1.0 / 1.0 |
| 3 — Search | Name-query recall@1 / @3 / @10 (51 queries) | 0.9804 / 1.0 / 1.0 |
| 3 | Citation correctness / citation route 200 rate | 1.0 / 1.0 |
| 3 | Name-substring false-positive rate / `Onam`↛`Poonam` | 0.0909 / pass |
| 3 | Unsupported-query refusal rate | 1.0 |
| 3 | Latency p50 / p95 / max (warm in-process) | ~53 ms / ~74 ms / ~95 ms |
| 4 — Itinerary | Mean straight-line distance reduction vs input order | 0.5166 |
| 4 | Plans improved / invalid plans / caveat rate | 1.0 / 0.0 / 1.0 |
| 4 | Mean day-stop imbalance / day-distance CV | 0.5 / 0.3234 |
| 5 — Data quality | Reviewed coordinate-duplicate recall / FP rate | 1.0 / 0.0 |
| 5 | Near-duplicate name candidate recall (>=0.80) / FP rate | 0.1429 / 0.0 |
| 5 | Unreviewed duplicate coordinate groups | 0 |

**Not measurable offline:** user edits before/after itinerary optimization,
editorial records improved, and review time saved — the browser-local planner
and editorial workflow collect no such telemetry. Search latency excludes
network and cold starts; interest and saved-seed relevance are offline proxies
derived from stored tags, category and district rather than observed user saves.

## Delivery order

1. Insights dashboard — visible quick win.
2. Recommendation engine — uses existing profile/saved data.
3. Semantic search — retrieval first, grounded assistant second.
4. Itinerary optimizer — extends the existing planner.
5. Data-quality pipeline — engineering maturity and editorial leverage.

## Guardrails

- Never invent dates, fees, seasons, accessibility, routes or travel times.
- Keep `unknown` as `unknown` in model features and UI copy.
- Every recommendation or answer links back to a stored record and its source.
- Run `pytest`, `validate_data.py`, `scripts/verify_data.py`, `scripts/evaluate_models.py` and production read-only QA after each phase.
