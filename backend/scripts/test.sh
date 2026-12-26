#!/usr/bin/env bash
# ./scripts/test.sh                            all tests (those that need Redis or InfluxDB are skipped when they are not running)
# ./scripts/test.sh tests/contract -k cache    any pytest arguments
cd "$(dirname "$0")/.." || exit 1
. scripts/env.sh
poetry run pytest "$@"
