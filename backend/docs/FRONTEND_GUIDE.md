# Frontend guide (for Yaman)

You do not need to wait for anyone: run the backend with `SEED_ON_START=true` (see `.env.example`) and everything below works on realistic Arabic/English data, in memory.

* **Interactive API docs:** http://127.0.0.1:8000/docs. **Typed client:** `./scripts/openapi.sh` writes `openapi.json`; then in `frontend/` run `npx openapi-typescript ../backend/openapi.json -o src/util/api-types.ts`.
* **Who is signed in:** the frontend owns login. Pick an account and send its id on every request as the header `X-Account-Id`. Seeded ids: `acc-admin`, `acc-desk`, `acc-analytic`, guides `acc-guide-omar|layla|yousef|hiba`, visitors `acc-visitor-sara|john|mariam|lukas|dina|amir|elena|yara`. Call `POST /sessions {account_id}` after sign-in so the session shows up as active.
* **Locale:** every text is `{ "ar": "...", "en": "..." }` (one of them can be missing: fall back to the other). Switch locale on the client with no refetch. Send `preferred_locale` and `languages` with visitor profiles.
* **Errors:** always `{ "error": { "code", "message", "details" } }`. Codes you should handle: `CAPACITY_EXCEEDED` (details.available), `DUPLICATE_BOOKING`, `BOOKING_EXPIRED`, `INVALID_TRANSITION`, `IDEMPOTENCY_KEY_REUSED`, `FORBIDDEN`, `UNAUTHORIZED`, `NOT_FOUND`, `INVALID` (422 validation also uses FastAPI's default shape).
* **Money:** integer ILS. **Dates:** ISO 8601 UTC with `Z`.
* **Pagination:** every list takes `?limit=` (1-100, default 20) and `?offset=` and returns `{items, limit, offset, next_offset}`; keep requesting with `offset=next_offset` until it is null.
* **Maps:** sites and guesthouses have `location {lat, lng}` and nearby places carry theirs too: directions are `https://www.google.com/maps/dir/?api=1&destination=<lat>,<lng>`.
* **Tour status:** `SCHEDULED` (bookable), `RUNNING`, `COMPLETED`, `CANCELLED`; `GET /tours` lists SCHEDULED by default, pass `status=` for the others.
* **Reviews:** send `rating` and `text` only; the backend deduces positive/negative from the text.

## The booking flow

1. Visitor opens the booking form: generate `crypto.randomUUID()` **once for that form** and keep it.
2. `POST /bookings` with header `Idempotency-Key: <that id>`:
   * tour: `{listing_type:"TOUR", listing_id, units}` (units = people)
   * guesthouse: `{listing_type:"GUESTHOUSE", listing_id, room_type_id, units (rooms), guests, arrival, departure}`
   Safe to retry on network errors: same key returns the same booking. The "Requested" state is only your loading spinner.
3. Response is `PENDING_PAYMENT` with `expires_at`: show a 20 minute countdown. Pay button: `POST /bookings/{id}/pay` (simulated). After expiry you get `409 BOOKING_EXPIRED`: send the user back to step 1 with a **new** key.
4. "Unbook": `POST /bookings/{id}/cancel`; the response has `refund_amount`. Bookings cannot be edited: cancel and book again.
5. Guide marks attendance: `POST /bookings/{id}/attend` (list them with `GET /bookings?listing_id=<tour>`). Desk reports guesthouse arrival the same way.
6. Afterwards `GET /bookings/{id}/reviewable` lists what can be reviewed; `POST /reviews`.

## Pages to endpoints

| Page | Call |
|---|---|
| Home / sites list | `GET /sites?city_id`, `GET /cities` |
| **Site page** | `GET /sites/{id}/page` (site, nearby sites and guesthouses, guides, upcoming tours with `seats_left`, top reviews, rating, visit stats, similar sites, and `served_from` showing which database answered). Use this, not `GET /sites/{id}` |
| Tours | `GET /tours?site_id&guide_id`, `GET /tours/{id}` |
| Guesthouses | `GET /guesthouses`, `GET /guesthouses/{id}` (has `contacts`, `room_types`) |
| Guides | `GET /guides?site_id`, `GET /guides/{id}`, `GET /guides/{id}/tours?status=` (SCHEDULED/RUNNING: supervises, COMPLETED: supervised) |
| Search (one tab per kind) | `GET /search/sites?q=`, `/search/tours`, `/search/guesthouses`, `/search/guides`, `/search/reviews` |
| "For you" | `GET /recommendations` (visitor): `matching_sites`, `matching_tours`, `similar_visitors_also_visited` |
| My bookings | `GET /bookings` |
| Guide dashboard | `GET /bookings?listing_id=<tour>` |
| Desk | `POST/PUT/DELETE` on `/sites`, `/tours`, `/guesthouses`, `/cities` (sites and guesthouses take `nearby_site_ids` and `nearby_guesthouse_ids`, chosen by hand); `POST /tours/{id}/cancel` |
| Analytics | `/analytics/top?listing_type=SITE&kind=ATTENDANCE`, `/analytics/distribution?kind=ATTENDANCE&by=month`, `/analytics/ratings?target_type=SITE`, `/analytics/lead-times?listing_type=TOUR`, `/analytics/listings/{type}/{id}/timeseries?kind=VIEW&bucket=week` |
| Status page for the demo | `GET /health` |

CORS allows http://localhost:3000 (change `CORS_ORIGINS`).
