#!/usr/bin/env bash
# Run the API at http://127.0.0.1:8000 (docs at /docs).
cd "$(dirname "$0")/.." || exit 1
. scripts/env.sh
exec poetry run uvicorn app.main:app
