#!/data/data/com.termux/files/usr/bin/bash
# Script 40: locate where bits/gits switches live. READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== FLAGS LOCATE ====="
date
echo "-- unified-wallet config files --"
ls -la "$Q/workers/unified-wallet" | head -30
find "$Q/workers/unified-wallet" "$Q/workers/infinity-brain-clock" \
  -maxdepth 1 -name 'wrangler*' -exec echo "== {} ==" \; -exec cat {} \; 2>/dev/null | head -80
echo "-- flag names in code (where switches are read) --"
grep -rnE 'BUBBLE_BITS_ENABLED|GITS_ENABLED' "$Q/workers" \
  --include='*.js' --include='*.mjs' 2>/dev/null | grep -v node_modules | head -20
echo "===== FLAGS LOCATE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/flags_locate.txt"
