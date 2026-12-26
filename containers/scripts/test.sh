#!/usr/bin/env bash
# Run the backend tests that talk to Redis, InfluxDB and ChromaDB. The containers must run (start.sh); a skipped test means one is not reachable.
cd "$(dirname "$0")/../../backend" || exit 1
CHROMA_TEST_PORT="${CHROMA_PORT:-8001}" ./scripts/test.sh tests/contract tests/adapters -rs
