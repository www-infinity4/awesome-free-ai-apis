#!/data/data/com.termux/files/usr/bin/bash
# Script 52: push branch + open PR (main is protected).
set -u
Q="$HOME/QuantaPhi"
{
echo "===== ROUTING PR ====="
date
cd "$Q"
git push origin HEAD:owner-named-repo-direct
if command -v gh >/dev/null; then
  gh pr create --repo www-infinity4/QuantaPhi \
    --head owner-named-repo-direct --base main \
    --title "Bubbles: owner-named repository goes direct" \
    --body "Named repo in request selects directly; no card-source discovery refusal. Owner-directed fix, syntax checked." \
    || echo "gh pr create failed - open PR from branch URL above"
else
  echo "Open PR: https://github.com/www-infinity4/QuantaPhi/compare/main...owner-named-repo-direct"
fi
echo "===== ROUTING PR COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/routing_pr.txt"
