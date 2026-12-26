#!/usr/bin/env bash
# Create the containers that do not exist yet (stopped). Containers that exist, with their data, stay as they are.
cd "$(dirname "$0")/.." || exit 1
[ -s .env ] || cp .env.example .env
docker compose create --no-recreate
