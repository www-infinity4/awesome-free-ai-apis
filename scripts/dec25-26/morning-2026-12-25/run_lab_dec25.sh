#!/usr/bin/env bash
set -u
echo "=== RUN LAB DEC25 $(date) ==="
cd "$HOME/QuantaPhi" && git pull --ff-only 2>&1 | tail -n 4
python3 src/omni_index_lab.py --help 2>&1 | head -n 30
echo "VERDICT INSPECT-DONE run-lab - paste whole output"
