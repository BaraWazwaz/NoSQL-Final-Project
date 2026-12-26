# Palestinian Heritage Tourism Platform

University NoSQL project: visitors discover heritage sites, guides and guesthouses in Palestine, book tours and rooms, and review them. Content is Arabic and English.

| Folder | What | Owner |
|---|---|---|
| [`backend/`](backend/README.md) | FastAPI API, business rules, repository contracts | Bara |
| [`frontend/`](frontend/README.md) | Next.js app | Yaman |
| [`containers/`](containers/README.md) | Docker Compose for Redis, InfluxDB and ChromaDB | Ameer, Khalid |

Databases: **Firestore** (accounts, sites, guesthouses with rooms, tours, bookings, reviews), **Redis** (cache), **InfluxDB** (analytics), **ChromaDB** (semantic search and review sentiment).

Run everything from the project root with the scripts in [`scripts/`](scripts):

| Script | What it does |
|---|---|
| `./scripts/build.sh` | creates the `.env` files, installs the backend and frontend packages, creates the containers that are missing |
| `./scripts/start.sh` | starts the containers, the backend (http://127.0.0.1:8000/docs) and the frontend (http://localhost:3000) |
| `./scripts/stop.sh` | stops the containers (their data stays) |
| `./scripts/reset.sh` | deletes the containers and their data, creates them again and loads the sample data |
| `./scripts/test.sh` | starts the containers and runs the backend tests |
| `./scripts/status.sh` | shows which containers, backend and frontend are up |

Without Docker the backend still runs on in-memory mock repositories: `cd backend && ./scripts/setup.sh && ./scripts/start.sh`.
