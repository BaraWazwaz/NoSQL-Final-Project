#!/usr/bin/env bash
COMPOSE_FILE="$(cd "$(dirname "$0")/.." && pwd)/docker-compose.yaml"
docker compose -f "$COMPOSE_FILE" up -d --build
