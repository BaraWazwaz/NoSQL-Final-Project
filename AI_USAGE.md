# AI usage

How AI was used in this project. Who contributed what is in the root [README](README.md#contributions).

**Tool:** Claude (Anthropic), through Claude Code, used as a coding assistant. The team decides, the assistant drafts, the team reviews. Nothing was accepted without being read, run and, where it was wrong, sent back.

## Decided and done by the team

* The project idea, the four databases and the job of each (Redis cache, InfluxDB analytics, ChromaDB semantic search and sentiment, Firestore everything else).
* The requirements: account types and their permissions, the booking, payment, expiry and refund rules, who may review, which analytics are kept, and that login stays trivial and lives in the frontend.
* The entity schema, written and edited by hand, which the models follow.
* How each database is connected: the Firebase project and its key, the settings in `backend/.env`, the containers.
* The review rounds. Each round of code was read and sent back with changes: simpler queries (no filtering in Python), no pagination, minimal filters, word-start city search, naming, folder layout, scripts, tests, comments, which lists get which filters, what the admin System page shows.
* The adapters for Redis, InfluxDB, Firestore and ChromaDB (Ameer, Khalid) and the first frontend (Yaman).

## Where the assistant helped

| Area | Assistant's part |
|---|---|
| Backend code | Drafted the API, services, repository contracts, in-memory repositories, tests and scripts from the team's decisions; the team reviewed and changed it. |
| Merging | Merged the branches of the team members and unified configuration and scripts. |
| Frontend | Migrated it to TypeScript; added the two search buttons, the System page and the list filters. |
| Sample data | Drafted the dataset and drew the ten illustrations; sources and method are in [DATA.md](DATA.md). |
| Documentation | Drafted the READMEs from the code. |
| Firestore | Created the composite indexes in the Firebase console, at the team's request. |

## Checking

* Automated tests on the in-memory repositories, plus Redis, InfluxDB, ChromaDB and the Firestore emulator when they run (see the [backend README](backend/README.md#testing)).
* The frontend's type check, lint and production build pass. Pages were not exercised in a browser by the assistant.
* The real embedding and sentiment models, and the Docker scripts, were run by the team only.
* The assistant's only writes to the live Firebase project were the indexes above.

The team is responsible for the submitted work and can explain it.
