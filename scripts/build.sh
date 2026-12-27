#!/usr/bin/env bash
# Build what is not built yet: the containers (empty) and the frontend (TypeScript compiled into JavaScript). Run setup.sh first.
cd "$(dirname "$0")/.." || exit 1
for part in containers frontend; do ./$part/scripts/build.sh || exit 1; done
