#!/data/data/com.termux/files/usr/bin/bash
# Script 22: get S0 build tools, rerun full cycle.
set -u
TOOLS="$HOME/BubblesOS/tools/node_modules/.bin"
{
echo "===== S0 TOOLS ====="
date
echo "-- existing esbuild/prettier anywhere --"
find "$HOME" -maxdepth 5 \( -name esbuild -o -name prettier \) \
  -path '*node_modules/.bin*' 2>/dev/null | head -10
if [ ! -x "$TOOLS/esbuild" ] || [ ! -x "$TOOLS/prettier" ]; then
  echo "-- installing esbuild + prettier into ~/BubblesOS/tools --"
  mkdir -p "$HOME/BubblesOS/tools"
  npm install --prefix "$HOME/BubblesOS/tools" --no-audit --no-fund \
    --ignore-scripts esbuild@0.25.12 prettier@3.6.2 2>&1 | tail -5
fi
ls -la "$TOOLS" 2>/dev/null | head -10
echo "===== RUN S0 FULL CYCLE ====="
python3 "$HOME/BubblesOS/brain/s0/quanta-build.py" \
  --repo "$HOME/QuantaPhi" --tools "$TOOLS"
echo "exit code: $?"
ls -lt "$HOME/OmniGrow/builds" | head -4
echo "===== S0 TOOLS COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/s0_tools.txt"
