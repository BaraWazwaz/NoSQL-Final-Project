#!/usr/bin/env bash
# Load the sample data into the databases the backend is set up to use (the containers must run).
cd "$(dirname "$0")/.." || exit 1
./backend/scripts/seed.sh
