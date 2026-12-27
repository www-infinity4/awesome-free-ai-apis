#!/data/data/com.termux/files/usr/bin/bash
# Script 29: read brain starter scripts. READ-ONLY, no token values.
set -u
{
echo "===== BRAIN START READ ====="
date
echo "-- mesh93/fresh-local.sh --"
cat "$HOME/.infinity/mesh93/fresh-local.sh" 2>/dev/null
echo "-- mesh91/local-start.sh --"
cat "$HOME/.infinity/mesh91/local-start.sh" 2>/dev/null
echo "-- mesh-fresh-private exists? (names only) --"
ls -la "$HOME/.infinity/mesh-fresh-private" 2>/dev/null | head -15
echo "===== BRAIN START READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_start_read.txt"
