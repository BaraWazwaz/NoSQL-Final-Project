# Backend API (FastAPI)

This directory contains the Python FastAPI backend service, managed with **Poetry**. It serves as the API layer connecting the Next.js frontend to **Redis**, **InfluxDB**, **ChromaDB**, and **Google Cloud Firestore**.

---

## Directory Structure

```text
backend/
├── app/
│   ├── __init__.py
│   └── main.py          # FastAPI application entry point
├── scripts/             # Helper bash scripts (run from inside backend/)
│   ├── setup.sh
│   └── start.sh
├── .env                 # Local environment variables (ignored by Git)
├── .env.example         # Template showing required environment variables
├── pyproject.toml       # Poetry dependencies and project configuration
├── poetry.lock          # Locked dependency versions
├── poetry.toml          # Local Poetry configuration
└── README.md            # Backend setup and usage documentation
```

---

## Prerequisites

* **Python 3.13+**
* **Poetry 2.0+** (`pip install poetry` or official installer)
* **Git Bash** or a POSIX-compatible shell (to run `.sh` scripts on Windows)
* Running database containers (see `../containers/README.md`)

---

## Initial Setup

1. **Navigate to the backend directory:**
    ```bash
    cd backend
    ```

2. **Install dependencies via Poetry:**
    Run the setup script (or `poetry install`):
    ```bash
    ./scripts/setup.sh
    ```

3. **Configure environment variables & Firestore credentials:**
   * Copy `.env.example` to `.env` and fill in your local database ports/tokens.
   * Place your Firebase/Google Cloud Service Account JSON key inside `backend/` (ensure it is ignored by Git) and reference its path in `.env`.

---

## Running the Server

From inside `backend/`, start the development server with live reload enabled:

```bash
./scripts/start.sh
```
*(Executes `poetry run uvicorn app.main:app --reload`)*

* **API Base URL:** `http://127.0.0.1:8000/`
* **Interactive Swagger Docs:** `http://127.0.0.1:8000/docs/`
* **ReDoc Documentation:** `http://127.0.0.1:8000/redoc/`

---

## VS Code IntelliSense Setup

If VS Code does not automatically detect the Poetry virtual environment (because the workspace root is one folder higher):

1. Print the active virtual environment path:
    ```bash
    poetry env info --path
    ```
2. Open the VS Code Command Palette (`Ctrl+Shift+P` / `Cmd+Shift+P`) and select **Python: Select Interpreter** -> **Enter interpreter path...**.
3. Paste the printed path and append `\Scripts\python.exe` (Windows) or `/bin/python` (macOS/Linux).
