#!/usr/bin/env bash
# Run the built project: the containers, the backend (http://127.0.0.1:8000/docs) and the frontend (http://localhost:3000).
# Run build.sh first. Ctrl+C stops the backend and the frontend; the containers keep running (stop.sh).
. "$(dirname "$0")/lib.sh"
./containers/scripts/start.sh || exit 1
run_labeled backend ./backend/scripts/start.sh
run_labeled frontend ./frontend/scripts/start.sh
wait
