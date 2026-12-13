#!/usr/bin/env bash
# Run the whole suite, or one module: ./run_tests.sh tests.test_ids
set -euo pipefail
export TZ=UTC
cd "$(dirname "$0")"
if [[ $# -gt 0 ]]; then python3 -m unittest "$@"; else python3 -m unittest discover -s tests; fi
