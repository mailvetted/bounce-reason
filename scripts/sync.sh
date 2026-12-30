#!/bin/sh
# Copies README and LICENSE into both packages (the data is copied by build-data.py).
set -e
cd "$(dirname "$0")/.."
for d in js python; do cp README.md LICENSE "$d/"; done
