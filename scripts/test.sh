#!/usr/bin/env bash
# Start the containers, then run the backend tests, which also use Redis and InfluxDB. Arguments go to pytest.
cd "$(dirname "$0")/.." || exit 1
./containers/scripts/setup.sh || exit 1
(cd backend && ./scripts/test.sh "$@")
