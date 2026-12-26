#!/usr/bin/env bash
# Delete everything that was built (the containers with all their data, and the built frontend) and build it again. Firestore is not touched.
# Asks first; `-y` does not. The sample data is loaded again with seed.sh.
cd "$(dirname "$0")/.." || exit 1
if [ "$1" != "-y" ]; then
  read -r -p "This deletes all Redis, InfluxDB and ChromaDB data and the built frontend. Continue? (y/N): " answer
  [[ "$answer" =~ ^[Yy]$ ]] || exit 0
fi
./containers/scripts/reset.sh -y && ./frontend/scripts/reset.sh
