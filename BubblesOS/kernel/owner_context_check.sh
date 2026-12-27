#!/data/data/com.termux/files/usr/bin/bash
# Script 47: why owner context unavailable + action failed. READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== OWNER CONTEXT CHECK ====="
date
grep -rn 'Owner context unavailable\|owner_context\|personal_context' \
  "$Q/workers/infinity-brain-clock/" "$Q/bubbles-ai.js" 2>/dev/null | head -20
echo "-- direct action routing --"
grep -rn 'could not identify the right card\|card source' "$Q" \
  --include='*.js' --include='*.mjs' 2>/dev/null | grep -v node_modules | head -10
echo "===== OWNER CONTEXT CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/owner_context_check.txt"
