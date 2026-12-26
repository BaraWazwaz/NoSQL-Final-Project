#!/usr/bin/env bash
# Write openapi.json (for generating a typed frontend client).
cd "$(dirname "$0")/.." || exit 1
. scripts/env.sh
poetry run python -c "import json; from app.main import app; json.dump(app.openapi(), open('openapi.json', 'w'), indent=2, ensure_ascii=False)" && echo "wrote openapi.json"
