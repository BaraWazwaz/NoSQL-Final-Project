#!/usr/bin/env bash
# Install dependencies and create backend/.env if missing. Run from anywhere.
cd "$(dirname "$0")/.." || exit 1
[ -s .env ] || cp .env.example .env
poetry install
