#!/usr/bin/env bash
cd "$(dirname "$0")/.." || exit 1
poetry run uvicorn app.main:app --reload
