#!/usr/bin/env bash
# Delete the built frontend and build it again.
cd "$(dirname "$0")/.." || exit 1
rm -rf .next
./scripts/build.sh
