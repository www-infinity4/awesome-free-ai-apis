#!/usr/bin/env bash
set -u
echo "=== PULL15 DEC25 $(date) ==="
cd "$HOME/QuantaPhi" && git pull --ff-only 2>&1 | tail -n 6; git log --oneline -2
ls -lh "$HOME/omni-index-lab"/*.db 2>/dev/null || echo "no lab db found"
echo "VERDICT INSPECT-DONE pull15 - paste whole output"
