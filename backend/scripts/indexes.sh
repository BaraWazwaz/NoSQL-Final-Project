#!/usr/bin/env bash
# Creates the Firestore indexes of backend/firestore.indexes.json in the project of FIRESTORE_PROJECT_ID.
# Needs the Firebase CLI (npx downloads it) and an account that may create indexes: the service account needs the
# role "Cloud Datastore Index Admin", or run `npx firebase-tools login` first and use your own account.
set -euo pipefail
cd "$(dirname "$0")/.."
source scripts/env.sh
: "${FIRESTORE_PROJECT_ID:?set FIRESTORE_PROJECT_ID in backend/.env}"
cd ..
npx --yes firebase-tools@13 deploy --only firestore:indexes --project "$FIRESTORE_PROJECT_ID"
