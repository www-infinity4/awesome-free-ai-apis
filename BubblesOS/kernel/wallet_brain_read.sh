#!/data/data/com.termux/files/usr/bin/bash
# Script 38: read wallet/brain/notification wiring. READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== WALLET BRAIN READ ====="
date
wc -l "$Q/workers/unified-wallet/worker.js" \
  "$Q/workers/unified-wallet/bubble-bit-credit.mjs" \
  "$Q/brain-notifications.mjs" "$Q/bubbles-brain-actions.js" \
  "$Q/wallet-runtime.js" "$Q/bubbles-pwa.js" 2>/dev/null
for f in workers/unified-wallet/bubble-bit-credit.mjs brain-notifications.mjs bubbles-brain-actions.js; do
  echo "-- $f head 50 --"
  head -50 "$Q/$f" 2>/dev/null
done
echo "-- wallet routes/bindings --"
grep -nE 'fetch|route|D1|KV|R2|env\.|export' \
  "$Q/workers/unified-wallet/worker.js" 2>/dev/null | head -30
ls "$Q/workers/unified-wallet" 2>/dev/null
echo "===== WALLET BRAIN READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/wallet_brain_read.txt"
