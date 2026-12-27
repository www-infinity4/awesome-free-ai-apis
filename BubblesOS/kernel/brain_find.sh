#!/data/data/com.termux/files/usr/bin/bash
# Script 28: find the brain server on port 18791. READ-ONLY.
set -u
LB=$(ls -d "$HOME"/.infinity/local-bubbles.* 2>/dev/null | head -1)
{
echo "===== BRAIN FIND ====="
date
echo "-- connector.mjs --"
cat "$LB/connector.mjs"
echo "-- files mentioning 18791 --"
grep -rl '18791' "$HOME/QuantaPhi/distributed-vault" "$HOME/.infinity" \
  --include='*.mjs' --include='*.js' --include='*.py' --include='*.sh' \
  --include='*.md' 2>/dev/null | grep -v node_modules | head -20
echo "===== BRAIN FIND COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_find.txt"
