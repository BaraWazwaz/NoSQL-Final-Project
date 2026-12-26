#!/usr/bin/env bash
# Stop the containers. They and their data stay.
cd "$(dirname "$0")/.." || exit 1
docker compose stop
