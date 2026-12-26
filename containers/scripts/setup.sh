#!/usr/bin/env bash
# Create the containers (and containers/.env from the example when it is missing), start them, and wait until they are healthy.
cd "$(dirname "$0")/.." || exit 1
[ -s .env ] || cp .env.example .env
docker compose up -d --wait
