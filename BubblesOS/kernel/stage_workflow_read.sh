#!/data/data/com.termux/files/usr/bin/bash
# Script 59: brain stage/deploy workflow. READ-ONLY.
set -u
Q="$HOME/QuantaPhi/.github/workflows"
{
echo "===== STAGE WORKFLOW READ ====="
date
head -80 "$Q/brain-clock-stage-verified.yml"
grep -n 'on:\|workflow_dispatch\|push:\|branches' "$Q/brain-clock-stage-verified.yml" | head
echo "===== STAGE WORKFLOW READ COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/stage_workflow_read.txt"
