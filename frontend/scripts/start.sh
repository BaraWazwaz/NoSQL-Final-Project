#!/usr/bin/env bash
# Run the built frontend at http://localhost:3000.
cd "$(dirname "$0")/.." || exit 1
if [ ! -f .next/BUILD_ID ]; then
  echo "The frontend is not built. Run frontend/scripts/build.sh first." >&2
  exit 1
fi
exec npm run start
