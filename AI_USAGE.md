# AI usage disclosure

Written for the professor. It says what the students decided and what the AI (Claude, by Anthropic, used through Claude Code) did in this repository.

## What the students did

* Chose the project, the four databases and their jobs (Redis cache, InfluxDB analytics, ChromaDB semantic search and sentiment, Firestore everything else) and split the work: Bara the backend, Ameer Redis and InfluxDB, Khalid Firestore and ChromaDB, Yaman the frontend.
* Set the requirements and answered the design questions: the account types and what each may do, the booking, payment, expiry and refund rules, who may review, what analytics to keep, and that login is trivial and done in the frontend.
* Wrote and edited by hand the entity schema (which fields each entity has and how they reference each other) that the models follow.
* Chose how each database is connected (which database backs which repository, the Firebase project and its key, the settings in `backend/.env`).
* Reviewed every round of the code and told the AI what to change: simpler queries (no Python filtering), no pagination, minimal filters, word-start city search, naming, folder layout, scripts, tests, comments.

## What the AI did

* Wrote the code in `backend/`: the API, services, repositories (in-memory, Firestore, Redis, InfluxDB, ChromaDB), seed data, tests and scripts, following the decisions above.
* Proposed the first structure (one abstract repository per collection, mock repositories for tests, the endpoint list). The students reviewed it, changed it and approved it; the layout today is the result of those reviews.
* Cleaned and merged the teammates' branches (Ameer's Redis and InfluxDB work, Khalid's Firestore and ChromaDB work): removed dependencies, put the connections on plain HTTP where possible, unified the configuration, and wrote the root `scripts/`.
* Wrote the READMEs, `TODO.md` and `frontend/PAGES.md`.
* Wrote the sample data (sites, guesthouses, people, bookings). Real sites follow public sources; the people, guesthouses and bookings are invented.

## What was not checked

* The real embedding and sentiment models, the Docker scripts and the frontend were not run by the AI. The one test that needs the real sentiment model was never run by the AI.
* The AI worked only in a sandbox with test copies of the databases; nothing it wrote was applied to the live Firebase project.

The frontend code is not covered here: the AI has only written its pages guide, `frontend/PAGES.md`.

The students are responsible for the submitted work and can explain it.
