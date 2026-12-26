#!/usr/bin/env bash
# Start the built containers and wait until they answer their health checks.
cd "$(dirname "$0")/.." || exit 1
if [ -z "$(docker compose ps --all --quiet)" ]; then
  echo "The containers are not built. Run containers/scripts/build.sh first." >&2
  exit 1
fi
docker compose up --detach --no-recreate --wait
