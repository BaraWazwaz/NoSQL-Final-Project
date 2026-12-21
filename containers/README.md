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

1. **Create your environment file:**
    Copy `.env.example` to `.env` inside this directory (`containers/.env`) and update the credentials if needed:
    ```bash
    cp containers/.env.example containers/.env
    ```
    *(Ensure `INFLUXDB_PASSWORD` is at least 8 characters long, or InfluxDB's automated initialization will fail).*

2. **Initialize and start the containers:**
    Run the setup script from the project root (or from inside `containers/`):
    ```bash
    ./containers/scripts/setup.sh
    ```

---

## Management Scripts

All scripts inside `containers/scripts/` resolve paths automatically and can be executed from any working directory.

| Script     | Command (from project root)              | Description                                                                                             |
| :--------- | :--------------------------------------- | :------------------------------------------------------------------------------------------------------ |
| **Setup**  | `./containers/scripts/setup.sh`          | Pulls images, creates containers, initializes volumes, and starts services in detached mode.            |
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
