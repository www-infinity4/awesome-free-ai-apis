#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 13: identify the actual color builder program.
# READ-ONLY. Runs no builder code.
set -u
{
echo "===== BUILDER IDENTIFY ====="
date
echo "-- ~/.omni-builder --"
ls -la "$HOME/.omni-builder" 2>/dev/null | head -30
echo "-- Omni-Traffic-Recovery/scripts/bubbles-builder --"
ls -la "$HOME/Omni-Traffic-Recovery/scripts/bubbles-builder" 2>/dev/null | head -30
file "$HOME/Omni-Traffic-Recovery/scripts/bubbles-builder" 2>/dev/null
echo "-- color builder docs (first 40 lines each) --"
for doc in "$HOME/Moltnook/docs/BUBBLES-COLOR-GPT-BUILDER.md" \
           "$HOME/QuantaPhi/docs/BUBBLES-GPT-BUILDER-ROUTING.md" \
           "$HOME/C13B0/docs/INFINITY_AUTO_BUILDER.md"; do
  echo "### $doc"
  head -40 "$doc" 2>/dev/null
done
echo "-- newest OmniGrow build dirs --"
ls -ldt "$HOME"/OmniGrow/build-* 2>/dev/null | head -10
echo "-- newest .infinity color workspaces --"
ls -ldt "$HOME"/.infinity/*/ 2>/dev/null | head -15
echo "-- crontab / scheduled jobs --"
crontab -l 2>/dev/null || echo "no crontab"
ls "$HOME/.termux/boot" 2>/dev/null || echo "no termux boot scripts"
echo "-- ticket count --"
ls "$HOME/QuantaPhi/work/unfinished"/TICKET-*.md 2>/dev/null | wc -l
head -30 "$HOME/QuantaPhi/work/unfinished/INDEX.md" 2>/dev/null
echo "-- Avatar AI / Complete Me AI locations --"
find "$HOME" -maxdepth 3 \( -iname '*avatar*' -o -iname '*complete*me*' \) \
  -not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null | head -20
echo "===== BUILDER IDENTIFY COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/builder_identify.txt"
