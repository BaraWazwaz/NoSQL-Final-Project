#!/usr/bin/env bash
COMPOSE_FILE="$(cd "$(dirname "$0")/.." && pwd)/docker-compose.yaml"
read -p "This will wipe all Redis, InfluxDB, and ChromaDB data. Continue? (y/N): " confirm
if [[ "$confirm" =~ ^[Yy]$ ]]; then
  docker compose -f "$COMPOSE_FILE" down -v
fi
