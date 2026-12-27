#!/usr/bin/env bash
set -u
echo "=== BUILDER ON DEC26 $(date) ==="
cd "$HOME/QuantaPhi" || { echo "BLOCKED no QuantaPhi"; exit 1; }
git fetch origin main 2>&1 | tail -n 3
git log --oneline -3
if [ -f brain/bubbles_color_builder.py ]; then echo "builder found"; else echo "BLOCKED builder not in checkout - pull main first"; fi
python3 brain/bubbles_color_builder.py --help 2>&1 | head -n 40
echo "VERDICT INSPECT-DONE builder-on - paste whole output"
