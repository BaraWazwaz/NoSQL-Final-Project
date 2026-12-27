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

They are all in `backend/firestore.indexes.json`. Deploy them with `./backend/scripts/indexes.sh` (it uses the root `firebase.json`), or create them by hand in the console (Firestore, Indexes). They take a few minutes to build.

Until they exist, a page that needs one (for example `GET /sites/{id}/details`, which lists the site's upcoming tours) answers `503` with the message "Firestore needs an index for this query", and the link that creates exactly that index in the console.

The service account in `backend/firebase-service-account.json` can read and write data but cannot create indexes (`datastore.indexes.create` is missing). To let it, grant it the role **Cloud Datastore Index Admin**; otherwise use your own login.

## 2. Fill `city_prefixes` in the existing documents

City search (`GET /sites?city=` and `/guesthouses?city=`) uses an array `city_prefixes` stored with every site and guesthouse (every start of every word of the city, lowercase). Documents saved by the new code have it; the ones already in the live database do not, so no city search finds them.

Either wipe the `sites` and `guesthouses` collections and run `./scripts/seed.sh`, or re-save each document through the repository (`insert_or_replace`).

## 3. Rewrite the rooms' `available_dates` in the existing guesthouses

A room now stores its free nights as ranges (`[{"start": ..., "end": ...}]`, inclusive) instead of one date per night. Guesthouses already in the live database still hold the old list of dates, so reading them fails validation.

Wipe the `guesthouses` collection and run `./scripts/seed.sh` (the same wipe as step 2 covers both).

## Also

* The service-account key was shared in chat. Rotate it after the deadline.
* The contract tests run on the emulator only: `FIRESTORE_EMULATOR_HOST=localhost:8080 poetry run pytest`.
