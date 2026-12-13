#!/usr/bin/env bash
# Builds the two .npz files from their text sources, then removes the sources.
set -euo pipefail
python3 _build_npz.py
rm -f _build_npz.py _model.json _eval.txt
