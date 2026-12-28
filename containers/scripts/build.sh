#!/usr/bin/env bash
# Create the containers that do not exist yet (stopped). Containers that exist, with their data, stay. Run setup.sh first.
cd "$(dirname "$0")/.." || exit 1
docker compose create --no-recreate
