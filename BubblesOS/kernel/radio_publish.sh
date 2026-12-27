#!/data/data/com.termux/files/usr/bin/bash
# Script 101: restore test files, commit radio patch, push branch, PR.
set -u
{
echo "===== RADIO PUBLISH ====="
date
for d in "$HOME/QuantaPhi" "$HOME/Omni-Traffic-Recovery"; do
  t="$d/test/oracle-radio-media-placement.test.mjs"
  if [ -f "$t.radio-backup" ]; then cp "$t.radio-backup" "$t"; echo "restored test $d"; fi
done
cd "$HOME/QuantaPhi"
git status --short
git diff --stat
git checkout -B infinity-radio-shuffle
git add index.html
git commit -m "Infinity Radio shuffle continual play" || true
git push -u origin infinity-radio-shuffle
if command -v gh >/dev/null; then
  gh pr create --title "Infinity Radio shuffle continual play" \
    --body "Shuffle 5-track 90s alt-rock rotation, ended->random next, error skip, visibility resume, wake-lock on tap. Backup index.html.radio-backup kept local." || true
else
  echo "gh not found; branch pushed, open PR in browser"
fi
echo "===== RADIO PUBLISH COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/radio_publish.txt"
