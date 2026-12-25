# Palestinian Heritage Tourism Platform

University NoSQL project: visitors discover heritage sites, guides and guesthouses in Palestine, book tours and rooms, and review them. Content is Arabic and English.

| Folder | What | Owner |
|---|---|---|
| [`backend/`](backend/README.md) | FastAPI API, business rules, repository contracts | Bara |
| [`frontend/`](frontend/README.md) | Next.js app | Yaman |
| [`containers/`](containers/README.md) | Docker Compose for Redis, InfluxDB and ChromaDB | Ameer, Khalid |

Databases: **Firestore** (accounts, sites, guesthouses with rooms, tours, bookings, reviews), **Redis** (cache), **InfluxDB** (analytics), **ChromaDB** (semantic search and review sentiment).

Quick start: `cd backend && ./scripts/setup.sh && ./scripts/start.sh`, then open http://127.0.0.1:8000/docs. The backend runs on in-memory mock repositories until the real ones are plugged in.
