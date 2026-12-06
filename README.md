# India Explorer

A runnable tourism-directory MVP for travellers and new residents. Browse
State → District → Place, discover typical festival months, filter by interest
and UNESCO designation, and save destinations in your browser.

## Run in Windows Command Prompt

```cmd
cd D:\india-explorer
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8010 --reload
```

For local development and tests, install `requirements-dev.txt` instead.

Open http://127.0.0.1:8010. Port 8010 keeps this separate from the SQL Analyst
application. Keep the terminal open; Ctrl+C stops the server.

## Deploy to Vercel

The project includes `api/index.py` and `vercel.json` for a FastAPI serverless
deployment. Vercel's filesystem is temporary, so the bundled SQLite database is
rebuilt from versioned seed inputs on each new deployment. Browser-local
favorites, profile details and itineraries remain private to the visitor's
device.

Correction submissions are the one server-side write endpoint. Without a
webhook they live only in the current serverless instance and are honestly
labelled as non-durable in the response. For durable review, set
`CORRECTIONS_WEBHOOK_URL` to an authenticated intake endpoint (for example a
GitHub Action or issue form) and `CORRECTIONS_ADMIN_TOKEN` to protect
`GET /api/corrections`. Do not put either secret in the repository.

For a full production system with authenticated editing, provision a hosted
PostgreSQL database and migrate the schema and seed data before enabling write
features. Store its connection string as the Vercel `DATABASE_URL` environment
variable and run migrations from CI or an administrative job, not during a
serverless request.

Install and authenticate the Vercel CLI from Command Prompt:

```cmd
npm install --global vercel
vercel login
```

From this directory, preview first:

```cmd
vercel
```

Then deploy to production:

```cmd
vercel --prod --yes
```

Pull requests deploy a preview automatically through
`.github/workflows/preview.yml`, which needs a repository secret named
`VERCEL_TOKEN`; the URL is commented on the pull request. Pushes never publish
to production on their own.

The CLI will print the public URL. The frontend and API are served by the same
FastAPI deployment, so no CORS configuration is needed.

## What is included

- Search-first homepage with popular categories, trending destinations, skeleton loading states and responsive mobile navigation.
- Light/dark mode, hover-enhanced destination cards, favorites and recently viewed places stored in the browser.
- Server-rendered HTML routes for the homepage, destinations, states, districts, places, festival months and saved-place guidance; JavaScript adds navigation, theme and save interactions without replacing server-rendered route content.
- Home with **Explore** and region directory entry points.
- 28 state pages and 8 union-territory pages, a district directory with 792 districts, and detailed place pages counted at runtime from the source dataset.
- Month-based festival calendar and seasonal place recommendations, with source-backed `Event` markup only for dated occurrences.
- Search and combinable state, month, category, accessibility and UNESCO filters. Spotlight search (Ctrl/⌘+K or `/`) also finds district food notes.
- District food notes, access guidance, official reference links and map links.
- Accessibility status on each place defaults to `unknown` (“Not yet documented”) and is shown as a card badge only when a status has been documented. No wheelchair claims are invented.
- Nearby destinations and itinerary legs use straight-line coordinates (not road distance or journey time).
- Browser-local saved places, empty states and missing-page handling.
- A collapsible traveler profile drawer (name, avatar, interests, saved places, recent history, collections and theme) stored only in the browser.
- A personalised home row built from an explainable content-similarity model over stored descriptions, categories, tags and location fields; each recommendation shows why it was selected.
- A live `/insights` dashboard and `/api/insights` endpoint that aggregate place, district, festival, provenance and documentation-coverage statistics without inferring missing values.
- `Similar places` on every destination page, ranked with the same stored-field model and limited to two places per state for variety.
- A grounded `/search` page and `/api/search` endpoint that retrieve destinations, districts, states, festivals and trails with TF-IDF similarity; clear matches get an extractive answer with directory and official-source citations, while missing details stay unknown.
- Day-by-day trip planner with editable start times and day notes, printable itinerary, WhatsApp sharing and a shareable `plan` link that preserves the chosen days and times: `/saved?places=slug1,slug2&plan=...`.
- `FAQPage` structured data on the festival calendar and About page, explaining recurring dates and straight-line estimates.
- Live current weather and a three-day forecast on each place page, fetched server-side from Open-Meteo, cached for ten minutes, and kept separate from typical best-season guidance.
- Source-checked stay notes on the seven official Odisha Tourism pages that explicitly confirm on-site accommodation; no live availability, prices or invented listings are shown.
- A "Suggest a correction" form on each place page with field validation, honeypot/rate limiting, optional webhook forwarding and a token-protected moderation queue.
- FastAPI, persistent SQLite database, plain HTML/CSS/JavaScript frontend.

## Database

`schema.sql` defines the relational schema. `seed.py` supplies the editorial
pilot. The app creates `data/explorer.sqlite3` at first startup, inserts any
missing records and reapplies the provenance overlays. Restarts preserve data. If the seed data
changes, delete that local file and restart to rebuild it from the current
source data; Vercel uses a versioned `/tmp` database path automatically, so
deployments never inherit an older database. Each API request uses short-lived
database connections with foreign keys enabled.

```text
regions (state or union territory)
  └─ districts
       └─ places ── heritage_sites (official UNESCO property)
            ├─ place_months
            ├─ place_tags ── tags
            └─ place_corrections (moderation queue)
districts ── festival_districts ── festivals
                                  ├─ festival_months
                                  └─ festival_occurrences
```

The region model accommodates all 28 states and 8 union territories. District
boundaries and names need editorial maintenance;
The district directory is imported from `data/india-states-districts.json` and
is displayed as administrative navigation; detailed place content remains
editorial and is intentionally smaller.

Months are rows rather than comma-separated strings: winter seasons spanning
December–January work naturally. Festivals can belong to multiple districts.
Confirmed occurrences have separate start/end dates, source and verification
timestamp, so a lunar festival's typical month is never mistaken for a booking date.
Serial UNESCO properties can include multiple attractions through `heritage_sites`.

## Data and assets

This is an expanding editorial pilot, covering the detailed places derived
from `data/india-states-districts.json`, 295
traditional celebrations and festivals (after removing one duplicate and one
mis-sourced entry), and 792 district directory entries
across all 28 states and 8 union territories. Provenance for the place images
is recorded in `public/assets/places/sources.json`; Andaman and Nicobar Islands,
Arunachal Pradesh, Dadra and Nagar Haveli and Daman and Diu, Delhi, Himachal
Pradesh, Jammu and Kashmir, Ladakh, Lakshadweep, Odisha, Puducherry and Tripura
use official government and tourism photographs, Karnataka uses Wikimedia
Commons, and other states use a mix of Commons and public web sources. Odisha's
147 places are reverified from Odisha Tourism and Incredible India attraction
pages, and its Jagannath Temple state cover is recorded in
`public/assets/states/sources.json`. Lakshadweep's 10 places are reverified from
the Lakshadweep Administration and Incredible India attraction pages, and its
coral-reef state cover is recorded in the same state source file. Tamil Nadu's
120 places are reverified from their exact recorded source pages, mostly Tamil
Nadu Tourism. A further 53 Andaman and Nicobar Islands places passed the same
exact-provenance audit; 7 did not pass and remain unreviewed.
The 147 Odisha, 10 Lakshadweep, 120 Tamil Nadu and 53 Andaman and Nicobar
Islands places are marked `verified` from exact source pages (last checked 27
November 2026); the remaining 3,237 records stay `needs_review` and appear as
source-linked editorial entries, not as independently verified. Review results
are persisted in `data/verified-places.json`. Source-checked stay notes live in
`data/accommodation.json`; only pages whose official source explicitly
confirms a stay option receive those notes. Both overlays are included in the
deployment data-version hash so redeploys cannot serve a stale review snapshot.
23 festival occurrences have confirmed dates, while
the rest of the annual dates remain unpopulated. Seasonal guidance and
coordinates are approximate. Fees and opening times are deliberately not
invented. Add confirmed information with sources before publishing.

The website stores a destination-specific image URL for every place. All 3,568 canonical dataset place cards use locally stored photographs selected for the named destination and category. Region pages use iconic landmark cover photographs representing each state and union territory. Attribution/source records are in `public/assets/places/sources.json`; verify each file's current license and attribution requirements before a public commercial launch. Google Fonts is optional; system-font fallbacks and coloured backgrounds remain usable offline. Dynamic pages and APIs use `no-store` cache headers so count changes appear on the next request; only `/assets/` files are cached immutably and need a version query when replaced.

## APIs

- `GET /api/states`, `/api/states/{slug}`
- `GET /api/union-territories`
- `GET /api/districts?region=karnataka` or `?kind=ut`, `/api/districts/{slug}`
- `GET /api/food` — compact district food-note records for instant search
- `GET /api/weather?lat=20.0&lon=85.0` — India-only Open-Meteo snapshot and three-day forecast
- `GET /api/places?q=&state=&district=&month=&category=&accessibility=&unesco=true`
- `GET /api/places/{slug}`
- `GET /api/recommendations?interests=nature,heritage&saved=slug1,slug2&recent=slug3&limit=6` — explainable content-similarity ranking with per-item reasons
- `GET /api/insights` — live directory aggregates, coverage and provenance breakdowns
- `GET /api/search?q=temples+in+Puri&kind=place&limit=12` — grounded semantic retrieval with citations and an extractive answer
- `GET /api/itinerary/optimize?slugs=amber-fort,jantar-mantar,taj-mahal&days=2` — draft day-wise plan using stored coordinates/categories (straight-line distances only)

## Data quality report

Generate a repeatable editorial review report (JSON + Markdown) without changing data:

```bash
python scripts/data_quality_report.py
```

The report flags near-duplicate names, duplicate coordinates (reviewed vs unreviewed), missing-field clusters, low-completeness records, and possible category/name inconsistencies for human review. Generated files go to `reports/` (gitignored).
- `GET /api/festivals?month=8&district=alappuzha`
- `POST /api/corrections` — validated correction intake; JSON body with `place_slug`, `field`, `value`, optional `reason`, `source_url` and empty `website`
- `GET /api/corrections?status=pending` — moderation queue; requires `CORRECTIONS_ADMIN_TOKEN` as an `X-Admin-Token` header (query `token` also accepted for manual checks)
- `GET /healthz`; interactive API docs at `/docs`
- `GET /sitemap.xml` and `/robots.txt` for crawlable server-rendered pages

Run `python scripts/verify_data.py` to check the region counts, district foreign keys,
place image uniqueness and missing cover images. The bundled administrative
snapshot contains 792 districts across India's 28 states and 8 union
territories (including Meluri district in Nagaland, the state's 17th district,
Kushavati district in Goa, officially notified in Dec 2025,
and Bengaluru South district in Karnataka, renamed from Ramanagara on 23 May 2025),
matching official administrative reorganization data.
That check does not claim that every tourism description, festival date or
image has been independently verified; those require editorial review against
the linked official sources.

## Checks

```cmd
python validate_data.py
python scripts/verify_data.py
python -m pytest -q
python -m compileall -q app.py seed.py tests scripts
```

Tests cover navigation data, composable filters, festival date honesty, Event and
FAQ structured data, food-note search data, accessibility defaults, straight-line
wording, source-checked stay notes, weather validation and caching, correction
intake and moderation, invalid inputs, missing records, persistent seeding and
foreign-key constraints.

## Scope

No credentials, paid service or Node build is needed. The app serves
server-rendered pages with canonical URLs and a sitemap, and JavaScript enhances
navigation without replacing that content. The traveler profile is a
convenience layer over `localStorage`, not an account: there is no server-side
user record, and clearing browser data removes it. Content editing is currently through SQL
and seed data plus the reviewed correction intake; an authenticated editorial
interface, full India coverage, accounts, road routing, live room availability
and prices are future work. SQLite is appropriate for this
local read-heavy pilot; PostgreSQL migration can follow when deployment and
editorial concurrency require it.
