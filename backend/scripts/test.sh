#!/usr/bin/env bash
# ./scripts/test.sh                              all tests against the in-memory implementations
# ./scripts/test.sh tests/contract -k cache      any pytest arguments
# CONTRACT_IMPLS=memory,redis ./scripts/test.sh tests/contract -k cache
cd "$(dirname "$0")/.." || exit 1
poetry run pytest "$@"
