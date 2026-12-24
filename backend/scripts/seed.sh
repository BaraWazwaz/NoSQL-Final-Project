#!/usr/bin/env bash
# Load the sample data into the databases chosen in .env (--reset wipes the document store first).
# With the in-memory implementations this does nothing useful; use SEED_ON_START=true instead.
cd "$(dirname "$0")/.." || exit 1
poetry run python -m app.seed "$@"
