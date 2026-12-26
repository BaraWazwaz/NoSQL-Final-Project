#!/usr/bin/env bash
# Install the frontend's packages.
cd "$(dirname "$0")/.." || exit 1
npm install --legacy-peer-deps
