# Palestinian Heritage Tourism Platform

University NoSQL project: visitors discover heritage sites, guides and guesthouses in Palestine, book tours and rooms, and review them. Content is Arabic and English.

| Folder | What | Owner |
|---|---|---|
| [`backend/`](backend/README.md) | FastAPI API, business rules, repository contracts | Bara |
| [`frontend/`](frontend/README.md) | Next.js app | Yaman |
| [`containers/`](containers/README.md) | Docker Compose for Redis, InfluxDB and ChromaDB | Ameer, Khalid |

How AI was used in this repository: [`AI_USAGE.md`](AI_USAGE.md).

Databases: **Firestore** (accounts, sites, guesthouses with rooms, tours, bookings, reviews), **Redis** (cache), **InfluxDB** (analytics), **ChromaDB** (semantic search and review sentiment).

Run everything from the project root with the scripts in [`scripts/`](scripts). Every directory has its own `scripts/` with the same names for its part (`backend/scripts`, `frontend/scripts`, `containers/scripts`).

| Script | What it does |
|---|---|
| `./scripts/setup.sh` | installs the backend and frontend packages and the container images, and creates the `.env` files |
| `./scripts/build.sh` | builds what is not built yet: the containers (empty) and the frontend (TypeScript compiled into JavaScript). What exists is not touched |
| `./scripts/start.sh` | runs what was built (the compiled JavaScript): the containers, the backend (http://127.0.0.1:8000/docs) and the frontend (http://localhost:3000) |
| `./scripts/dev.sh` | the same in development mode: the backend restarts and the frontend (the TypeScript source) updates when a file changes |
| `./scripts/stop.sh` | stops the containers (their data stays) |
| `./scripts/reset.sh` | deletes the built containers with their data and the compiled frontend, and builds them again |
| `./scripts/seed.sh` | loads the sample data into Redis, InfluxDB and ChromaDB, and asks whether Firestore (cloud) gets it too (`-y` yes, `-n` no, without asking) |
| `./scripts/test.sh` | runs the backend tests (those that need the databases are skipped when the containers are not running) |
| `./scripts/status.sh` | shows which containers, backend and frontend are up |

First time: `setup.sh`, `build.sh`, `dev.sh`, then `seed.sh` in another terminal. `start.sh` and `dev.sh` print the output of the backend and the frontend as they are, each line starting with `[backend]` or `[frontend]`.

Without Docker the backend still runs on in-memory mock repositories: `cd backend && ./scripts/setup.sh && ./scripts/dev.sh`.
