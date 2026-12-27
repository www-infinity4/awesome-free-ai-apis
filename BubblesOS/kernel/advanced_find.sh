#!/data/data/com.termux/files/usr/bin/bash
# Script 25: find the advanced system that ran. READ-ONLY.
set -u
{
echo "===== ADVANCED FIND ====="
date
for d in bubbles-terminal cf_local bin BodyRoom bubbles-agent-a; do
  echo "-- ~/$d --"
  ls -la "$HOME/$d" 2>/dev/null | head -20
done
echo "-- local-bubbles startup log tail --"
ls "$HOME/.infinity/local-bubbles.FNOTuD" 2>/dev/null
tail -30 "$HOME/.infinity/local-bubbles.FNOTuD/startup09.log" 2>/dev/null
echo "-- newest files Dec 13-14 outside known dirs --"
find "$HOME" -maxdepth 2 -type f -newermt '2026-12-13' \
  -not -path '*/BubblesOS/*' -not -path '*/OmniGrow/*' \
  -not -path '*/storage/*' 2>/dev/null | head -40
echo "===== ADVANCED FIND COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/advanced_find.txt"
