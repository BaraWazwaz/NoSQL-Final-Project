# Database Containers

This directory manages the local containerized NoSQL databases (**Redis**, **InfluxDB**, and **ChromaDB**) for the project using Docker Compose.

> **Note on Firestore:** Google Cloud Firestore is hosted externally in the cloud and does not require a local container here. Credentials for Firestore are configured directly in the `backend/` service.

---

## Directory Structure

```text
containers/
├── docker-compose.yaml  # Defines services, ports, environment variables, and persistent volumes
├── .env                 # Local environment variables and credentials (ignored by Git)
├── .env.example         # Template showing required environment variables
├── README.md            # Documentation for database setup and management
└── scripts/             # setup, build, start, stop, reset, status, logs, test
```

---

## Services & Ports

| Service      | Database Type   | Image                    | Default Port | Interface / Endpoint |
| :----------- | :-------------- | :----------------------- | :----------- | :--- |
| **Redis**    | Key-Value Store | `redis:alpine`           | `6379` | `localhost:6379` |
| **InfluxDB** | Time-Series     | `influxdb:2`             | `8086` | Web UI: `http://localhost:8086` |
| **ChromaDB** | Vector Database | `chromadb/chroma:latest` | `8001` | API Docs: `http://localhost:8001/docs` |

*(Note: ChromaDB is mapped to host port `8001` to avoid conflicting with the FastAPI backend on port `8000`).*

---

## What is set up when the containers are created

There is **no Dockerfile**: all three databases run from their stock images, and everything they need is passed as environment variables in `docker-compose.yaml`. A Dockerfile would only copy that configuration into an image of our own.

| Service | Created on first start | Done by |
| :-- | :-- | :-- |
| Redis | password (`REDIS_PASSWORD`); keys appear when written | the compose `command` |
| InfluxDB | user, organisation, bucket and API token (`INFLUXDB_*`) | the image's `DOCKER_INFLUXDB_INIT_*` variables |
| ChromaDB | nothing; the `sites` and `guesthouses` collections (cosine distance) | the backend, at startup (`SearchRepository.prepare()`) and again on first use |
| Firestore (cloud) | its composite indexes | `backend/scripts/indexes.sh`, see `TODO.md` |

## Prerequisites

* **Docker** and **Docker Compose** (Docker Desktop on Windows/macOS, or Docker Engine + Compose plugin on Linux).
* **Git Bash** or a POSIX-compatible shell (if running the helper scripts on Windows).

---

## Initial Setup

Run these from the project root (the scripts work from any directory):

```bash
./containers/scripts/setup.sh   # creates containers/.env from .env.example, downloads the images
./containers/scripts/build.sh   # creates the containers that do not exist yet; the ones that exist keep their data
./containers/scripts/start.sh   # starts them and waits until they are healthy
./containers/scripts/test.sh    # backend tests that talk to the three databases (a skipped test means one is not reachable)
```

*(Edit `containers/.env` before `build.sh` if you want other credentials. `INFLUXDB_PASSWORD` must be at least 8 characters, or InfluxDB's automated initialization will fail. The backend's `.env.example` uses the same values.)*

---

## Management Scripts

| Script | What it does |
| :--- | :--- |
| `setup.sh` | Creates `.env` when it is missing and downloads the images. Starts nothing. |
| `build.sh` | Creates the missing containers, stopped. Existing containers and their data are not touched. |
| `start.sh` | Starts the built containers and waits until they are healthy. Refuses to run when nothing is built. |
| `stop.sh` | Stops them. Their data stays. |
| `reset.sh` | **Destructive:** deletes the containers and all their data after asking (`-y` does not ask), then builds them again, empty. |
| `status.sh` | Which containers exist, run and are healthy. |
| `logs.sh [service]` | Follows the logs of all containers, or of `redis`, `influxdb` or `chromadb`. |
| `test.sh` | Runs the backend tests that need the containers. |

---

## Troubleshooting

* **Line Ending Errors (`\r: command not found`) on Windows:**
    Ensure all `.sh` files inside `containers/scripts/` are saved with **LF** line endings rather than Windows **CRLF**.
* **Permission Denied when running scripts:**
    Grant execute permissions to the scripts:
    ```bash
    chmod +x containers/scripts/*.sh
    ```
* **Port Already in Use:**
    If ports `6379`, `8086`, or `8001` are occupied by another local service, override `REDIS_PORT`, `INFLUXDB_PORT`, or `CHROMA_PORT` inside `containers/.env` and run `./containers/scripts/reset.sh`.
