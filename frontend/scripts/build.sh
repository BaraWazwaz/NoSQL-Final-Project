#!/usr/bin/env bash
# Build the frontend for production (into .next). Does nothing when it is built already: delete .next, or run reset.sh, to build again.
cd "$(dirname "$0")/.." || exit 1
if [ -f .next/BUILD_ID ]; then
  echo "The frontend is built already."
  exit 0
fi
npm run build
