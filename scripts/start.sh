#!/usr/bin/env bash
# Start the containers, the backend and the frontend. Ctrl+C stops the backend and the frontend; the containers keep running (./scripts/stop.sh).
cd "$(dirname "$0")/.." || exit 1
mkdir -p .run
./containers/scripts/setup.sh || exit 1

(cd backend && ./scripts/start.sh) > .run/backend.log 2>&1 &
(cd frontend && npm run dev) > .run/frontend.log 2>&1 &
trap 'kill 0' INT TERM  # every process of this script's group, so uvicorn and next stop too

echo "Backend:  http://127.0.0.1:8000/docs  (log: .run/backend.log)"
echo "Frontend: http://localhost:3000       (log: .run/frontend.log)"
wait
