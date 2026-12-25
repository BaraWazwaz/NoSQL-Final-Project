#!/usr/bin/env bash
# Load the sample data into the real databases (the mock repositories load it themselves on start).
cd "$(dirname "$0")/.." || exit 1
poetry run python -m app.seed
