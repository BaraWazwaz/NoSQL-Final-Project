#!/usr/bin/env bash
# Delete the containers and all their data (Redis, InfluxDB, ChromaDB), create them again and load the sample data. Firestore is not touched.
# Asks first; ./scripts/reset.sh -y does not.
cd "$(dirname "$0")/.." || exit 1
if [ "$1" != "-y" ]; then
  read -r -p "This wipes all Redis, InfluxDB and ChromaDB data. Continue? (y/N): " answer
  [[ "$answer" =~ ^[Yy]$ ]] || exit 0
fi
./containers/scripts/reset.sh -y
./containers/scripts/setup.sh || exit 1
(cd backend && ./scripts/seed.sh)
