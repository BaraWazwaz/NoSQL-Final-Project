#!/usr/bin/env bash
# Which containers exist, and whether they run and are healthy.
cd "$(dirname "$0")/.." || exit 1
docker compose ps --all
