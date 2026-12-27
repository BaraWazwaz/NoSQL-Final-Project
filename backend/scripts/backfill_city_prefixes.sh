#!/usr/bin/env bash
# One time, for a Firestore that already holds sites and guesthouses: re-saves them so the city filter finds them.
cd "$(dirname "$0")/.." || exit 1
. scripts/env.sh
poetry run python -m app.seed.backfill_city_prefixes
