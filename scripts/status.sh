#!/usr/bin/env bash
# Which containers exist and run, and whether the backend and the frontend answer.
cd "$(dirname "$0")/.." || exit 1
./containers/scripts/status.sh
curl -s -o /dev/null -w "backend  %{http_code}\n" http://127.0.0.1:8000/docs || echo "backend  down"
curl -s -o /dev/null -w "frontend %{http_code}\n" http://localhost:3000 || echo "frontend down"
