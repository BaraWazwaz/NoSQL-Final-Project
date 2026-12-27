#!/usr/bin/env bash
# Delete the compiled frontend and compile it again.
cd "$(dirname "$0")/.." || exit 1
rm -rf .next && ./scripts/build.sh
