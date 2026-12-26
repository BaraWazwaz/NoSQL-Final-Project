#!/usr/bin/env bash
# Start the API at http://127.0.0.1:8000 (docs at /docs); it restarts when a file changes.
cd "$(dirname "$0")/.." || exit 1
. scripts/env.sh
poetry run uvicorn app.main:app --reload
