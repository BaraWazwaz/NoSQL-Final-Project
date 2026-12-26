#!/usr/bin/env bash
# Build what is not built yet: the containers (empty) and the frontend. What exists, with its data, stays. Run setup.sh first.
cd "$(dirname "$0")/.." || exit 1
./containers/scripts/build.sh && ./frontend/scripts/build.sh
