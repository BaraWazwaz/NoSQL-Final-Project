#!/usr/bin/env bash
# Prepare the containers: create containers/.env when it is missing and download the images. Starts nothing.
cd "$(dirname "$0")/.." || exit 1
[ -s .env ] || cp .env.example .env
docker compose pull
