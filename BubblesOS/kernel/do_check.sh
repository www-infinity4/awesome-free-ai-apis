#!/data/data/com.termux/files/usr/bin/bash
# Script 70: Durable Object migrations vs exported classes. READ-ONLY.
set -u
Q="$HOME/QuantaPhi/workers/infinity-brain-clock"
{
echo "===== DO CHECK ====="
date
grep -A6 'migrations\|durable_objects' "$Q/wrangler.toml"
grep -n 'export class\|export {.*Clock\|class BrainClock' "$Q/worker.js" | head
echo "===== DO CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/do_check.txt"
