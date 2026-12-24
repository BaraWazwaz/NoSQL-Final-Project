# Team contracts: plug your database in

The backend never talks to a database directly. It talks to four **abstract controllers** (`app/controllers/`). Everything already works with in-memory implementations, so you can build and test your part without waiting for anyone else. Your job is to write one class per controller, register it, and make the contract tests pass.

```
app/controllers/
  document_store.py   DocumentStoreController  <- Khalid (Firestore)
  search.py           SearchController         <- Khalid (ChromaDB + embeddings)
  cache.py            CacheController          <- Ameer  (Redis)
  analytics.py        AnalyticsController      <- Ameer  (InfluxDB)
  registry.py         name -> implementation   <- register here
  memory/             reference implementations (read these first, they are short)
tests/contract/       the tests your implementation must pass
```

## Steps (same for everyone)

1. Create `app/controllers/<yours>.py` (e.g. `redis_cache.py`) with a class that inherits the abstract controller and implements every abstract method. Read the docstrings: they are the contract.
2. Register it in `app/controllers/registry.py`, importing lazily so a missing driver cannot break the others:
   ```python
   CACHE["redis"] = lambda: __import__("app.controllers.redis_cache", fromlist=["x"]).RedisCache()
   ```
3. Add your driver to `backend/pyproject.toml` (`poetry add redis`) and read connection settings from environment variables (see `.env.example`; the values match `containers/.env.example`).
4. Run the contract tests against yours **and** the reference:
   ```bash
   CONTRACT_IMPLS=memory,redis poetry run pytest tests/contract -k cache
   ```
   The same tests run against both; if memory passes and yours fails, yours is wrong.
5. Switch the whole app to it with `.env` (`CACHE=redis`), start the backend, open `/docs` and `/health` (it prints which implementation backs each controller).
6. Load data: `./scripts/seed.sh` (uses whatever `.env` selects; it writes to the document store, search index and analytics).
7. Run the whole API suite with your implementation too: `CACHE=redis poetry run pytest tests` (the API tests use the memory implementations by default; ask me if you want a switch for that).

Do not edit services or routers to suit your database. If a contract is awkward for your database, tell Bara and we change the contract for everyone.

---

## Khalid: Firestore (`DocumentStoreController`) and Chroma (`SearchController`)

**Document store.** Documents are plain dicts that contain their own `"id"`; the collection names are in `docs/DESIGN.md`. Datetimes must come back timezone-aware (Firestore does this). Enums arrive already as plain strings.

* `get / put / delete / query`: `Filter(field, op, value)` maps one-to-one to Firestore `where()`. Dotted fields address embedded maps (`city.id`). Combining filters or `order_by` may need composite indexes: the services mostly use equality filters plus `array-contains(-any)` and sort in Python. Use `limit` and `offset` natively (pagination); without `order_by` the order must be stable between calls (order by document id).
* **`reserve_booking` is the important one.** It must run in a Firestore transaction (read-then-write) following the numbered steps in its docstring. Use `counts_toward_capacity()` and `windows_overlap()` from `app/controllers/document_store.py` on the documents you read. Query inside the transaction by `listing_id` (and `account_id` for the duplicate and idempotency checks), then filter in Python, because Firestore cannot combine several range filters. Raise the errors from `app/errors.py`.
* `transition_booking`: transactional compare-and-set on `status`.
* `expire_due_bookings` and `occupied_units`: queries (`status == PENDING_PAYMENT`, `expires_at <= now`), then update.
* The contract tests use fresh ids per run (`uid`), but point them at a throwaway Firestore project or the emulator (`FIRESTORE_EMULATOR_HOST`). The emulator is the easiest way to test; add it to `containers/` if you want it in compose.

**Search.** One Chroma collection per `SearchKind` (SITE, TOUR, GUESTHOUSE, GUIDE, REVIEW, VISITOR). `index` upserts `{id, kind, text:{ar,en}, metadata}` into the collection of its kind; `search(query, kind, limit)` queries exactly one kind and must work with Arabic and English queries; `similar(kind, id, limit)` returns nearest neighbours of an indexed document in the same kind, excluding itself (the VISITOR kind powers 'visitors like you also visited': its `metadata.visited` is a comma separated list of site ids). Pick a multilingual embedding model and tell Bara which to put in the README. Scores are higher-is-better.

**`sentiment(text)`** deduces POSITIVE / NEUTRAL / NEGATIVE from a review's text with embeddings (for example: embed a few anchor sentences per class in both languages, return the class whose anchors are nearest, NEUTRAL when no class is clearly closer). It must not be keyword based; the contract test only checks obvious cases in both languages. Chroma runs from `containers/` on port 8001.
Your embedding code should live in `app/controllers/` (or a sub-package) and nothing else in the app needs to know about it.

## Ameer: Redis (`CacheController`) and InfluxDB (`AnalyticsController`)

**Cache.** Values are JSON-compatible; serialize with `json`. `ttl_seconds=None` means no expiry. `delete_prefix` and `keys` must use `SCAN`, never `KEYS`. `get_or_set` is already implemented in the base class. Key prefixes used today: `catalog:` (dropped on writes) and `session:` (active sessions, 30 min TTL). The password is in `containers/.env`.

**Analytics.** Model each `AnalyticsEvent` as one point: measurement `listing_event`, tags `listing_type`, `listing_id`, `kind` (plus `city_id` if present), fields `value` (int) and `lead_time_hours` (float, only on attendance), timestamp = `event.timestamp`. Then:

* `totals`: sum of `value` per kind, **all five kinds always present** (0 when empty).
* `timeseries`: `aggregateWindow(every: 1d|1w|1mo, fn: sum)` in UTC, weeks start Monday; empty buckets may be omitted.
* `top`: group by `listing_id`, sum, descending, ignore results <= 0.
* `distribution`: sum grouped by UTC month (1-12), weekday (0 = Monday ... 6) or hour; **every key present**.
* `lead_times`: count, mean, median, min, max of `lead_time_hours` over attendance events.
* Values can be negative (undoing a booking or review): sum them, do not count points.
* Reads must see recent writes (the demo records, then shows). If you batch writes, flush on `record`.

Rebuild: if InfluxDB loses data, `python -m app.seed` is not needed; call `app.seed.loader.rebuild_analytics(container)` to re-derive booking/attendance/review events from Firestore (page views cannot be rebuilt).

---

## Yaman: nothing to implement

See `docs/FRONTEND_GUIDE.md`.
