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

Sample data (Arabic and English) loads on every start while `SEED_ON_START=true`.

## Layout

```text
app/
├── main.py            # builds the app; default_repositories() is where real repositories are plugged in
├── container.py       # services on top of repositories
├── api/               # routers: parsing, roles, status codes
├── services/          # every business rule
├── repositories/
│   ├── abstract.py    # THE CONTRACT: one abstract repository per collection, plus cache, analytics, search
│   ├── mock.py        # in-memory implementations: used by tests and, for now, by main.py
│   └── cache_guard.py # circuit breaker around any cache
├── models/            # entities, request bodies, enums
└── seed/              # sample data
tests/                 # API tests on the mocks; tests/contract/ checks any repository implementation
```

## For Ameer and Khalid: replace a mock

1. Subclass the abstract repository you own in `app/repositories/abstract.py` (the docstrings say exactly what each method must do, including the atomic ones).
2. Add your class to the matching list at the top of `tests/contract/test_repositories.py` and run `./scripts/test.sh tests/contract`. The mock is the reference behaviour.
3. In `default_repositories()` in `app/main.py` replace the field, for example `repos.cache = RedisCacheRepository(...)`.

| Owner | Repositories | Notes |
|---|---|---|
| Khalid | accounts, cities, sites, guesthouses, tours, bookings, reviews (Firestore) | `BookingRepository.reserve` and `transition` must be transactions. Embedded documents (city, nearby places, tour sites) are plain fields of the entity |
| Khalid | search (Chroma) | collections for sites and guesthouses; `sentiment(text)` deduces POSITIVE, NEUTRAL or NEGATIVE with embeddings |
| Ameer | cache (Redis) | `get`, `set` with TTL, `delete_prefix` (SCAN, never KEYS) |
| Ameer | analytics (InfluxDB) | events are signed deltas; totals, series, top, distribution, lead times |

When a database is unreachable raise `RepositoryUnavailable("<name>")`: the API answers `503`. The cache is the one exception: it is wrapped in `GuardedCache`, so after a failure the site stops sending cache requests for `CACHE_RETRY_SECONDS`, then probes it again with the next request. Nothing special to do in your cache class: just let the exception out.

## For Yaman: the API

Login is yours. Send the signed-in account's id as `X-Account-Id` on **every** request (only `POST /accounts`, the visitor sign-up, works without it). Roles: `VISITOR`, `GUIDE`, `DESK`, `ANALYTIC`, `ADMIN` (ADMIN has every DESK and ANALYTIC power).
Seeded ids: `acc-admin`, `acc-desk`, `acc-analytic`, guides `acc-guide-omar|layla|yousef|hiba`, visitors `acc-visitor-sara|john|mariam|lukas|dina|amir|elena|yara`.

* **Text** is `{ "ar": "...", "en": "..." }` (one may be missing). **Money**: integer ILS. **Dates**: ISO 8601 UTC.
* **Lists** take `limit` (1-100, default 20) and `offset` and return `{items, limit, offset, next_offset}`.
* **Errors** are `{ "error": { "code", "message", "details" } }`: `CAPACITY_EXCEEDED`, `DUPLICATE_BOOKING`, `IDEMPOTENCY_KEY_REUSED`, `BOOKING_EXPIRED`, `INVALID_TRANSITION`, `FORBIDDEN`, `UNAUTHORIZED`, `NOT_FOUND`, `INVALID`, `SERVICE_UNAVAILABLE` (503: a database is down, show "try again").
* **Maps**: places have `location {lat, lng}`; directions: `https://www.google.com/maps/dir/?api=1&destination=<lat>,<lng>`.

| Screen | Call |
|---|---|
| Sites | `GET /sites` with `city_id`, `sort=name&lang=ar`; `GET /sites/search?q=`; `GET /sites/{id}` |
| **Site page** | `GET /sites/{id}/page`: site, guides with experience, current tours, latest reviews, rating |
| Guesthouses | `GET /guesthouses` (same filters), `/guesthouses/search?q=`, `/guesthouses/{id}` (rooms, nearby, rating) |
| Guides | `GET /guides?name=&site_id=`, `GET /guides/{id}` |
| Tours | `GET /tours?name=&site_id=&guide_id=&status=&newest_first=`, `GET /tours/{id}` (`seats_left`) |
| My bookings | `GET /bookings?listing_type=TOUR&listing_type=GUESTHOUSE&status=&name=&min_price=&max_price=&starts_from=&starts_to=&sort=newest\|oldest\|name` |
| Reviews | `GET /reviews?target_type=&target_id=&sentiment=&sort=newest\|oldest\|positive\|negative`, `POST /reviews`, `PATCH`/`DELETE /reviews/{id}` |
| Guide | `POST /tours`, `PUT /tours/{id}`, `GET /bookings?listing_id=<own tour>`, `POST /bookings/{id}/attend`, `POST /tours/{id}/start\|complete\|cancel`, `PATCH /accounts/{id}` (profile, `expertise_site_ids`) |
| Desk | everything of the visitor's lists, filtered by `account_id` and `status`; `POST /bookings/{id}/cancel`; `DELETE /reviews/{id}`; create, edit, delete cities, sites, guesthouses; `POST /bookings/{id}/attend` for guesthouse arrivals |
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

* The mock search is word overlap and the mock sentiment is a small word list: stand-ins for Chroma.
* Analytics events are written after the booking or review is saved; if InfluxDB is down the call answers 503 although the booking exists.
* After a Redis outage the cache may hold stale pages until their TTL (60-120 s).
* Nothing is persisted with the mocks: a restart forgets everything and reseeds.
