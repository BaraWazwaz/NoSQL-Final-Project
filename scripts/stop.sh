#!/usr/bin/env bash
# Stop the containers. They and their data stay. (The backend and the frontend stop with Ctrl+C where start.sh or dev.sh runs.)
cd "$(dirname "$0")/.." || exit 1
./containers/scripts/stop.sh
