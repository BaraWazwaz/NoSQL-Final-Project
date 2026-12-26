#!/usr/bin/env bash
# Run the backend tests, including those that talk to the databases in the containers (start.sh or dev.sh first, or they are skipped).
cd "$(dirname "$0")/.." || exit 1
./backend/scripts/test.sh "$@"
