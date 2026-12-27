#!/data/data/com.termux/files/usr/bin/bash
# Script 58: how does Brain worker deploy? READ-ONLY.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== DEPLOY PATH CHECK ====="
date
grep -rln 'infinity-brain-clock' "$Q/.github/workflows/" | head
grep -rn 'wrangler deploy\|workers/scripts' "$Q/.github/workflows/" 2>/dev/null | head -10
ls "$Q/workers/infinity-brain-clock/" | grep -i 'wrangler\|toml\|json'
cat "$Q/workers/infinity-brain-clock/wrangler.toml" 2>/dev/null | head -30
echo "===== DEPLOY PATH CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/deploy_path_check.txt"
