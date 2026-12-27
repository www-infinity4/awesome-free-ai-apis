#!/data/data/com.termux/files/usr/bin/bash
# Script 51: identity + fetch + rebase patch onto current main + push.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== ROUTING PUSH 2 ====="
date
cd "$Q"
git config user.name "Kris Watson"
git config user.email "www-infinity4@users.noreply.github.com"
git stash push -m routing-fix -- bubbles-ai.js
git fetch --unshallow origin main 2>/dev/null || git fetch origin main
git reset --hard origin/main
git stash pop || { echo "STASH CONFLICT - stop, paste output"; exit 1; }
node --check bubbles-ai.js && echo "syntax OK"
git add bubbles-ai.js
git commit -m "Bubbles: owner-named repository goes direct, no card-source refusal"
git push origin main
git log --oneline -1
echo "===== ROUTING PUSH 2 COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/routing_push2.txt"
