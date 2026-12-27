#!/data/data/com.termux/files/usr/bin/bash
# Script 46: does the client send walletToken/bitContext? READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== CLIENT CONTEXT CHECK ====="
date
grep -rnE 'walletToken|bitContext|submittedMessageId' "$Q" \
  --include='*.js' --include='*.mjs' --include='*.html' 2>/dev/null \
  | grep -v node_modules | grep -v 'workers/infinity-brain-clock' | head -30
echo "-- brain side count --"
grep -rcE 'walletToken|bitContext' "$Q/workers/infinity-brain-clock/worker.js"
echo "===== CLIENT CONTEXT CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/client_context_check.txt"
