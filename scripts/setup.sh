#!/usr/bin/env bash
# Install everything the project needs: the packages of the backend and the frontend, the container images, and the .env files.
cd "$(dirname "$0")/.." || exit 1
./backend/scripts/setup.sh && ./frontend/scripts/setup.sh && ./containers/scripts/setup.sh
