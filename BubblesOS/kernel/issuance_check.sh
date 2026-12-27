#!/data/data/com.termux/files/usr/bin/bash
# Script 45: why does Brain never issue credits? READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== ISSUANCE CHECK ====="
date
echo "-- iteration-credit eligibility --"
sed -n '1,140p' "$Q/workers/infinity-brain-clock/iteration-credit.mjs"
echo "-- bubbles-bits eligibility --"
sed -n '1,60p' "$Q/workers/infinity-brain-clock/bubbles-bits.mjs"
echo "===== ISSUANCE CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/issuance_check.txt"
