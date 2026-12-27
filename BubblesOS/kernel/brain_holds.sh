#!/data/data/com.termux/files/usr/bin/bash
# Script 42: list every hold/gate on the Brain. READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== BRAIN HOLDS ====="
date
echo "-- env switches read by brain/wallet code --"
grep -rhoE 'env\.[A-Z_]+|this\.env\.[A-Z_]+' \
  "$Q/workers/infinity-brain-clock" "$Q/workers/unified-wallet" \
  --include='*.js' --include='*.mjs' 2>/dev/null \
  | sed 's/.*env\.//' | sort -u
echo "-- hold/blocked/disabled language --"
grep -rniE 'hold|blocked|disabled|not_enabled|unavailable|approval_required|owner.*required' \
  "$Q/workers/infinity-brain-clock" --include='*.js' --include='*.mjs' \
  --include='*.md' 2>/dev/null | grep -v node_modules | head -40
echo "===== BRAIN HOLDS COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_holds.txt"
