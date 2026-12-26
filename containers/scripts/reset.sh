#!/usr/bin/env bash
# Delete the containers and their data (Redis, InfluxDB, ChromaDB). Asks first; `-y` does not.
cd "$(dirname "$0")/.." || exit 1
if [ "$1" != "-y" ]; then
  read -r -p "This will wipe all Redis, InfluxDB, and ChromaDB data. Continue? (y/N): " confirm
  [[ "$confirm" =~ ^[Yy]$ ]] || exit 0
fi
docker compose down -v
