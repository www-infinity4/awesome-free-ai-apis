#!/data/data/com.termux/files/usr/bin/bash
# Script 60: production Brain deploy path. READ-ONLY.
set -u
Q="$HOME/QuantaPhi/.github/workflows"
{
echo "===== PROD DEPLOY FIND ====="
date
grep -rln 'deploy.*infinity-brain-clock\|infinity-brain-clock.*deploy\|brain.*production.*deploy' "$Q" | head
ls "$Q" | grep -i 'brain.*deploy\|deploy.*brain\|release'
grep -rn 'wrangler deploy' "$Q" | head -10
echo "===== PROD DEPLOY FIND COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/prod_deploy_find.txt"
