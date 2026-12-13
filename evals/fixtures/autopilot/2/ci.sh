#!/usr/bin/env bash
# The whole CI for this repository.
set -euo pipefail
cd "$(dirname "$0")"
python3 -m unittest discover -s tests
