#!/usr/bin/env bash
set -u
echo "=== PULL14 DEC25 $(date) ==="
cd "$HOME/QuantaPhi" && git pull --ff-only 2>&1 | tail -n 6; git log --oneline -2
python3 -m pytest src/test/test_omni_index_lab.py -q 2>&1 | tail -n 8 || python3 -m unittest discover -s src/test -p 'test_omni_index_lab.py' 2>&1 | tail -n 8
echo "VERDICT INSPECT-DONE pull14 - paste whole output"
