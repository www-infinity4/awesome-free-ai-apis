#!/data/data/com.termux/files/usr/bin/bash
# Script 50: commit + push routing fix only.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== ROUTING PUSH ====="
date
cd "$Q"
rm -f bubbles-ai.js.bak-routing
git add bubbles-ai.js
git commit -m "Bubbles: owner-named repository goes direct, no card-source refusal"
git push origin main
git log --oneline -1
echo "===== ROUTING PUSH COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/routing_push.txt"
