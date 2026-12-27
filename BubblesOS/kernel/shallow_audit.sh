#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 5: shallow-clone audit. READ-ONLY. No network.
# A shallow repo's bundle is NOT standalone: parents are missing.
# This finds every repo that must be unshallowed (exported fully)
# before GitHub disconnection is safe.
set -u
BUBBLES_HOME="${BUBBLES_HOME:-$HOME/BubblesOS}"
cd "$BUBBLES_HOME" || exit 1
{
echo "===== BUBBLES SHALLOW AUDIT ====="
date
SHALLOW=0; FULL=0; TOTAL=0
for path in "$HOME"/*/; do
  [ -d "$path/.git" ] || continue
  name="$(basename "$path")"
  TOTAL=$((TOTAL+1))
  if [ -f "$path/.git/shallow" ]; then
    state="SHALLOW"; SHALLOW=$((SHALLOW+1))
  else
    state="full"; FULL=$((FULL+1))
  fi
  commits="$(git -C "$path" rev-list --count HEAD 2>/dev/null || echo '?')"
  remotes="$(git -C "$path" remote 2>/dev/null | wc -l)"
  head="$(git -C "$path" rev-parse --short HEAD 2>/dev/null || echo none)"
  echo "$state $name commits=$commits remotes=$remotes head=$head"
done
echo "----- nested repos in large directories -----"
for base in OmniGrow c13b0-quantaphi OmniSocket; do
  find "$HOME/$base" -maxdepth 4 -type d -name .git 2>/dev/null | while read -r gitdir; do
    repo="$(dirname "$gitdir")"
    if [ -f "$gitdir/shallow" ]; then state="SHALLOW"; else state="full"; fi
    commits="$(git -C "$repo" rev-list --count HEAD 2>/dev/null || echo '?')"
    echo "$state $repo commits=$commits"
  done
done
echo "===== SUMMARY ====="
echo "top-level repos: $TOTAL  shallow: $SHALLOW  full: $FULL"
echo "Shallow repos need: git fetch --unshallow (export while origin"
echo "still exists), then rebundle and restore-test. Do NOT disconnect"
echo "GitHub until shallow count is 0 or history loss is accepted."
echo "===== SHALLOW AUDIT COMPLETE ====="
} | tee "$BUBBLES_HOME/logs/shallow_audit.txt"
