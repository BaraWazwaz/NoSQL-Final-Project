#!/usr/bin/env bash
# Install everything the project needs: the packages of the backend and the frontend, the container images, and the .env files.
cd "$(dirname "$0")/.." || exit 1
for part in backend frontend containers; do ./$part/scripts/setup.sh || exit 1; done
