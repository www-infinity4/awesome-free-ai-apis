#!/data/data/com.termux/files/usr/bin/bash
# Script 19: read the Omni S0 builder entry points. READ-ONLY.
set -u
S0="$HOME/OmniGrow/s0-build-source"
{
echo "===== S0 READ ====="
date
wc -l "$S0/scripts/omni/quanta-build.py" "$S0/scripts/build.py" \
      "$S0/scripts/validate.py" "$S0/scripts/vortex_ai.py" 2>/dev/null
ls "$S0/scripts/omni" 2>/dev/null
echo "-- quanta-build.py head 80 --"
head -80 "$S0/scripts/omni/quanta-build.py" 2>/dev/null
echo "-- build.py head 60 --"
head -60 "$S0/scripts/build.py" 2>/dev/null
echo "-- entry points / colors / main --"
grep -nE 'def main|argparse|__main__|RED|GREEN|BLUE|PINK|PURPLE|ORANGE|color' \
  "$S0/scripts/omni/quanta-build.py" "$S0/scripts/build.py" 2>/dev/null | head -40
echo "===== S0 READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/s0_read.txt"
