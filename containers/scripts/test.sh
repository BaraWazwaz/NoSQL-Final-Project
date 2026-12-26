#!/usr/bin/env bash
# Run the backend tests that talk to Redis and InfluxDB. Start the containers first with setup.sh; a skipped test means one is not reachable.
cd "$(dirname "$0")/../../backend" || exit 1
./scripts/test.sh tests/contract tests/test_redis_cache.py tests/test_influx_analytics.py -rs
