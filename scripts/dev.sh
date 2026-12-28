#!/usr/bin/env bash
# Run the project for development: builds the missing containers, then runs the containers, the backend (restarts when a file changes)
# and the frontend (updates when a file changes). Ctrl+C stops the backend and the frontend; the containers keep running (stop.sh).
. "$(dirname "$0")/lib.sh"
./containers/scripts/build.sh && ./containers/scripts/start.sh || exit 1
run_labeled backend ./backend/scripts/dev.sh
run_labeled frontend ./frontend/scripts/dev.sh
wait
