#!/data/data/com.termux/files/usr/bin/bash
# Script 34: find Lee worker via wrangler (your CF login). READ-ONLY.
set -u
{
echo "===== LEE FIND ====="
date
command -v wrangler || ls "$HOME/BubblesOS/tools/node_modules/.bin" 2>/dev/null
if ! command -v wrangler >/dev/null; then
  echo "-- installing wrangler into ~/BubblesOS/tools --"
  npm install --prefix "$HOME/BubblesOS/tools" --no-audit --no-fund \
    --ignore-scripts wrangler@4 2>&1 | tail -3
  export PATH="$HOME/BubblesOS/tools/node_modules/.bin:$PATH"
fi
wrangler --version
echo "-- whoami (login if needed: follow the browser prompt) --"
wrangler whoami 2>&1 | head -20
echo "===== LEE FIND COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/lee_find.txt"
