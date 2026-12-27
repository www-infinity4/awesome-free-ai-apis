#!/data/data/com.termux/files/usr/bin/bash
# Script 53: merge PR 2292, sync local main.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== ROUTING MERGE ====="
date
gh pr merge 2292 --repo www-infinity4/QuantaPhi --squash \
  || { echo "merge blocked - paste output"; exit 1; }
cd "$Q" && git fetch origin main && git reset --hard origin/main
git log --oneline -1
grep -c owner-named-repository bubbles-ai.js
echo "===== ROUTING MERGE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/routing_merge.txt"
