#!/data/data/com.termux/files/usr/bin/bash
# Script 20: rest of quanta-build + omni grow/work/watch. READ-ONLY.
set -u
S0="$HOME/OmniGrow/s0-build-source/scripts/omni"
{
echo "===== S0 READ 2 ====="
date
echo "-- quanta-build.py lines 80-118 --"
sed -n '80,118p' "$S0/quanta-build.py"
for f in grow.py work.py watch.py phi.py; do
  echo "-- $f: $(wc -l < "$S0/$f" 2>/dev/null) lines, head 25 --"
  head -25 "$S0/$f" 2>/dev/null
done
echo "-- s0-bubbles-check.sh --"
cat "$S0/s0-bubbles-check.sh" 2>/dev/null | head -40
echo "-- tools available? --"
command -v esbuild prettier node python3
ls "$HOME/QuantaPhi/node_modules/.bin" 2>/dev/null | head -20
echo "-- QuantaPhi clean? --"
git -C "$HOME/QuantaPhi" status --porcelain | head -10
echo "===== S0 READ 2 COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/s0_read2.txt"
