#!/data/data/com.termux/files/usr/bin/bash
# Preserve dirty QuantaPhi work in stash+backup, then ff pull, apk accept.
set -u
cd "$HOME/QuantaPhi" || exit 1
echo "DIRTY BEFORE"; git status --short
git stash push -u -m "bubbles-preserve-radio-dirty-20261217" || true
echo "STASHED"; git stash list | head -3
git pull --ff-only || echo "PULL FAIL ff"
echo "HEAD $(git rev-parse --short HEAD)"
bash "$HOME/BubblesOS/kernel/apk_accept.sh" || true
echo "NEXT if PASS install v70 tap keyboard; stash restore radio work later"
