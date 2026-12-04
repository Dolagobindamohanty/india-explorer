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

## Phase 1 — Directory insights dashboard (started)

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

## Phase 3 — Semantic search + grounded assistant

**Outcome:** natural-language search over places, districts and festivals.

- Generate embeddings for place/festival text and store them in SQLite or a small vector index.
- Retrieve top-k records, then optionally synthesise a short answer.
- Every answer must cite place/festival IDs and refuse unsupported claims.
- Keep a retrieval-only fallback when no LLM key is configured.

**Evaluation:** retrieval recall@k, citation correctness, refusal rate for unsupported questions, latency.

**Skills demonstrated:** embeddings, vector search, retrieval-augmented generation, grounding/guardrails, evaluation.

## Phase 4 — Itinerary optimizer

**Outcome:** draft day-wise plans from saved places.

- Cluster stops by coordinates and trip days.
- Order stops with a nearest-neighbour/TSP-style heuristic.
- Score plans for travel distance, category diversity and day balance.
- Keep existing straight-line distance caveat and route-validation warning.

**Evaluation:** total straight-line distance, balance across days, user edits before/after, invalid-plan rate.

**Skills demonstrated:** geospatial analysis, clustering, optimization heuristics, product-focused ML.

## Phase 5 — Data-quality pipeline

**Outcome:** repeatable report for editorial review.

- Detect near-duplicate names, duplicate coordinates and missing-field clusters.
- Score records by documentation completeness.
- Flag possible tag/category inconsistencies for human review.
- Emit JSON/Markdown reports; never auto-publish changes.

**Evaluation:** duplicate recall, false-positive rate, number of records improved, review time saved.

**Skills demonstrated:** data cleaning, anomaly detection, NLP-assisted labelling, human-in-the-loop workflow.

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
- Run `pytest`, `validate_data.py`, `scripts/verify_data.py` and production read-only QA after each phase.
