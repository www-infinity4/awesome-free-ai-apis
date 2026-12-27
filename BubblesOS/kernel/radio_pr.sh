#!/data/data/com.termux/files/usr/bin/bash
# Script 102: create + merge radio PR.
set -u
{
echo "===== RADIO PR ====="
date
cd "$HOME/QuantaPhi"
gh pr create --head infinity-radio-shuffle \
  --title "Infinity Radio shuffle continual play" \
  --body "Shuffle 5-track 90s alt-rock rotation, ended->random next, error skip, visibility resume, wake-lock on tap."
gh pr merge infinity-radio-shuffle --squash --delete-branch
git checkout main
git pull --ff-only
grep -c "Infinity Radio: shuffle" index.html
echo "===== RADIO PR COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/radio_pr.txt"
