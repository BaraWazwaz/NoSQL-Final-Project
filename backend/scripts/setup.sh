#!/usr/bin/env bash
# Install the backend's packages and create backend/.env when it is missing.
cd "$(dirname "$0")/.." || exit 1
[ -s .env ] || cp .env.example .env
poetry install
