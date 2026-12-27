#!/data/data/com.termux/files/usr/bin/bash
# Script 39: are bits/gits flags + bindings configured? READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== WALLET FLAGS ====="
date
echo "-- flag references (names/values in config only) --"
grep -rnE 'BUBBLE_BITS_ENABLED|GITS_ENABLED' "$Q" \
  --include='*.toml' --include='*.json' --include='*.jsonc' \
  --include='*.md' 2>/dev/null | grep -v node_modules | head -20
echo "-- wrangler configs --"
find "$Q/workers" -maxdepth 3 -name 'wrangler*' 2>/dev/null | head -20
echo "-- unified-wallet config bindings --"
grep -rnE 'binding|database_name|BUBBLE_BITS|GITS' \
  "$Q/workers/unified-wallet" --include='*.toml' --include='*.json' \
  --include='*.jsonc' 2>/dev/null | head -30
echo "-- live wallet endpoint health --"
curl -s -m 15 -w '\nHTTP %{http_code}\n' \
  https://unified-wallet.marvaseater.workers.dev/v1/wallet/state | head -10
echo "===== WALLET FLAGS COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/wallet_flags.txt"
