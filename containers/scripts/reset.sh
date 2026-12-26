#!/usr/bin/env bash
# Delete the containers and all their data (Redis, InfluxDB, ChromaDB) and build them again, empty. Asks first; `-y` does not.
cd "$(dirname "$0")/.." || exit 1
if [ "$1" != "-y" ]; then
  read -r -p "This deletes all Redis, InfluxDB and ChromaDB data. Continue? (y/N): " answer
  [[ "$answer" =~ ^[Yy]$ ]] || exit 0
fi
docker compose down --volumes
./scripts/build.sh
