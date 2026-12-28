#!/usr/bin/env bash
# Run the API like start.sh, and restart it whenever a file changes.
cd "$(dirname "$0")/.." || exit 1
. scripts/env.sh
exec poetry run uvicorn app.main:app --reload
