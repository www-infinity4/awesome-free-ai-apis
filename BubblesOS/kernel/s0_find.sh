#!/data/data/com.termux/files/usr/bin/bash
# Script 18: find the actual Omni S0 program. READ-ONLY.
set -u
{
echo "===== S0 FIND ====="
date
echo "-- omni-current --"
ls -la "$HOME/.infinity/omni-current" 2>/dev/null | head -30
echo "-- s0-build-source scripts --"
find "$HOME/OmniGrow/s0-build-source" -maxdepth 2 \
  \( -name '*.py' -o -name '*.mjs' -o -name '*.js' -o -name '*.sh' -o -name 'package.json' \) \
  -not -path '*/node_modules/*' 2>/dev/null | head -30
echo "-- files mentioning Omni S0 / S0 builder --"
grep -rliE 'omni.?s0|s0.?builder|s0-build' \
  "$HOME/OmniGrow" "$HOME/.infinity/omni-current" "$HOME/QuantaPhi/docs" \
  "$HOME/Moltnook/docs" --include='*.md' --include='*.py' --include='*.mjs' \
  --include='*.js' --include='*.sh' --include='*.json' 2>/dev/null \
  | grep -v node_modules | head -30
echo "-- newest files in OmniGrow (Dec 13 run) --"
find "$HOME/OmniGrow" -maxdepth 2 -type f -newermt '2026-12-13' \
  -not -path '*/node_modules/*' 2>/dev/null | head -30
echo "-- OmniSocket (socket.html was in omni-builder) --"
ls -la "$HOME/OmniSocket" 2>/dev/null | head -15
grep -oE '<title>[^<]*</title>' "$HOME/OmniSocket/socket.html" 2>/dev/null | head -3
echo "===== S0 FIND COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/s0_find.txt"
