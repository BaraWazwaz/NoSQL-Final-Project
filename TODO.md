# TODO for the Firestore teammate

The code is done and passes on the emulator. The live project (`no-sql-project-3d523`) still needs two things. Nothing here was applied to it.

## 1. Create the indexes

Tours, bookings and reviews filter by one field and sort by another inside Firestore, so each pair needs a composite index (the emulator does not check them; the live database answers `FAILED_PRECONDITION` without them).

| Collection | Fields |
|---|---|
| tours | `site_ids` (array contains) + `starts_at` ascending |
| tours | `status` + `starts_at` ascending |
| bookings | `visitor.id` + `window_start` ascending |
| bookings | `listing.id` + `window_start` ascending |
| bookings | `status` + `window_start` ascending |
| reviews | `target_id` + `created_at` descending |
| reviews | `target_type` + `created_at` descending (new: the review board's kind filter) |
| reviews | `sentiment` + `created_at` descending (new: the review board's sentiment filter) |

They are all in `backend/firestore.indexes.json`. Deploy them with `./backend/scripts/indexes.sh` (it uses the root `firebase.json`), or create them by hand in the console (Firestore, Indexes). They take a few minutes to build.

Until they exist, a page that needs one (for example `GET /sites/{id}/details`, which lists the site's upcoming tours) answers `503` with the message "Firestore needs an index for this query", and the link that creates exactly that index in the console.

The service account in `backend/firebase-service-account.json` can read and write data but cannot create indexes (`datastore.indexes.create` is missing). To let it, grant it the role **Cloud Datastore Index Admin**; otherwise use your own login.

## 2. Fill `city_prefixes` in the existing documents

City search (`GET /sites?city=` and `/guesthouses?city=`) uses an array `city_prefixes` stored with every site and guesthouse (every start of every word of the city, lowercase). Documents saved by the new code have it; the ones already in the live database do not, so no city search finds them.

Run `backend/scripts/backfill_city_prefixes.sh` once: it re-saves every site and guesthouse (running it again changes nothing).

## 3. Rooms saved with one date per night

Nothing to do: a room saved before free nights became ranges still loads (its dates are packed into ranges when read) and is rewritten as ranges the next time it is saved.

## Also

* The service-account key was shared in chat. Rotate it after the deadline.
* The contract tests run on the emulator only: `FIRESTORE_EMULATOR_HOST=localhost:8080 poetry run pytest`.
