#!/usr/bin/env bash
# Load the sample data into the databases the backend uses; asks whether Firestore (cloud) gets it too, or pass `-y` / `-n`.
cd "$(dirname "$0")/.." || exit 1
./backend/scripts/seed.sh "$@"
