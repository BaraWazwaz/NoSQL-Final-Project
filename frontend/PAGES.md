# Pages the frontend needs

The pages of the app, per role, and the backend calls behind each one. Details of each call (fields, errors, rules) are in `backend/README.md`; try them in `/docs` (http://localhost:8000/docs, press **Authorize** and type an account id).

## Rules for every page

* **Login is done in the frontend.** The app keeps the signed-in account's `id` and send it as the `X-Account-Id` header on every request (only visitor sign-up works without it). Read the role from `GET /accounts/me` and show only that role's pages. A `403 FORBIDDEN` or `401 UNAUTHORIZED` means the page is not for this account.
* **Two languages, Arabic and English**, switchable at any time (Arabic is right to left). Every text from the API is `{ "ar", "en" }`: show the chosen one and fall back to the other if it is empty. Forms send `name_ar` / `name_en` (one is enough).
* **Lists are plain arrays of small Ref bodies.** There is no paging: show what comes back. A Ref has just enough to draw a card (sites and guesthouses: `id, name, city, photo`; guides `id, name, pfp`; accounts `id, name, role, pfp`; tours `id, title, photo, guide, starts_at, ends_at, price_per_person, seats_left, status`; bookings `id, status, visitor, listing, window_start, window_end, total_invoice_ils, expires_at`). Anything else (refund, timestamps) comes from the one-booking call.; open the full page by `id`. Filters are few on purpose (see each page).
* **Errors** arrive as `{ "error": { "code", "message", "details" } }`. Show `message`; `INVALID` (422) names the bad field in `details`; `SERVICE_UNAVAILABLE` (503) means a database is down, offer "try again".
* **Money** is whole ILS. **Dates** are ISO 8601 UTC: show them in the visitor's local time.
* **Photos**: upload with `POST /photos` (form field `file`), then send the returned `url` in the form's `photo_urls` / `pfp_url`. Show an image with `<img src="<API address><url>">`: `GET /media/{filename}` needs no account id. Only the uploader, desk and admin may replace (`PUT /media/{filename}`) or delete (`DELETE /media/{filename}`) a photo; replacing keeps the same url.
* **Maps**: places have `location {lat, lng}`; link to `https://www.google.com/maps/dir/?api=1&destination=<lat>,<lng>`.
* Pages that a role cannot open should not appear in its menu.

## Everyone (before and after login)

| Page | What it shows | Calls |
|---|---|---|
| Sign in | A box for the account id (the team's login is trivial). Check it with `/accounts/me`, keep it, go to the role's home | `GET /accounts/me` |
| Visitor sign-up | Name (Arabic or English), email, optional bio, photo and interests (words such as "history") | `POST /accounts/visitors` returns the account with its `id` |
| My profile | Shows and edits name, bio, photo; visitors also edit `interests` (they drive "For you"); guides edit `expertise_site_ids` | `GET /accounts/me`, `PATCH /accounts/{id}` |
| Language switch | In the header of every page | none |

## Visitor

| Page | What it shows | Calls |
|---|---|---|
| Home / For you | A search box with two buttons, **Search sites** and **Search guesthouses** (each opens that list with the words as its search). Sites and guesthouses closest to the visitor's interests. Empty when there are no interests: send them to My profile | `GET /sites/recommended`, `GET /guesthouses/recommended` |
| Sites | Cards of every site, a **city** box (matches the start of any word, Arabic or English) and a search box (meaning-based, returns the 20 best) | `GET /sites?city=`, `GET /sites/search?q=` |
| Site page | Name, photos, description, map, nearby sites and guesthouses, the guides who know it, upcoming tours (Book buttons), the newest reviews and the average rating. One call fills all of it and counts one view | `GET /sites/{id}/details` |
| Guesthouses | Same as Sites, for guesthouses | `GET /guesthouses?city=`, `GET /guesthouses/search?q=` |
| Guesthouse page | (open with `/details`, like a site) Photos, description, map, services, contact lines, rating, and the rooms with their free nights (`available_dates` is a list of inclusive `{start, end}` ranges; a night is bookable when it falls inside one); a date picker and a Book button per room | `GET /guesthouses/{id}/details` (rooms, contacts and rating are inside; counts one view). `GET /guesthouses/{id}` is the plain record for edit forms and counts nothing |
| Tours | Upcoming tours, soonest first. Filter by site **or** status (one at a time; both together is a 422) and by a date range. Every card carries its `guide`, so "tours of this guide" is a filter in the browser | `GET /tours`, `GET /tours?site_id=`, `?status=`, `?from_date=&to_date=` |
| Tour page | Title, description, sites visited, guide (link), start and end, price, **seats left**, "you are booked" badge (`booked`), Book button, reviews. Other visitors are never named | `GET /tours/{id}/details`, `GET /reviews?target_id=<tour id>` |
| Guide profile | Bio, photo, the sites they know, their tours and their reviews | `GET /guides/{id}`, `GET /tours` (keep the ones whose `guide.id` matches), `GET /reviews?target_id=<guide id>` |
| Guides | Cards, optional "knows this site" filter | `GET /guides?site_id=` |
| Book | See *Booking flow* below | `POST /tours/{id}/bookings` or `POST /guesthouses/{id}/rooms/{room_id}/bookings` |
| My bookings | Own bookings, soonest first, each with its status and the buttons its status allows (Pay, Cancel). Filter on the page if needed | `GET /bookings/mine`, `GET /bookings/{id}` |
| Pay | A Pay button on an unpaid booking. Payment is only simulated. Show the 20-minute countdown (`expires_at`) | `POST /bookings/{id}/pay` |
| Cancel | Confirm dialog that says the refund first (`refund_amount` comes back after cancelling; full up to 48 hours before the start, none after) | `POST /bookings/{id}/cancel` |
| Write a review | Only for an `ATTENDED` booking: rating 1 to 5 and text, once per booking per target (tour, guide, site or guesthouse). Edit and delete own reviews | `POST /reviews`, `PATCH /reviews/{id}`, `DELETE /reviews/{id}` |

### Booking flow

1. Make one `Idempotency-Key` (`crypto.randomUUID()`) per booking attempt. Create it **once** when the user starts a booking, keep it unchanged while the request is in flight and for every retry (timeout, dropped connection, double click) until a response arrives, and create a new one only for a new booking attempt. Never generate it inside the send function: a new key per send makes a retry a second booking, and it is the same key that lets the server recognise the retry (`409 DUPLICATE_REQUEST` means the first request already went through).
2. A tour is `POST /tours/{id}/bookings`; a guesthouse stay is `POST /guesthouses/{id}/rooms/{room_id}/bookings?arrival=&departure=` (query string, date and hour; the nights from arrival up to the day before departure). Add the header `Idempotency-Key`.
3. Answers to handle: `201` booking created (status `PENDING_PAYMENT`, go to Pay); `409 CAPACITY_EXCEEDED` (tour full or nights taken); `409 DUPLICATE_BOOKING` (already has a seat); `409 DUPLICATE_REQUEST` (same key again: the first request already went through, open My bookings).
4. `Pay` within 20 minutes or the booking becomes `EXPIRED` and the seat is free again. One booking is one seat or one room: a group books several times.
5. Status path: `PENDING_PAYMENT` to `PAID` to `ATTENDED`, or to `CANCELLED` / `EXPIRED`.

## Guide

| Page | What it shows | Calls |
|---|---|---|
| My tours | `GET /tours`, then keep the cards whose `guide.id` is the signed-in guide (there is no guide filter on the server: the list is small) | `GET /tours` |
| Create / edit tour | Title, description, sites (at least one), start, end, capacity, price per person, photos. Editing only while `SCHEDULED`, and not below the seats already booked | `GET /tours/{id}` (the stored tour for the form; guide, desk, admin), `POST /tours`, `PUT /tours/{id}` |
| Run a tour | The list of booked visitors; tick the ones who showed up, then Start, later Complete. Cancel refunds everybody in full | `GET /tours/{id}/participants`, `GET /tours/{id}/bookings`, `POST /bookings/{id}/attend`, `POST /tours/{id}/start`, `/complete`, `/cancel` |
| My profile | As above, plus expertise sites | `PATCH /accounts/{id}` |

## Desk (and admin)

| Page | What it shows | Calls |
|---|---|---|
| All bookings | Soonest first, filter by visitor **or** listing **or** status (one at a time), and by the dates they start between; kind and words are filtered in the browser | `GET /bookings?visitor_id=`, `?listing_id=`, `?status=`, `&from_date=&to_date=` |
| Booking detail | Cancel (always a full refund), and Mark arrived for a guesthouse guest | `POST /bookings/{id}/cancel`, `POST /bookings/{id}/attend` |
| Tours | Same list as visitors; cancel a tour | `GET /tours`, `POST /tours/{id}/cancel` |
| Reviews | Newest first. Server filters: one of target (`target_id`), kind (`target_type`) or `sentiment`, plus `from_date`/`to_date`; rating and words are filtered in the browser. Show more, 20 at a time. Delete any review | `GET /reviews?target_type=`, `?target_id=`, `?sentiment=`, `&from_date=&to_date=`, `DELETE /reviews/{id}` |
| Accounts | Everybody, optionally one role | `GET /accounts?role=` |

## Analyst (and admin)

One dashboard page; each chart is one call. `listing_type` is `TOUR`, `SITE` or `GUESTHOUSE`; `kind` is `VIEW`, `BOOKING`, `ATTENDANCE`, `REVIEW_POSITIVE` or `REVIEW_NEGATIVE`; `start` and `end` are optional dates.

| Chart | Call |
|---|---|
| Most viewed, booked, attended or reviewed listings (top N, default 10); rows are `{listing: {id, type, title, photo}, kind, count}` | `GET /analytics/top-listings?listing_type=&kind=&limit=` |
| One listing's counters | `GET /analytics/listings/{listing_type}/{listing_id}/totals` |
| All tours, sites or guesthouses together | `GET /analytics/listing-types/{listing_type}/totals` |
| One listing over time (per day or month) | `GET /analytics/timeseries?listing_type=&listing_id=&kind=&bucket=` |
| Peak months (keys 1 to 12), weekdays (0 Monday to 6 Sunday) or seasons (winter, spring, summer, autumn) | `GET /analytics/activity-by-month`, `/activity-by-weekday`, `/activity-by-season` (all take `kind=` and optional `listing_type=`) |
| Best rated sites, guides, tours or guesthouses (`target_type` required); rows are `{target, review_count, average_rating}` | `GET /analytics/top-rated?target_type=` |
| Hours between booking and visit | `GET /analytics/lead-times?listing_type=` |
| Review lists with the numeric `sentiment_score` (only analysts and admins get it) | `GET /reviews?target_id=` |

## Admin

| Page | What it shows | Calls |
|---|---|---|
| Sites | List, create, edit, delete (a site used by a tour cannot be deleted). Fields: names, descriptions, `lat`, `lng`, `city`, nearby site and guesthouse ids, photos | `GET /sites`, `POST /sites`, `PUT /sites/{id}`, `DELETE /sites/{id}` |
| Guesthouses | Same, plus services; rooms (persons, price per night, free dates `available_from` to `available_to`) and contact lines (phone, WhatsApp, email, ...) | `POST/PUT/DELETE /guesthouses`, `POST /guesthouses/{id}/rooms`, `PUT/DELETE .../rooms/{room_id}`, `POST .../contacts`, `DELETE .../contacts/{position}` |
| Staff accounts | Create a guide (with expertise sites), desk, analyst or admin account | `POST /accounts/guides`, `/desk`, `/analysts`, `/admins` |
| System | One card per database with a green or red state and its `detail`, the last call made to it with its time (read when the page opens and by "Check again"), and a card with the cache's hits, misses and circuit state | `GET /health/firestore`, `/redis`, `/influxdb`, `/chromadb`, `GET /health/monitor` |
| Everything of Desk and Analyst | The admin menu includes both | |

## Edge cases worth a screen state

* Empty lists (no tours yet, no recommendations, no reviews).
* A tour with `seats_left` 0: disable Book.
* An unpaid booking past its time: show `EXPIRED`, offer to book again.
* `503 SERVICE_UNAVAILABLE`: a message and a retry button, not a blank page.
* Only the visitors who attended can review; hide the button otherwise.
