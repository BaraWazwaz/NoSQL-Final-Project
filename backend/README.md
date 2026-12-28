# Backend API (FastAPI)

The API between the Next.js frontend and four databases: **Firestore** (everything else), **Redis** (cache), **InfluxDB** (analytics), **ChromaDB** (semantic search and review sentiment).
Each database is used while its connection is set in `.env`; the others run on **in-memory mock repositories**, so the API starts and the tests run with no database at all.

## Quick start

Python 3.13+, Poetry 2+, a POSIX shell (Git Bash on Windows).

```bash
cd backend
./scripts/setup.sh    # poetry install, copies .env.example to .env
./scripts/start.sh    # http://127.0.0.1:8000, interactive docs at /docs
./scripts/dev.sh      # the same, restarting when a file changes
./scripts/test.sh     # all tests
./scripts/seed.sh     # sample data into the databases; asks about Firestore (-y / -n)
```

Each real repository is used while its connection is set in `backend/.env`: Redis (`REDIS_URL`), InfluxDB (`INFLUXDB_URL`), ChromaDB (`CHROMA_HOST`) and Firestore (`FIRESTORE_PROJECT_ID`); remove a line to use the in-memory version. Start the containers with `containers/scripts/setup.sh`. The scripts load `.env` themselves.

Set `TRACE_REQUESTS=true` in `backend/.env` to print the journey of every request: the route, each service method and each repository method it goes through, and how long they took (`app/tracing.py`; classes are marked with `@traced`).

## Configuration

`setup.sh` copies `.env.example` to `.env` (git-ignored); the scripts load it. Remove a connection line to use the in-memory version of that database.

| Variable | Meaning |
|---|---|
| `FIRESTORE_PROJECT_ID`, `GOOGLE_APPLICATION_CREDENTIALS` | the Firebase project and its service account key (`./firebase-service-account.json`, git-ignored) |
| `REDIS_URL` | the cache and idempotency keys |
| `INFLUXDB_URL`, `INFLUXDB_TOKEN`, `INFLUXDB_ORG`, `INFLUXDB_BUCKET` | the analytics |
| `CHROMA_HOST`, `CHROMA_PORT` | semantic search; on first start it downloads two models |
| `SEED_ON_START` | load the sample data on every start (the mocks forget everything on restart). Never done when `FIRESTORE_PROJECT_ID` is set |
| `PENDING_PAYMENT_TTL_MINUTES`, `FULL_REFUND_HOURS_BEFORE_START`, `CACHE_RETRY_SECONDS` | business rules and the cache circuit |
| `TRACE_REQUESTS` | print the journey of every request |
| `CORS_ORIGINS` | the frontend's address |

## Sample data

Arabic and English, with ten drawn pictures (stored as photos and used in the galleries) and about 80,000 analytics events, so InfluxDB has something to chew on. The server loads it on start only on the mocks. `./scripts/seed.sh` always fills InfluxDB and ChromaDB and asks whether Firestore (cloud, shared) gets the documents too (`-y` yes, `-n` no, no question asked); without Firestore the documents only live in memory for that run. A Firestore that already holds the sample sites is not written again, and an InfluxDB that already holds events is not given them twice. Sources are listed [at the end](#sample-data-and-its-sources).

## Layout

```text
app/
├── main.py            # builds the app: CORS, error handlers, routers, seed on start
├── app_services.py    # all services on top of the repositories
├── tracing.py         # TRACE_REQUESTS: the optional log of a request's journey
├── api/               # routers, roles (dependencies.py), form fields (forms.py), error handlers
├── services/          # every business rule
├── repositories/
│   ├── abstract/          # THE CONTRACT: one abstract repository per collection, plus cache, analytics, search, photos
│   ├── mock/              # in-memory implementations: used by tests and when a connection is not set
│   ├── firestore/         # Firestore: accounts, sites, guesthouses, tours, bookings, reviews, photos
│   ├── chroma.py          # ChromaDB over plain HTTP: semantic search, recommendations
│   ├── sentiment.py       # review sentiment: a small pretrained model, used by chroma.py
│   ├── redis_cache.py     # Redis: the cache
│   ├── influx_analytics.py # InfluxDB over plain HTTP: the analytics
│   ├── factory.py         # default_repositories(): which implementations the app runs on
│   └── circuit_breaker.py # circuit breaker around the cache
├── models/            # entities, enums
└── seed/              # sample_data.py (the dataset), loader.py (seed()), images (the pictures) and places, people, bookings and reviews (one step each), default_staff_accounts.py (mock only)
tests/                 # api/ (the routes on the mocks), adapters/ (Redis and InfluxDB), contract/ (every repository implementation against the mock)
```

## Data model

Documents embed small copies of each other (`SiteRef`, `VisitorRef`, `GuideRef`, `NearbyRef`, `ListingRef`: id, name and a mini-photo), so a page needs no second read. Every document that others copy has `referenced_at` (internal: never in a response or a plain `model_dump`; real repositories store it with `to_document(model)`), the paths (`tours/tour_1`) of the documents that hold a copy. After an edit `services/references.py` rewrites every copy; a delete removes them.

* **Accounts** have one shape per `role`: `Visitor` (bio, pfp, interests), `Guide` (bio, pfp, `expertise`: sites), and `Desk`, `Analyst`, `Admin` (name and email only).
* **GuestHouse** holds its `rooms`; a room lists `available_dates`: its free nights packed into inclusive ranges `[{start, end}]` (a month of free nights is one range). Reserving takes the nights, cancelling or expiring gives them back. A **Tour** holds `participants`: one seat is one booking.
* **Booking** is one seat or one room (`visitor`, `listing`, `total_invoice_ils`). A group books several times. An `Idempotency-Key` is kept in the cache: a repeat answers `409 DUPLICATE_REQUEST`.
* Privacy: only a tour's guide and the staff see `participants`; guide emails are not in public guide pages.
* A **Review** has `commentor`, `sentiment` (label) and `sentiment_score`, which only analysts and admins receive.
* `city` is plain text (`Bethlehem / بيت لحم`, so a filter in either language finds it). Photos are `PhotoMeta` (url, caption, width, height); `POST /photos` stores a file and returns one.

## Repositories

Services only know the abstract repositories in `app/repositories/abstract/`; the docstrings there are the contract, including which methods are atomic. The in-memory implementation is the reference behaviour. To add or replace an implementation:

1. Subclass the abstract repository.
2. Add your class to the matching list in `tests/contract/implementations.py` and run `./scripts/test.sh tests/contract`.
3. Choose it in `default_repositories()` in `app/repositories/factory.py`, for example `repos.cache = RedisCacheRepository(...)`.

| Repositories | Contract notes |
|---|---|
| accounts, sites, guesthouses, tours (Firestore) | `take_dates`, `release_dates`, `add_participant` and `remove_participant` are atomic checks. `add_reference` appends to `referenced_at`. Accounts are stored with their `role`; `account_adapter` rebuilds the right class |
| bookings, reviews (Firestore) | `BookingRepository.transition` is atomic |
| every Firestore collection | `update_atomically(id, edit)`: read, edit and write one document in one step. Services use it, never `get` + `insert_or_replace`, for documents that others change too |
| photos (Firestore) | `store_photo(filename, bytes, owner_id)` returns a `PhotoMeta`, `load_photo(filename)` the bytes, `photo_owner(filename)` the uploader, `delete_photo(filename)`; the API serves them at `/media/{filename}` |
| search (Chroma) | collections for sites and guesthouses; `sentiment(text)` returns -1 to +1 from a pretrained model |
| cache (Redis) | `get`, `set` with TTL, `delete` (one key), `claim` (SET NX EX): `redis_cache.py` |
| analytics (InfluxDB) | events are signed deltas; totals, series, top, distribution, lead times: `influx_analytics.py` (plain HTTP, no client package) |

When a database is unreachable raise `RepositoryUnavailable("<name>")`: the API answers `503`. The cache is the exception: it sits behind `CircuitBreakerCache`. After 3 failures in a row the circuit opens and no cache request is sent for `CACHE_RETRY_SECONDS` (10); then one request probes it. Just let the exception out of your cache class. While the cache is down the idempotency check is skipped.

### Monitoring

`@traced` classes note every call to a real database in `app/monitor.py` (memory only). `GET /health/monitor` (admin) returns the cache's hits and misses and the last call to each database; the frontend shows them on the admin System page next to the `/health/...` checks.

### Firestore

Set `FIRESTORE_PROJECT_ID` in `.env` and save the service account key as `backend/firebase-service-account.json` (git-ignored). Leave the id empty to stay on the mocks. A new database has no staff: create the first admin by hand, a document in `accounts` with `id` (the same as the document id), `role: "ADMIN"`, `name: {en: "..."}` and `email`.

The contract tests also run on Firestore when `FIRESTORE_EMULATOR_HOST` is set. Start the emulator with `npx firebase-tools emulators:start --only firestore --project demo-test` (Java 21+), then `FIRESTORE_EMULATOR_HOST=localhost:8080 ./scripts/test.sh tests/contract`.

The atomic methods write only if the document has not changed since it was read, and try again if it has. Transactions were tried first: on the emulator, 20 visitors after 5 seats blocked each other and nobody got one.
Edits go through the same check: use `update_atomically(id, edit)`, not `get` + `insert_or_replace`, for a document that others change too (tours, guesthouses, accounts, and every holder of a copy), or a seat or night booked at that moment is lost.

Uploaded photos are in the `photos` collection, in parts of up to 1 MB (Firestore's limit per document is 1 MiB). Firebase Storage would be the usual place, but it needs a billing account (Blaze plan); to move there, write another `PhotoRepository` whose `store_photo` returns the storage url.

Queries are simple: filtering and sorting happen inside Firestore, one filter at a time plus one sort (tours and bookings by start, reviews by `created_at`). Each such pair needs a composite index; `firestore.indexes.json` lists them (deploy with `scripts/indexes.sh`). City search uses a `city_prefixes` array stored with every site and guesthouse. Lists are not paginated.

### ChromaDB

Start the containers and set `CHROMA_HOST=localhost` in `.env`; leave it empty to stay on the mock. The first start downloads two models: embeddings (about 240 MB, to `~/.cache/fastembed`) and sentiment (about 140 MB, to `~/.cache/huggingface`).

Each site and guesthouse is one vector made from its Arabic and English name, description, city and services. A search ranks places by meaning, plus a bonus (`WORD_BONUS`) for words of the question that the place really contains, so names and cities are found too. A recommendation is a semantic search for the visitor's interests ("hiking, nature"), so it works in both languages and follows profile edits at once. Places less similar than `MIN_SIMILARITY` (0.2) are left out. Places are indexed when they are saved: `./scripts/seed.sh` indexes everything again, for places stored while the mock was in use or after `index_text` changed.

Review sentiment comes from `multilingual-sentiment-analysis`, a small DistilBERT. On 50 reviews written for this project it got 42 labels right; it misses some dialect ("ما عجبني المكان" counts as positive).

To run the search contract test on a real server: `CHROMA_TEST_PORT=8001 ./scripts/test.sh tests/contract`.

## API reference

Login is done by the frontend. Send the signed-in account's id as `X-Account-Id` on every request (only `POST /accounts/visitors` works without it). Roles: `VISITOR`, `GUIDE`, `DESK`, `ANALYST`, `ADMIN` (ADMIN has every DESK and ANALYST power).
With the mock repositories these exist from the start: `acc-admin`, `acc-desk`, `acc-analyst`, guides `acc-guide-omar|layla|yousef|hiba`, visitors `acc-visitor-sara|john|mariam|lukas|dina|amir|elena|yara`.

* **Bodies are form fields** (not JSON), so /docs shows one box per field. Bilingual text is two fields (`name_ar`, `name_en`; one is enough), lists are repeated fields (`site_ids=a&site_ids=b`). Formats are checked: emails, phone numbers, URLs, coordinates, lengths. A bad field answers `422 INVALID` naming it.
* **Text** is `{ "ar", "en" }`. **Money**: integer ILS. **Dates**: ISO 8601 UTC.
* **Lists** are plain arrays with everything that matches: no pagination. Each item is a small **Ref** body (just enough for a card); open the full thing by its id. Sites, guesthouses, search and recommendations answer `{id, name, city, photo}`, guides `{id, name, pfp}`, `GET /accounts` `{id, name, role, pfp}`, tours `{id, title, photo, guide, starts_at, ends_at, price_per_person, seats_left, status}`, bookings `{id, status, visitor, listing, window_start, window_end, total_invoice_ils, expires_at}`. Reviews are already small and stay whole. Search returns the 20 best, `/analytics/top-listings` takes `limit`.
* **Errors** are `{ "error": { "code", "message", "details" } }`: `CAPACITY_EXCEEDED`, `DUPLICATE_BOOKING`, `DUPLICATE_REQUEST`, `BOOKING_EXPIRED`, `INVALID_TRANSITION`, `FORBIDDEN`, `UNAUTHORIZED`, `NOT_FOUND`, `INVALID`, `SERVICE_UNAVAILABLE` (a database is down).
* **Maps**: places have `location {lat, lng}`; directions: `https://www.google.com/maps/dir/?api=1&destination=<lat>,<lng>`.

| Screen | Call |
|---|---|
| For you | `GET /sites/recommended`, `GET /guesthouses/recommended`: best match with the signed-in visitor's `interests` first (`PATCH /accounts/{id}` changes them). Empty when the profile has no interests or nothing fits; `403` for other roles |
| Sites | `GET /sites?city=` (the start of a word of the city), `/sites/search?q=`, `/sites/{id}`, `/sites/{id}/details` (site, guides, upcoming tours, 5 newest reviews, rating) |
| Guesthouses | `GET /guesthouses` (same filters), `/search?q=`, `/{id}` (the guesthouse as stored, for forms; no view counted), `/{id}/details` (rooms with free nights, contacts, nearby, rating; counts a view). There are no room routes for visitors: rooms are read inside the guesthouse |
| Guides, tours | `GET /guides?site_id=`, `GET /tours?` `site_id=` or `status=` (not both), `from_date=` and `to_date=` bound the start; soonest first, `GET /tours/{id}/details` (seats taken and left and whether *you* hold one; never who else does; counts a view), `GET /tours/{id}/participants` and `GET /tours/{id}` (the stored tour; its guide, desk and admin only) |
| My bookings | `GET /bookings/mine` (a visitor's own, soonest first). Desk: `GET /bookings` with one of `visitor_id=`, `listing_id=`, `status=`, optionally `from_date=` and `to_date=` (the start); a tour's bookings: `GET /tours/{id}/bookings` (its guide, desk) |
| Reviews | `GET /reviews` (newest first; one of `target_id`, `target_type`, `sentiment`; `from_date`, `to_date`), `POST /reviews`, `PATCH`/`DELETE /reviews/{id}` |
| Guide | `POST /tours`, `PUT /tours/{id}`, `GET /tours/{id}/bookings`, `POST /bookings/{id}/attend`, `POST /tours/{id}/start\|complete\|cancel`, `PATCH /accounts/{id}` |
| Desk | all bookings (`visitor_id`, `status`), `POST /bookings/{id}/cancel`, `DELETE /reviews/{id}`, `POST /bookings/{id}/attend` for guesthouse arrivals |
| Admin | create accounts (`POST /accounts/guides\|desk\|analysts\|admins`); sites and guesthouses: `POST`, `PUT`, `DELETE`; rooms `POST /guesthouses/{id}/rooms`, `PUT`/`DELETE .../rooms/{room_id}`; contacts `POST .../contacts`, `DELETE .../contacts/{position}` |
| Admin health | `GET /health/firestore`, `/redis`, `/influxdb`, `/chromadb`: `{database, status: UP or DOWN, detail}`; a database that does not answer is `DOWN` with 200, not an error. Mocks answer `UP` ("in-memory mock"). `GET /health/monitor`: the cache's `hits`, `misses` and circuit `state`, and the last call to each database with its time (kept in memory by `@traced`, see `app/monitor.py`; no database is called; the health routes' own calls are left out) |
| Analyst | `/analytics/top-listings` (`[{listing: {id, type, title, photo}, kind, count}]`), `/listings/{type}/{id}/totals`, `/listing-types/{type}/totals`, `/timeseries`, `/activity-by-month`, `/activity-by-weekday`, `/activity-by-season`, `/top-rated?target_type=` (`[{target: {id, type, title, photo}, review_count, average_rating}]`), `/lead-times` |
| Photos | `POST /photos` (file field `file`, jpg/png/webp, 5 MB) returns `{url, ...}`; send the url in a form's `photo_urls`. `GET /media/{filename}` serves it without an account (everybody sees every photo); `PUT /media/{filename}` (same type, same url) and `DELETE /media/{filename}` are for the uploader, desk and admin only. The photo is kept in Firestore as documents `<filename>.0`, `.1`, ... of up to 1 MB in the `photos` collection; the first one also holds the uploader (`owner_id`), `size` and `created_at`. The `PhotoMeta` (url, caption, width, height) lives in the site, guesthouse, tour or account that uses it, not with the file. so prefix it with the API's address in `<img src>`. The mock stores files in `backend/media/` (git-ignored) |

### Booking flow

1. Create one `Idempotency-Key` (`crypto.randomUUID()`) per booking attempt. Create it **once** when the user starts a booking, keep it unchanged while the request is in flight and for every retry (timeout, dropped connection, double click) until a response arrives, and create a new one only for a new booking attempt. Never generate it inside the send function: a new key per send makes a retry a second booking, and it is the same key that lets the server recognise the retry (`409 DUPLICATE_REQUEST` means the first request already went through).
2. Tour: `POST /tours/{id}/bookings`. Guesthouse: `POST /guesthouses/{id}/rooms/{room_id}/bookings?arrival=&departure=` (date and hour; the nights from arrival up to the day before departure). The same key again: `409 DUPLICATE_REQUEST`. Seat or nights taken: `409 CAPACITY_EXCEEDED`.
3. The booking is `PENDING_PAYMENT` and holds the seat or nights for 20 minutes (`expires_at`). Pay button: `POST /bookings/{id}/pay`. Too late: `409 BOOKING_EXPIRED`.
4. Unbook: `POST /bookings/{id}/cancel`; `refund_amount`: paid and at least 48 h before the start, full; later, nothing; Desk and tour cancellations, full. Bookings are never edited.
5. Tour day: the guide marks each present visitor (`/attend`, `ATTENDED`), starts the tour (`RUNNING`), concludes it (`COMPLETED`) or aborts it (`CANCELLED`, everybody refunded). A visitor can unbook only while the tour is `SCHEDULED`.
6. After attending, the visitor reviews the tour, its guide and its sites (or the guesthouse).

Booking states: team's *Confirmed* is `PENDING_PAYMENT`, *Completed* is `PAID`, *Participated* is `ATTENDED`, *Cancelled* is `CANCELLED`, plus `EXPIRED`. *Requested* exists only in the client.

## Known limitations

* Sentiment: the search repository scores a review from -1 to +1; analysts and admins get the number, everybody else only the label (`POSITIVE` above 0.2, `NEGATIVE` below -0.2, else `NEUTRAL`).
* Without `CHROMA_HOST` the search is word overlap and the sentiment a small word list: stand-ins for Chroma.
* Two edits of the same place, guide or tour at the same moment can leave a copy with the older name until the next edit.
* An admin who replaces a room's dates in the instant between a booking taking its nights and being saved frees those nights again.
* No background timer: an unpaid booking stops holding its seats after 20 minutes by itself, and its status is switched to `EXPIRED` the next time bookings are read or created.
* Analytics events are written after the booking or review is saved; if InfluxDB is down the call answers 503 although the booking exists.
* The cache is cache-aside: a service asks the cache, on a miss reads the real database and stores the answer. Two things are cached for 60 s: site pages, and the ids a semantic search finds (`/sites/search`, `/guesthouses/search`, and so "For you"; the same words in any case count as the same question). A write deletes the page key of the site it touches; a change to a site's guides or nearby places shows after the 60 s, and so does a new or edited place in a search.
* Nothing is persisted with the mocks: a restart forgets everything and reseeds.

## Sample data and its sources

One dataset (`app/seed/sample_data.py`) is loaded through the repositories into the mock and the real databases alike. Only the three staff accounts (admin, desk, analyst) are mock-only: `app/seed/default_staff_accounts.py`.

* **Sites** are real. Their status was checked against the UNESCO page for the State of Palestine, <https://whc.unesco.org/en/statesparties/ps>: World Heritage properties *Birthplace of Jesus: Church of the Nativity and the Pilgrimage Route* (2012), *Palestine: Land of Olives and Vines, Battir* (2014), *Hebron/Al-Khalil Old Town* (2017, which contains the Ibrahimi Mosque), *Ancient Jericho/Tell es-Sultan* (2023) and *Sebastia* (2026); Tentative List entries *Hisham's Palace/Khirbet al-Mafjar*, *Jabal al-Fureidis/Herodium* and *The Historic City of Nablus*. Sebastia is also described by the Ministry of Tourism and Antiquities at <https://www.travelpalestine.ps/en/Site/59>. `SOURCES` in the data file says which entry rests on which listing.
* The Old City of Jerusalem is on the UNESCO list under Jordan's nomination, not Palestine's. The Palestinian Museum (Birzeit) and the Burqin church have no list entry: their descriptions come from general knowledge and should be checked before a demo.
* Descriptions are written in our own words, and coordinates are approximate.
* **Fictional on purpose:** guesthouses (names, prices, phone numbers and emails), guides, visitors, tours, bookings, reviews and the page-view history. There is no official source for them, and inventing real businesses with contact details would be wrong. All of them use `example` addresses and `555` numbers.

## Testing

```bash
./scripts/test.sh                    # all tests; the ones that need Redis, InfluxDB, ChromaDB or Firestore are skipped when it is not running
./scripts/test.sh tests/contract     # every repository implementation against the mock
```

`tests/api` drives the routes on the mocks, `tests/adapters` talks to Redis and InfluxDB, `tests/contract` runs each repository contract on every implementation. Set `FIRESTORE_EMULATOR_HOST` to include Firestore (see [Firestore](#firestore)) and `CHROMA_TEST_PORT` for ChromaDB. The test that needs the real sentiment model needs those models downloaded.
