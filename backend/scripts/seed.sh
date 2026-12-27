#!/usr/bin/env bash
# Loads the sample data into InfluxDB and ChromaDB, always (the containers must run). Firestore is cloud and shared, so its documents are
# only written when you say so: asked here; `-y` says yes and `-n` says no without asking. (Neither start.sh nor dev.sh ever writes sample data to Firestore.)
cd "$(dirname "$0")/.." || exit 1
. scripts/env.sh
firestore=
case "$1" in
  -y) firestore=--firestore ;;
  -n) ;;
  *) read -r -p "Seed Firestore (cloud, shared) too? (y/N): " answer
     [[ "$answer" =~ ^[Yy]$ ]] && firestore=--firestore ;;
esac
poetry run python -m app.seed $firestore
