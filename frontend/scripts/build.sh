#!/usr/bin/env bash
# Type-checks the TypeScript and compiles it into JavaScript (into .next), which start.sh runs. dev.sh runs the TypeScript itself.
cd "$(dirname "$0")/.." || exit 1
npm run build
