# Palestinian Heritage Tourism Platform

A university NoSQL project. Visitors discover heritage sites, guides and guesthouses in Palestine, book tours and rooms, and review them. Staff (desk, analysts, admin) run bookings, reviews, analytics and the catalog. Content is in Arabic and English.

## Architecture

| Part | What | Docs |
|---|---|---|
| [`backend/`](backend/README.md) | FastAPI API, business rules, repository contracts and their implementations | [backend/README.md](backend/README.md) |
| [`frontend/`](frontend/README.md) | Next.js (TypeScript) web app for the five roles | [frontend/README.md](frontend/README.md) |
| [`containers/`](containers/README.md) | Docker Compose for Redis, InfluxDB and ChromaDB | [containers/README.md](containers/README.md) |

Each database has one job:

| Database | Used for |
|---|---|
| **Firestore** (cloud) | accounts, sites, guesthouses with rooms, tours, bookings, reviews, photo files |
| **Redis** | cache (site pages, search results) and idempotency keys |
| **InfluxDB** | analytics events over time (views, bookings, attendance, reviews) |
| **ChromaDB** | semantic search and recommendations (review sentiment uses a separate local model) |

Other documents: [`SYSTEM_DESIGN.md`](SYSTEM_DESIGN.md) (the design principles and where they are used), [`DATA.md`](DATA.md) (where the sample data comes from), [`AI_USAGE.md`](AI_USAGE.md) (how AI was used), [`LICENSE`](LICENSE).

## Getting started

Prerequisites: Docker with Compose, Python 3.13 with Poetry 2, Node.js (LTS) with npm, and a POSIX shell (Git Bash on Windows).

```bash
./scripts/setup.sh    # install packages and images, create the .env files
./scripts/build.sh    # create the (empty) containers, compile the frontend
./scripts/dev.sh      # run containers, backend and frontend in development mode
./scripts/seed.sh     # in another terminal: load the sample data
```

The API is at http://127.0.0.1:8000 (interactive docs at `/docs`) and the app at http://localhost:3000. Without Docker the backend still runs on in-memory mock repositories: `cd backend && ./scripts/setup.sh && ./scripts/dev.sh`.

Fill in `backend/.env` (created by `setup.sh`) to use the real databases: Firestore needs `FIRESTORE_PROJECT_ID` and a service account key at `backend/firebase-service-account.json` (git-ignored). See [backend/README.md](backend/README.md#configuration).

## Scripts

Every directory has a `scripts/` folder with the same names for its part (`backend/scripts`, `frontend/scripts`, `containers/scripts`); the root scripts call them.

| Script | What it does |
|---|---|
| `./scripts/setup.sh` | installs the backend and frontend packages and the container images, and creates the `.env` files |
| `./scripts/build.sh` | creates the missing containers and compiles the frontend (TypeScript into JavaScript); what exists is not touched |
| `./scripts/start.sh` | runs what was built: the containers, the backend and the compiled frontend |
| `./scripts/dev.sh` | the same in development mode: the backend restarts and the frontend (TypeScript source) updates when a file changes |
| `./scripts/stop.sh` | stops the containers (their data stays) |
| `./scripts/reset.sh` | deletes the containers with their data and the compiled frontend, and builds them again (asks first; `-y` does not) |
| `./scripts/seed.sh` | loads the sample data into InfluxDB and ChromaDB, and asks whether Firestore (cloud, shared) gets its documents too (`-y` yes, `-n` no) |
| `./scripts/test.sh` | runs the backend tests (those that need a database are skipped when it is not running) |
| `./scripts/status.sh` | shows which containers, backend and frontend are up |

`start.sh` and `dev.sh` print the backend's and the frontend's output with `[backend]` or `[frontend]` in front of each line.

## Contributions

What each person did in this repository, from its history.

| Person | Contribution |
|---|---|
| **Bara Wazwaz** | Project lead and backend: the API, business rules, repository contracts and in-memory implementations, the seed data, the root scripts, the documentation, and the integration of the other contributors' work; later the frontend's TypeScript migration, the admin System page and the staff lists' filters. Built with AI assistance, see [AI_USAGE.md](AI_USAGE.md) |
| **Ameer** | Redis cache repository (including the outage test fix) and the InfluxDB analytics repository |
| **Khalid** | Firestore repository adapters (atomic edits, photo storage), ChromaDB search and recommendations, multilingual review sentiment, place-search matching and re-indexing |
| **Yaman** | The Next.js frontend for all five roles in Arabic and English, and the pass on error messages and usability |

## License

MIT, see [LICENSE](LICENSE).
