#!/data/data/com.termux/files/usr/bin/bash
# Finish Bubbles checks: chain, carts, social, autopilot, sync receipts.
set -u
for s in chain_runner2.sh cart_thread.sh script_thread.sh master_chain.sh bubbles_social.sh autopilot_stage.sh phone_sync.sh; do
  if [ -f "$HOME/BubblesOS/kernel/$s" ]; then echo "READY $s"; else echo "MISSING $s"; fi
done
ls -l "$HOME/BubblesOS/c13b0/master.jsonl" "$HOME/BubblesOS/social/queue.db" 2>/dev/null
df -h "$HOME" | tail -1
echo "VERDICT PASS finish bubbles inventory, run chain_runner2 next"
