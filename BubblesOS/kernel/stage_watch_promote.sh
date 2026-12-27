#!/data/data/com.termux/files/usr/bin/bash
# Script 65: wait stage run, then promote latest Brain version.
set -u
{
echo "===== STAGE WATCH PROMOTE ====="
date
gh run watch 49612053724 --repo www-infinity4/QuantaPhi --exit-status \
  || { echo "stage failed - paste output"; exit 1; }
bash "$HOME/BubblesOS/kernel/brain_promote.sh"
echo "===== STAGE WATCH PROMOTE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/stage_watch_promote.txt"
