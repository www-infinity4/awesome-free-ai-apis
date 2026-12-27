#!/data/data/com.termux/files/usr/bin/bash
# Script 37: audit wallet/bits/gits/brain/toolbox wiring. READ-ONLY.
set -u
{
echo "===== BUBBLES AUDIT ====="
date
for term in 'bubble.bits' 'bubbleBits' 'wallet' 'GIT' 'toolbox' 'brain' 'notification' 'serviceWorker' 'beforeinstallprompt' 'MediaRecorder'; do
  echo "-- $term --"
  grep -rli "$term" "$HOME/QuantaPhi" --include='*.mjs' --include='*.js' \
    --include='*.html' --include='*.md' 2>/dev/null \
    | grep -v node_modules | head -8
done
echo "-- apk files --"
find "$HOME" -maxdepth 4 -name '*.apk' 2>/dev/null | head -10
echo "===== BUBBLES AUDIT COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/bubbles_audit.txt"
