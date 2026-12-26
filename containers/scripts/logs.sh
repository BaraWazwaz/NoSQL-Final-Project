#!/usr/bin/env bash
# Follow the logs of the containers, or of the ones named: logs.sh redis
cd "$(dirname "$0")/.." || exit 1
docker compose logs --follow "$@"
