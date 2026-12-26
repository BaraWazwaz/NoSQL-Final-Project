#!/usr/bin/env bash
# Everything the project needs: the .env files, the backend and frontend packages, and the containers that do not exist yet.
cd "$(dirname "$0")/.." || exit 1
(cd backend && ./scripts/setup.sh) || exit 1
(cd frontend && npm install) || exit 1
./containers/scripts/setup.sh
