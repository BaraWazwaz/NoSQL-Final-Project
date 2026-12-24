# Backend API (FastAPI)

The API layer between the Next.js frontend and the four databases: **Firestore** (source of truth), **Redis** (cache, sessions), **InfluxDB** (analytics) and **ChromaDB** (semantic search). Managed with **Poetry**.

It runs **with no database at all**: every database sits behind an abstract controller with a working in-memory implementation, so each teammate can build their part in isolation.

| Read this | If you are |
|---|---|
| [docs/DESIGN.md](docs/DESIGN.md) | anyone: architecture, booking rules, data model, naming changes, trade-offs |
| [docs/TEAM_CONTRACTS.md](docs/TEAM_CONTRACTS.md) | Ameer (Redis, InfluxDB) or Khalid (Firestore, Chroma) |
| [docs/FRONTEND_GUIDE.md](docs/FRONTEND_GUIDE.md) | Yaman |

## Quick start

Prerequisites: Python 3.13+, Poetry 2+, a POSIX shell (Git Bash on Windows).

```bash
cd backend
./scripts/setup.sh     # poetry install, and copies .env.example to .env if .env is empty
./scripts/start.sh     # http://127.0.0.1:8000  (docs at /docs, status at /health)
```

With the default `.env` the server starts in memory and loads the bilingual sample data on every start (`SEED_ON_START=true`).
To use real databases start `containers/` (see `../containers/README.md`), set `DOCUMENT_STORE`, `CACHE`, `ANALYTICS`, `SEARCH` in `.env` to the names registered in `app/controllers/registry.py`, and run `./scripts/seed.sh` once.

## Scripts

| Script | What it does |
|---|---|
| `scripts/setup.sh` | install dependencies, create `.env` |
| `scripts/start.sh` | dev server with reload |
| `scripts/test.sh [pytest args]` | tests (API rules and the contract tests for every controller) |
| `scripts/seed.sh [--reset]` | load sample data into the configured databases |
| `scripts/openapi.sh` | write `openapi.json` for generating a typed frontend client |

## Layout

```text
backend/
├── app/
│   ├── main.py            # app factory, CORS, error handler, expiry sweeper
│   ├── config.py          # settings from .env
│   ├── container.py       # wires controllers + services
│   ├── api/               # routers (thin: auth, parsing, status codes)
│   ├── services/          # all business rules (bookings, reviews, cross-database reads)
│   │   └── catalog/       # one class each: cities, sites, guesthouses, tours, embedded-document sync
│   ├── models/            # entities, request bodies, enums
│   ├── controllers/       # abstract database controllers + registry.py
│   │   └── memory/        # reference in-memory implementations (the default)
│   └── seed/              # sample data and loader (python -m app.seed)
├── tests/                 # API tests; tests/contract/ checks any controller implementation
├── docs/
├── scripts/
├── .env.example
└── pyproject.toml / poetry.lock / poetry.toml
```

## Authentication

Done in the frontend. Send the signed-in account id as `X-Account-Id`; the backend loads that account and applies its role (`VISITOR`, `GUIDE`, `DESK`, `ANALYTIC`, `ADMIN`, where `ADMIN` has every `DESK` and `ANALYTIC` power).

## VS Code IntelliSense

Run `poetry env info --path`, then **Python: Select Interpreter** -> **Enter interpreter path...** and paste the path plus `\Scripts\python.exe` (Windows) or `/bin/python`.
