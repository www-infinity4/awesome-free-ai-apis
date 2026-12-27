#!/data/data/com.termux/files/usr/bin/bash
# Script 64: merge PR 2293, watch stage workflow.
set -u
{
echo "===== ERROR DETAIL MERGE ====="
date
gh pr merge 2293 --repo www-infinity4/QuantaPhi --squash \
  || { echo "merge blocked"; exit 1; }
sleep 5
gh run list --repo www-infinity4/QuantaPhi \
  --workflow brain-clock-stage-verified.yml --limit 1
echo "===== ERROR DETAIL MERGE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/error_detail_merge.txt"
