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
└── scripts/             # Helper bash scripts for managing container lifecycles
    ├── setup.sh
    ├── test.sh
    ├── start.sh
    ├── stop.sh
    ├── status.sh
    ├── logs.sh
    └── reset.sh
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

## Prerequisites

* **Docker** and **Docker Compose** (Docker Desktop on Windows/macOS, or Docker Engine + Compose plugin on Linux).
* **Git Bash** or a POSIX-compatible shell (if running the helper scripts on Windows).

---

## Initial Setup

1. **Initialize and start the containers:**
    Run the setup script from the project root (or from inside `containers/`). It creates `containers/.env` from `.env.example` when it is missing, starts the containers and waits until Redis and InfluxDB answer their health checks:
    ```bash
    ./containers/scripts/setup.sh
    ```
    *(Edit `containers/.env` first if you want other credentials. `INFLUXDB_PASSWORD` must be at least 8 characters, or InfluxDB's automated initialization will fail. The backend's `.env.example` uses the same values.)*

2. **Check that the backend can use them:**
    ```bash
    ./containers/scripts/test.sh
    ```
    It runs the backend tests that talk to Redis and InfluxDB. A skipped test means that database is not reachable.

---

## Management Scripts

All scripts inside `containers/scripts/` resolve paths automatically and can be executed from any working directory.

| Script     | Command (from project root)              | Description                                                                                             |
| :--------- | :--------------------------------------- | :------------------------------------------------------------------------------------------------------ |
| **Setup**  | `./containers/scripts/setup.sh`          | Creates `.env` if missing, pulls images, creates containers and volumes, starts them and waits until healthy. |
| **Test**   | `./containers/scripts/test.sh`           | Runs the backend tests that need Redis and InfluxDB against the running containers.                     |
| **Start**  | `./containers/scripts/start.sh`          | Starts existing stopped containers without recreating them.                                             |
| **Stop**   | `./containers/scripts/stop.sh`           | Gracefully stops running containers while preserving all stored data.                                   |
| **Status** | `./containers/scripts/status.sh`         | Displays running status, health, and mapped ports for all database containers.                          |
| **Logs**   | `./containers/scripts/logs.sh [service]` | Streams live container logs. Pass a service name (`redis`, `influxdb`, `chromadb`) to filter output.    |
| **Reset**  | `./containers/scripts/reset.sh`          | **Destructive:** Stops containers, removes them, and deletes all persistent volumes after confirmation. |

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
    If ports `6379`, `8086`, or `8001` are occupied by another local service, override `REDIS_PORT`, `INFLUXDB_PORT`, or `CHROMA_PORT` inside `containers/.env` and re-run `./containers/scripts/setup.sh`.
