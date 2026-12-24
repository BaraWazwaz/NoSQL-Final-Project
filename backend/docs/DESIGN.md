# Backend design

This is the reference for how the backend works and why. The team's agreed decisions come first, then everything the backend added.

## Architecture

```
 Next.js (Yaman) --HTTP/JSON--> FastAPI routers (app/api)
                                    |
                                 services (app/services)   <- all business rules live here
                                    |
        +---------------+-----------+-----------+------------------+
        | DocumentStore |   Cache   | Analytics |      Search      |   abstract controllers
        |  (Firestore)  |  (Redis)  | (InfluxDB)|    (ChromaDB)    |   app/controllers/*.py
        +---------------+-----------+-----------+------------------+
        memory implementations are the default; teammates register real ones in controllers/registry.py
```

| Database | Role | Source of truth? |
|---|---|---|
| Firestore | accounts, cities, sites, guesthouses, tours, bookings, reviews | **Yes** |
| Redis | cache-aside for site pages and listings, active sessions | No (everything can be recomputed) |
| InfluxDB | listing counters over time (views, bookings, attendance, positive/negative reviews) | No (derived; `rebuild_analytics` restores everything except page views) |
| ChromaDB | one vector collection per kind (sites, tours, guesthouses, guides, reviews, plus visitors for recommendations): semantic search, similar places, recommendations and review sentiment | No (re-indexable) |

**Consistency.** The document store is written first and is the only thing a request can fail on. Cache invalidation, search indexing and analytics events are best effort: a failure is logged and the request still succeeds (`Ctx.invalidate/index/cached`, `AnalyticsService._safe_record`). Reads degrade the same way: with Redis down pages are computed directly; with InfluxDB or Chroma down the site page is served with `stats`/`similar_sites` marked `unavailable` in `served_from`. In CAP terms this is an AP choice for the three derived stores (eventual consistency, always available) and a CP choice where it matters (booking capacity is enforced in one atomic operation in the source of truth).

## Naming changes (booking states)

The team's names mixed "state" and "payment" words ("Completed" meant *paid*, before the tour even happened). The code uses names that each mean one thing:

| Team's name | Code name | Meaning |
|---|---|---|
| Requested | *(not stored)* | Exists only in the client, before the request reaches the backend. |
| Confirmed (pending payment) | `PENDING_PAYMENT` | The backend accepted the request and holds the seats for 20 minutes. Nobody confirms by hand. |
| Completed (payment done) | `PAID` | Payment button pressed (simulated). |
| Cancelled (refunded) | `CANCELLED` | Unbooked by the visitor, the desk, or because the tour was cancelled. `refund_amount` says how much. |
| Participated | `ATTENDED` | Recorded by the guide (tours) or reported by the desk on arrival (guesthouses). |
| *(new)* | `EXPIRED` | Unpaid for 20 minutes; seats released. |

```
 (client: Requested) -> PENDING_PAYMENT --pay--> PAID --attend--> ATTENDED
                           |  \--20 min--> EXPIRED    \--cancel--> CANCELLED
                           \--cancel--> CANCELLED
```
Other renames: `Analytic` account type is the role `ANALYTIC`; `Desk`, `Guide`, `Visitor`, `Admin` are `DESK`, `GUIDE`, `VISITOR`, `ADMIN`.

## Booking rules

* A booking holds **seats** (tour: people) or **rooms** (guesthouse) while `PENDING_PAYMENT` (until `expires_at`), `PAID` or `ATTENDED`.
* One booking can cover several people. A tour holds `capacity` people; a guesthouse room type holds `rooms_total` rooms. The total can never exceed that, even with simultaneous requests: `DocumentStoreController.reserve_booking` is one transaction.
* `Idempotency-Key` header (8-128 chars) is required on `POST /bookings`. Same key and same body returns the original booking (`200`, header `Idempotent-Replayed: true`); same key with a different body is `409 IDEMPOTENCY_KEY_REUSED`.
* An account cannot hold two active bookings on the same listing (and room type) with overlapping time: `409 DUPLICATE_BOOKING`.
* Bookings are immutable. To change one, cancel it (unbook) and book again.
* Unpaid bookings expire after 20 minutes (`PENDING_PAYMENT_TTL_MINUTES`) or at the start time, whichever is first. Expired bookings free their seats immediately (capacity checks ignore them) and a background sweeper marks them `EXPIRED` every 30 s.
* Refunds: unpaid cancellation refunds 0 (nothing was paid). Paid: the visitor gets a full refund until 48 h before the start and nothing after; the desk and system cancellations (including cancelling a whole tour) always refund in full. Nothing can be cancelled after it started.
* Guesthouse: one room type per booking, `arrival` and `departure` are date-times. Price = rooms x nights x nightly price, nights = elapsed days rounded up (minimum 1). `guests` cannot exceed rooms x persons per room. Overlap is by time, so a stay may start the moment another ends.
* Attendance: tour attendance by that tour's guide (or the desk) once the tour started; guesthouse arrival reported by the desk (there is no provider account). Only `PAID` bookings can be attended.
* Reviews: only for `ATTENDED` bookings of the reviewer. A tour booking can review the tour, its guide and each of its sites; a guesthouse booking the guesthouse. One review per booking and target (the review id is `rev_<booking>_<type>_<target>`), editable by the author, deletable by the author or any desk member. The reviewer gives a 1-5 rating and a text (required). **Sentiment is never declared**: `SearchController.sentiment(text)` deduces POSITIVE / NEUTRAL / NEGATIVE from the text with embeddings (again when the text is edited), and that drives the positive/negative review counters. The rating only feeds averages.

## Data model (Firestore collections)

There is no generic metadata object. Fields that carry business meaning are explicit (`created_at` on bookings and reviews, `edited_at` on reviews). Text is `{ar, en}` (at least one). Money is integer ILS. Datetimes are UTC. Request bodies reject unknown fields; stored models ignore them.

| Collection | Notable fields |
|---|---|
| `accounts` | role, name, email, bio, photos[], languages[]; visitor: interests[], preferred_locale; guide: expertise_site_ids[], services[] |
| `cities` | name, region, location |
| `sites` | name, description (also embedded as a vector for semantic search; sites have no categories), location, photos[], **city** (embedded copy), **nearby_sites[]** and **nearby_guesthouses[]** (embedded `{id, name, location}`) |
| `guesthouses` | like sites, plus services[], **contacts[]** `{line_name, contact_method, contact_address}`, room_types[] `{id, name, persons_per_room, rooms_total, price_per_night}` |
| `tours` | title, description, guide_id, site_ids[], starts_at, ends_at, capacity, price_per_person, status (SCHEDULED, RUNNING, COMPLETED, CANCELLED), plus snapshots guide_name and sites[] |
| `bookings` | account_id, listing_type/id, listing_title, room_type_id, units, guests, window_start/end, total_amount, status, idempotency_key, fingerprint, expires_at, paid_at, attended_at, cancelled_at/by, refund_amount |
| `reviews` | booking_id, account_id, target_type/id, rating, text, lang, sentiment (deduced), created_at, edited_at |

**Embedding instead of joins.** The city and the two nearby arrays are embedded in sites and guesthouses, so a site page needs no joins and no graph traversal, which is why no graph database is used. Nearby places are **picked by hand** by the desk (`nearby_site_ids` and `nearby_guesthouse_ids` when saving a site or guesthouse) and are never calculated; `location` is stored so the frontend can offer Google Maps directions (`https://www.google.com/maps/dir/?api=1&destination=<lat>,<lng>`).
The cost of embedding is duplication, so each catalogue class owns its data and keeps the copies right (`app/services/catalog/`):

| Class | Owns | When it changes it also updates |
|---|---|---|
| `CityService` | cities | the embedded city in every site and guesthouse; refuses deletion while any use it |
| `SiteService` | sites | its copy inside other sites' and guesthouses' nearby arrays and in tours' site snapshots; on delete removes it from nearby arrays and from guides' expertise; refuses deletion while a tour uses it |
| `GuestHouseService` | guesthouses | its copy inside nearby arrays; refuses deletion while it has bookings |
| `TourService` | tours, tour statuses | guide/site name snapshots |
| `EmbeddedRefs` | (helper) | turns chosen ids into embedded documents and rewrites/removes copies; copies cannot be queried by id in Firestore, so it scans all sites and guesthouses (dozens) |

"Guides who cover this site" is `expertise_site_ids array-contains <site>` on accounts. A guide's tours (`GET /guides/{id}/tours`) are the tours with that `guide_id`: SCHEDULED/RUNNING are the ones they supervise, COMPLETED the ones they supervised.

## Tour statuses

`SCHEDULED -> RUNNING (starts_at) -> COMPLETED (ends_at)`, or `CANCELLED` (only from SCHEDULED, by the desk, refunding every booking). The API always reports the status for the current time, so it is right between background runs; the sweeper also stores it. Only SCHEDULED tours can be booked or edited.

## Search, recommendations and sentiment

* One vector collection per kind: `SITE` (name + description), `TOUR`, `GUESTHOUSE`, `GUIDE` (name, bio, services), `REVIEW` (text) and `VISITOR` (interests; internal). Each kind has its own endpoint (`/search/sites`, `/search/tours`, `/search/guesthouses`, `/search/guides`, `/search/reviews`); customers cannot mix kinds in one query.
* Recommendations (`GET /recommendations`) use only the vector database: the visitor's interests plus the descriptions of the sites they attended form a taste query over SITE and TOUR (already-visited sites removed), and `similar(VISITOR, me)` finds visitors like them whose `visited` sites become "visitors like you also visited". Attending a tour re-indexes the visitor.
* Review sentiment: see "Booking rules"; if the search database is down a new review is stored as NEUTRAL instead of being refused.

## Pagination

Every list endpoint takes `limit` (1-100, default 20) and `offset` and returns `{items, limit, offset, next_offset}` (`next_offset` is null on the last page). Straight collection reads are paged in the database (`query(..., limit, offset)`); lists that must be filtered or sorted in code (tours, bookings, reviews, ratings, sessions) are sliced after sorting, which is fine at this size. Site-page previews (5 reviews, 10 tours, 10 guides, 3 similar sites) are intentionally fixed and link to the paginated endpoints. Recommendations take only `limit`.

## Analytics

Every event is `(listing_type, listing_id, kind, timestamp, value[, lead_time_hours])`. Listings are TOUR, SITE and GUESTHOUSE. Kinds: `VIEW`, `BOOKING`, `ATTENDANCE`, `REVIEW_POSITIVE`, `REVIEW_NEGATIVE`. `value` is a signed delta, so undoing something writes -1 instead of editing history.

* A tour booking counts as one `BOOKING` for the tour and for each of its sites; a cancel or expiry writes -1.
* Attendance counts **people** (`guests`), dated at the visit start, for the tour/guesthouse and each site. It also carries the booking-to-visit lead time. "Most visited sites" = top by `ATTENDANCE`.
* Views: `GET /sites/{id}/page`, `GET /tours/{id}`, `GET /guesthouses/{id}`. (`GET /sites/{id}` is not a view, so the frontend should use the page endpoint for site pages.)
* Average rating per site/guide comes from the reviews themselves (`/analytics/ratings`), because guides are not listings and an average is not a sum of deltas.
* Peak seasons / busiest days: `/analytics/distribution?kind=ATTENDANCE&by=month|weekday`, in UTC.

## Caching and sessions

Cache-aside, keys under `catalog:` (site pages 60 s, site/guesthouse lists 120 s, tour lists 60 s). Any catalogue or review write drops the whole `catalog:` prefix: coarse on purpose, because correct and simple beats clever at this size. `seats_left` is never cached. Sessions are `session:<id>` with a 30 minute TTL; `POST /sessions` after the frontend signs in, `PUT` as heartbeat.

## Access control

Authentication is done in the frontend (the course does not grade it). The backend trusts the `X-Account-Id` header and looks the account up; its role decides what is allowed. `ADMIN` holds every `DESK` and `ANALYTIC` power. Visitors register themselves; only an `ADMIN` can create other roles. See the router docstrings in `/docs`.

## Decisions I made beyond what the team said

* "Provider" owners of guesthouses are not accounts; the desk manages guesthouses and the `contacts` array says who to call.
* Tours cannot be created in the past, and cannot be rescheduled once they have bookings (cancel and create another).
* `Metadata`, the shared base models and site categories were removed on request; request bodies now carry their strictness (`FORBID_UNKNOWN`) explicitly and shared fields live in plain `...Fields` classes.
* No pagination, only `limit`: a few hundred documents total.
* Price is an integer number of whole ILS; no taxes, currencies or discounts.
