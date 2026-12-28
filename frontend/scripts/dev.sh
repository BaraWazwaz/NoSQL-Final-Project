#!/usr/bin/env bash
# Run the TypeScript source at http://localhost:3000: it updates when a file changes.
cd "$(dirname "$0")/.." || exit 1
exec npm run dev
