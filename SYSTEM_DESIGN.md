# System design

The design principles and terms used in this project. Each entry says what the idea is, what problem it solves, how it solves it, and where it is in the code. Paths are inside `backend/app/` unless they start with `frontend/`.

## 1. Polyglot persistence

* **Concept:** use several databases, each for the kind of data it is best at.
* **Problem:** one database is a poor fit for everything. Documents, a fast cache, time series and vector search have different needs.
* **How:** Firestore holds the documents, Redis the cache and idempotency keys, InfluxDB the analytics events, ChromaDB the text embeddings for semantic search and review sentiment.
* **Where:** `repositories/firestore/`, `redis_cache.py`, `influx_analytics.py`, `chroma.py`; the choice is made in `repositories/factory.py`.

## 2. Repository pattern and dependency inversion

* **Concept:** the business code talks to an abstract interface, never to a database.
* **Problem:** services tied to a database cannot be tested without it, and a database cannot be replaced without rewriting them.
* **How:** one abstract class per collection (accounts, places, tours, bookings, reviews) plus cache, analytics, search and photos. Each has a real implementation and an in-memory mock. The services receive the repositories and do not know which ones they have.
* **Where:** `repositories/abstract/` (interfaces), `repositories/mock/` (in memory), `services/` (business rules), `repositories/factory.py` (picks real or mock from the settings in `.env`).

## 3. Layered architecture

* **Concept:** separate the layers by responsibility: routes, services, repositories.
* **Problem:** mixing HTTP, rules and storage makes each hard to change.
* **How:** a route only reads the request and checks the role; a service holds the rules (booking, payment, refunds, reviews); a repository only stores and queries.
* **Where:** `api/`, `services/`, `repositories/`; models shared by all layers are in `models/`.

## 4. Contract testing

* **Concept:** one test suite that every implementation of an interface must pass.
* **Problem:** the mock and the real adapters could slowly behave differently, and the API tests (which run on the mock) would then prove nothing.
* **How:** each rule is written once and run against the mock, Firestore (emulator), Redis, InfluxDB and ChromaDB.
* **Where:** `tests/contract/` (`implementations.py` lists what is tested).

## 5. Cache-aside

* **Concept:** the application manages the cache: read it, on a miss read the database and fill it.
* **Problem:** repeated reads of the same page or search hit the database every time.
* **How:** site pages and the ids found by a semantic search are cached for 60 seconds. A write deletes the page it changes. The time is fixed: a hit does not extend it, so stale data is bounded.
* **Where:** `services/context.py` (`cache_aside`, `search_ids`, hit and miss counters), `repositories/redis_cache.py`.

## 6. Circuit breaker and graceful degradation

* **Concept:** after repeated failures stop calling a broken dependency for a while, then try again.
* **Problem:** a down Redis would slow every request with timeouts, though the cache is optional.
* **How:** the cache is wrapped so that after failures it is skipped (open), and after a fixed interval one call is let through (half-open) before it is trusted again. Requests keep working without the cache. For databases that are required, the API answers `503 SERVICE_UNAVAILABLE` instead of a crash.
* **Where:** `repositories/circuit_breaker.py`, `errors.py`, `api/errors.py`.

## 7. Idempotency

* **Concept:** repeating a request has the same effect as sending it once.
* **Problem:** a double click or a retry after a network error would book twice.
* **How:** each booking request carries an `Idempotency-Key`. The service claims `idem:<account>:<key>` in the cache with a time limit, and a second request with the same key is refused with `409 DUPLICATE_REQUEST`. A request that fails releases its key, so it can be retried.
* **Where:** `claim` in `repositories/abstract/cache.py` (implemented in `redis_cache.py` with `SET NX`), used by `services/bookings.py`.

## 8. Optimistic concurrency (atomic updates)

* **Concept:** write only if the document has not changed since it was read, otherwise read again and retry.
* **Problem:** when many visitors book the last seat together, a plain read-then-write sells more seats than exist.
* **How:** `update_atomically(id, edit)` reads the document, applies the edit and writes it only if it is unchanged, with retries. Seats and nights are taken this way.
* **Where:** `repositories/abstract/base.py`, `repositories/firestore/documents.py`, `repositories/mock/store.py`; used by `services/bookings.py`.

## 9. Denormalization with fan-out on write

* **Concept:** copy data into the documents that show it, and update every copy when the original changes.
* **Problem:** a document store has no joins, so a tour page would need many reads to show its guide, sites and photos.
* **How:** documents embed small references (id, name, picture) of what they point to. Each copy records where it is held (`referenced_at`), so an edit rewrites all of the copies.
* **Where:** `services/references.py`, `services/sites.py`, `services/tours.py`; the reference types are in `models/`.

## 10. Lazy expiration

* **Concept:** do expiry work when the data is next read, not with a background timer.
* **Problem:** an unpaid booking must give its seats back after 20 minutes, but a timer is one more thing to run and fail.
* **How:** a booking carries `expires_at`. Seat counts ignore bookings past it, and the next read or booking marks them `EXPIRED`.
* **Where:** `services/bookings.py` (expiry), `repositories/*/bookings.py`.

## 11. Semantic search and vector embeddings

* **Concept:** turn text into vectors so that texts with similar meaning are close, then search by closeness.
* **Problem:** word matching misses "old town" when the place says "historic city", and cannot cross Arabic and English.
* **How:** site and guesthouse descriptions are indexed in ChromaDB. A query is embedded the same way and the nearest places are returned. "For you" uses a visitor's interests as the query.
* **Where:** `repositories/chroma.py`, `services/sites.py`, `services/guesthouses.py`; a word-overlap stand-in is in `repositories/mock/search.py`.

## 12. Sentiment analysis

* **Concept:** score the tone of a text.
* **Problem:** a star rating alone does not show what the comment says, and staff need to filter good from bad reviews.
* **How:** each review text gets a score from -1 to +1, shown as `POSITIVE`, `NEUTRAL` or `NEGATIVE` (cut-offs at 0.2 and -0.2). Analysts and admins see the number, everybody else the label.
* **Where:** `repositories/sentiment.py`, `services/reviews.py`.

## 13. Time-series data

* **Concept:** store events with a timestamp, and answer questions over time.
* **Problem:** "views per month" or "bookings by weekday" over many events is slow and awkward in a document store.
* **How:** every view, booking, attendance and review is an event written to InfluxDB, and the analytics routes aggregate by month, weekday and season.
* **Where:** `repositories/influx_analytics.py`, `services/analytics.py`, `api/analytics.py`.

## 14. Indexing and query design

* **Concept:** shape the queries to what the database indexes well.
* **Problem:** filtering in application code reads far more than needed and gets slower with data.
* **How:** a list filters on one field and sorts on one field inside Firestore, with a composite index for each pair (declared in `firestore.indexes.json`). City search is by the start of a word, using a stored array of prefixes. There is no paging.
* **Where:** `repositories/firestore/`, `repositories/word_prefix.py`, `firestore.indexes.json`.

## 15. Summary and detail representations

* **Concept:** lists return a small summary, details return the whole record.
* **Problem:** sending full documents in lists wastes bandwidth and can leak fields.
* **How:** lists return small `Ref` bodies (enough to draw a card). Details are a separate call, and the page view is counted there.
* **Where:** `models/summaries.py`, `api/`.

## 16. Role-based access control

* **Concept:** what a caller may do depends on the role of the account.
* **Problem:** visitors, guides, the desk, analysts and admins need different powers.
* **How:** the frontend signs in and sends the account id in the `X-Account-Id` header. A dependency loads the account and checks its role per route. The admin has the powers of the desk and the analyst. Authentication is deliberately minimal for this project.
* **Where:** `api/dependencies.py`; the roles are in `models/enums.py`.

## 17. Observability

* **Concept:** be able to see what the system is doing.
* **Problem:** a slow or failing database is hard to find from the outside.
* **How:** the admin System page shows each database's health, its last call and when it happened, and the cache hits and misses. Setting `TRACE_REQUESTS=true` prints every route, service and repository call with its time.
* **Where:** `monitor.py`, `tracing.py`, `api/health.py`, `frontend/app/admin/health/page.tsx`.

## 18. Internationalization

* **Concept:** the same content in more than one language.
* **Problem:** the platform serves Arabic and English readers, and Arabic reads right to left.
* **How:** every text from the API is `{ar, en}`; the frontend shows the chosen language and falls back to the other, and flips the layout for Arabic. Search works in both.
* **Where:** `models/common.py` (`LocalizedText`), `frontend/src/components/providers.tsx` (language).

## 19. Deterministic seeding

* **Concept:** generate demo data with a fixed random seed.
* **Problem:** a demo or a test that changes every run cannot be compared.
* **How:** the sample data is built from a fixed set of facts and a seeded random generator, so every run gives the same data (only the dates move). Databases that already hold it are not filled twice. See [DATA.md](DATA.md).
* **Where:** `seed/`.
