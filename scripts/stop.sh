#!/usr/bin/env bash
# Stop the containers. Their data stays. (The backend and the frontend stop with Ctrl+C in the terminal of ./scripts/start.sh.)
cd "$(dirname "$0")/.." || exit 1
./containers/scripts/stop.sh
