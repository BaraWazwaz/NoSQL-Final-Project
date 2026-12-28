# AI usage disclosure

Written for the professor. It says what the students decided and what the AI (Claude, by Anthropic, used through Claude Code) did in this repository. Who contributed what is in the root [README](README.md#contributions).

## What the students did

* Chose the project, the four databases and their jobs (Redis cache, InfluxDB analytics, ChromaDB semantic search and sentiment, Firestore everything else).
* Set the requirements and answered the design questions: the account types and what each may do, the booking, payment, expiry and refund rules, who may review, what analytics to keep, and that login is trivial and done in the frontend.
* Wrote and edited by hand the entity schema (which fields each entity has and how they reference each other) that the models follow.
* Chose how each database is connected (which database backs which repository, the Firebase project and its key, the settings in `backend/.env`).
* Reviewed every round of the code and told the AI what to change: simpler queries (no Python filtering), no pagination, minimal filters, word-start city search, naming, folder layout, scripts, tests, comments, which lists need which filters, what the admin monitoring page shows.
* Wrote the original frontend (Yaman) and the Redis, InfluxDB, Firestore and ChromaDB adapters (Ameer, Khalid).

## What the AI did

* Wrote the code in `backend/`: the API, services, the repository contracts and the in-memory repositories, seed data, tests and scripts, following the decisions above.
* Proposed the first structure (one abstract repository per collection, mock repositories for tests, the endpoint list). The students reviewed it, changed it and approved it; the layout today is the result of those reviews.
* Cleaned and merged the teammates' branches: removed dependencies, put the connections on plain HTTP where possible, unified the configuration, and wrote the root `scripts/`.
* Changed the frontend after it was written: migrated it from JavaScript to TypeScript, gave the landing page its two search buttons, added the admin System page, and added filters and "show more" to the desk and analyst lists.
* Generated the ten illustrations used by the sample data (drawn with a script; they are not photographs).
* Wrote the READMEs, `FIRESTORE_SETUP.md` and `frontend/PAGES.md`.
* Wrote the sample data (sites, guesthouses, people, bookings). Real sites follow public sources; the people, guesthouses and bookings are invented.
* Created the Firestore indexes in the Firebase console, in the students' browser, at their request.

## What was not checked

* The real embedding and sentiment models and the Docker scripts were not run by the AI; the one test that needs the real sentiment model was never run by it.
* The AI ran the frontend's type check, lint and production build, but did not use the pages in a browser.
* The AI worked in a sandbox with test copies of the databases. Its only writes to the live Firebase project were the Firestore indexes above.

The students are responsible for the submitted work and can explain it.
