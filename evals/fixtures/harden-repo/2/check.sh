#!/usr/bin/env bash
# Tests plus the import-layer check.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m unittest discover -s tests
python3 tools/check_layers.py
