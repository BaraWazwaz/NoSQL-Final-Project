#!/usr/bin/env bash
# Run the compiled JavaScript (build.sh first) at http://localhost:3000.
cd "$(dirname "$0")/.." || exit 1
exec npm run start
