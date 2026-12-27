#!/data/data/com.termux/files/usr/bin/bash
# Script 24: find QuantaPhi-P0-audit and the advanced system. READ-ONLY.
set -u
{
echo "===== P0 FIND ====="
date
ls -la "$HOME/QuantaPhi-P0-audit" 2>/dev/null | head -40 || echo "no ~/QuantaPhi-P0-audit"
echo "-- P0 anywhere --"
find "$HOME" -maxdepth 3 -iname '*P0*' -not -path '*/node_modules/*' 2>/dev/null | head -30
echo "-- newest top-level dirs --"
ls -ldt "$HOME"/*/ 2>/dev/null | head -20
echo "-- asset-audit receipts --"
find "$HOME" -maxdepth 4 -name 'asset-audit.json' 2>/dev/null | head -10
echo "===== P0 FIND COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/p0_find.txt"
