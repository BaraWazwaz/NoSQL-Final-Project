# Backend API (FastAPI)

The API between the Next.js frontend and four databases: **Firestore** (everything else), **Redis** (cache), **InfluxDB** (analytics), **ChromaDB** (semantic search and review sentiment).
It runs today on **in-memory mock repositories**, so nobody waits for anybody: Ameer and Khalid replace them one at a time.

## Quick start

Python 3.13+, Poetry 2+, a POSIX shell (Git Bash on Windows).

```bash
cd backend
./scripts/setup.sh    # poetry install, copies .env.example to .env
./scripts/start.sh    # http://127.0.0.1:8000, interactive docs at /docs
./scripts/test.sh     # all tests
./scripts/openapi.sh  # writes openapi.json for a typed frontend client
```

Sample data (Arabic and English) loads on every start while `SEED_ON_START=true`. The same dataset goes into real databases with `./scripts/seed.sh` (it skips if the data is already there).

## Layout

```text
app/
├── main.py            # builds the app: CORS, error handlers, routers, seed on start
├── container.py       # services on top of repositories
├── api/               # routers, roles (deps.py), form fields (forms.py), error handlers
├── services/          # every business rule
├── repositories/
│   ├── abstract.py        # THE CONTRACT: one abstract repository per collection, plus cache, analytics, search
│   ├── mock.py            # in-memory implementations: used by tests and, for now, by the app
│   ├── factory.py         # default_repositories(): which implementations the app runs on
│   └── circuit_breaker.py # circuit breaker around the cache
├── models/            # entities, enums
└── seed/              # data.py (shared sample dataset), loader.py, mock_accounts.py (mock only)
tests/                 # API tests on the mocks; tests/contract/ checks any repository implementation
```

## For Ameer and Khalid: replace a mock

1. Subclass the abstract repository you own in `app/repositories/abstract.py` (the docstrings say exactly what each method must do, including the atomic ones).
2. Add your class to the matching list at the top of `tests/contract/test_repositories.py` and run `./scripts/test.sh tests/contract`. The mock is the reference behaviour.
3. In `default_repositories()` in `app/repositories/factory.py` replace the field, for example `repos.cache = RedisCacheRepository(...)`.

| Owner | Repositories | Notes |
|---|---|---|
| Khalid | accounts, cities, sites, guesthouses, tours, bookings, reviews (Firestore) | `BookingRepository.reserve` and `transition` must be transactions. Embedded documents (city, nearby places, tour sites) are plain fields of the entity |
| Khalid | search (Chroma) | collections for sites and guesthouses; `sentiment(text)` deduces POSITIVE, NEUTRAL or NEGATIVE with embeddings |
| Ameer | cache (Redis) | `get`, `set` with TTL, `delete_prefix` (SCAN, never KEYS) |
| Ameer | analytics (InfluxDB) | events are signed deltas; totals, series, top, distribution, lead times |

When a database is unreachable raise `RepositoryUnavailable("<name>")`: the API answers `503`. The cache is the one exception: it sits behind `CircuitBreakerCache`. After 3 failures in a row the circuit opens and no cache request is sent for `CACHE_RETRY_SECONDS` (10); then one request is let through as a probe, which closes the circuit if it works and reopens it if it fails. Nothing special to do in your cache class: just let the exception out.

## For Yaman: the API

Login is yours. Send the signed-in account's id as `X-Account-Id` on **every** request (only `POST /accounts/visitors`, the sign-up, works without it). Roles: `VISITOR`, `GUIDE`, `DESK`, `ANALYTIC`, `ADMIN` (ADMIN has every DESK and ANALYTIC power).
With the mock repositories these exist from the start: `acc-admin`, `acc-desk`, `acc-analytic`, guides `acc-guide-omar|layla|yousef|hiba`, visitors `acc-visitor-sara|john|mariam|lukas|dina|amir|elena|yara`.

* **Bodies are form fields** (`application/x-www-form-urlencoded` or `multipart/form-data`, not JSON), so /docs shows one box per field. Bilingual texts are two fields (`name_ar`, `name_en`; one is enough), lists are repeated fields (`site_ids=a&site_ids=b`).
* **Who creates what:** visitors sign up themselves; the admin creates every other account (`POST /accounts/guides`, `/desk`, `/analysts`, `/admins`) and manages cities, sites and guesthouses; guides manage their own tours; the desk handles bookings and reviews.

* **Text** is `{ "ar": "...", "en": "..." }` (one may be missing). **Money**: integer ILS. **Dates**: ISO 8601 UTC.
* **Lists** take `limit` (1-100, default 20) and `offset` and return `{items, limit, offset, next_offset}`.
* **Errors** are `{ "error": { "code", "message", "details" } }`: `CAPACITY_EXCEEDED`, `DUPLICATE_BOOKING`, `IDEMPOTENCY_KEY_REUSED`, `BOOKING_EXPIRED`, `INVALID_TRANSITION`, `FORBIDDEN`, `UNAUTHORIZED`, `NOT_FOUND`, `INVALID`, `SERVICE_UNAVAILABLE` (503: a database is down, show "try again").
* **Maps**: places have `location {lat, lng}`; directions: `https://www.google.com/maps/dir/?api=1&destination=<lat>,<lng>`.

| Screen | Call |
|---|---|
| Sites | `GET /sites` with `city=<part of the name>`, `sort=name&lang=ar`; `GET /sites/search?q=`; `GET /sites/{id}` |
| **Site page** | `GET /sites/{id}/page`: site, guides with experience, current tours, latest reviews, rating |
| Guesthouses | `GET /guesthouses` (same filters), `/guesthouses/search?q=`, `/guesthouses/{id}` (rooms, contacts, nearby, rating) |
| Guides | `GET /guides?name=&site_id=`, `GET /guides/{id}` |
| Tours | `GET /tours?name=&site_id=&guide_id=&status=&newest_first=`, `GET /tours/{id}` (`seats_left`) |
| My bookings | `GET /bookings?listing_type=TOUR&listing_type=GUESTHOUSE&status=&name=&min_price=&max_price=&starts_from=&starts_to=&sort=newest\|oldest\|name` |
| Reviews | `GET /reviews?target_type=&target_id=&sentiment=POSITIVE\|NEUTRAL\|NEGATIVE&sort=newest\|oldest\|positive\|negative`, `POST /reviews`, `PATCH`/`DELETE /reviews/{id}` |
| Guide | `POST /tours`, `PUT /tours/{id}`, `GET /bookings?listing_id=<own tour>`, `POST /bookings/{id}/attend`, `POST /tours/{id}/start\|complete\|cancel`, `PATCH /accounts/{id}` (profile, `expertise_site_ids`) |
| Desk | the booking list of every visitor, filtered by `account_id` and `status`; `POST /bookings/{id}/cancel`; `DELETE /reviews/{id}`; `POST /bookings/{id}/attend` for guesthouse arrivals |
| Admin | `/cities` (the only place cities are listed; visitors just filter sites by city name), create, edit and delete cities, sites, guesthouses; a guesthouse's room types and contacts: `POST /guesthouses/{id}/room-types`, `PUT`/`DELETE .../room-types/{room_id}`, `POST .../contacts`, `DELETE .../contacts/{position}`; the account routes above |
| Analytic | `/analytics/top`, `/totals`, `/timeseries`, `/distribution?by=month\|weekday\|season`, `/ratings?target_type=SITE\|GUIDE`, `/lead-times` |

### Booking flow

1. When the form opens create one `Idempotency-Key` (`crypto.randomUUID()`) and keep it.
2. `POST /bookings` with that header. Tour: `{listing_type:"TOUR", listing_id, units}` (people). Guesthouse: `{listing_type:"GUESTHOUSE", listing_id, room_type_id, units (rooms), guests, arrival, departure}`. Same key and body: same booking again (`Idempotent-Replayed: true`). No rooms or seats left in that range: `409 CAPACITY_EXCEEDED`.
3. The booking is `PENDING_PAYMENT` with `expires_at` (20 minutes). Pay button: `POST /bookings/{id}/pay`. Too late: `409 BOOKING_EXPIRED`, book again with a new key.
4. Unbook: `POST /bookings/{id}/cancel`; `refund_amount` follows the policy (paid: full refund until 48 h before the start, then nothing; Desk and tour cancellations: full). Bookings are never edited.
5. Tour day: the guide marks each present visitor (`/attend`, booking becomes `ATTENDED`), starts the tour (`RUNNING`), concludes it (`COMPLETED`), or aborts it (`CANCELLED`, everybody refunded). A visitor can unbook only while the tour is `SCHEDULED`.
6. After attending, the visitor reviews the tour, its guide and its sites (or the guesthouse). The review's sentiment is deduced from its text.

Booking states: team's *Confirmed* is `PENDING_PAYMENT`, *Completed* is `PAID`, *Participated* is `ATTENDED`, *Cancelled* is `CANCELLED`, plus `EXPIRED`. *Requested* exists only in the client.

## Shortcuts to know

* Sentiment: the search repository scores a review from -1 to +1; the server keeps the number to sort by and shows only the label (`POSITIVE` above 0.2, `NEGATIVE` below -0.2, else `NEUTRAL`).
* The mock search is word overlap and the mock sentiment is a small word list: stand-ins for Chroma.
* No background timer: an unpaid booking stops holding its seats after 20 minutes by itself, and its status is switched to `EXPIRED` the next time bookings are read or created.
* Analytics events are written after the booking or review is saved; if InfluxDB is down the call answers 503 although the booking exists.
* After a Redis outage the cache may hold stale pages until their TTL (60-120 s).
* Nothing is persisted with the mocks: a restart forgets everything and reseeds.

## Sample data and its sources

One dataset (`app/seed/data.py`) is loaded through the repositories into the mock and the real databases alike. Only the three staff accounts (admin, desk, analytic) are mock-only: `app/seed/mock_accounts.py`.

* **Cities and sites** are real. Their status was checked against the UNESCO page for the State of Palestine, <https://whc.unesco.org/en/statesparties/ps>: World Heritage properties *Birthplace of Jesus: Church of the Nativity and the Pilgrimage Route* (2012), *Palestine: Land of Olives and Vines, Battir* (2014), *Hebron/Al-Khalil Old Town* (2017, which contains the Ibrahimi Mosque), *Ancient Jericho/Tell es-Sultan* (2023) and *Sebastia* (2026); Tentative List entries *Hisham's Palace/Khirbet al-Mafjar*, *Jabal al-Fureidis/Herodium* and *The Historic City of Nablus*. Sebastia is also described by the Ministry of Tourism and Antiquities at <https://www.travelpalestine.ps/en/Site/59>. `SOURCES` in the data file says which entry rests on which listing.
* The Old City of Jerusalem is on the UNESCO list under Jordan's nomination, not Palestine's. The Palestinian Museum (Birzeit) and the Burqin church have no list entry: their descriptions come from general knowledge and should be checked before a demo.
* Descriptions are written in our own words, and coordinates are approximate.
* **Fictional on purpose:** guesthouses (names, prices, phone numbers and emails), guides, visitors, tours, bookings, reviews and the page-view history. There is no official source for them, and inventing real businesses with contact details would be wrong. All of them use `example` addresses and `555` numbers.
