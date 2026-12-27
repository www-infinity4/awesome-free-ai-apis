#!/data/data/com.termux/files/usr/bin/bash
# Script 69: merge PR 2294, dispatch production deploy, watch.
set -u
{
echo "===== PROD DEPLOY RUN ====="
date
gh pr merge 2294 --repo www-infinity4/QuantaPhi --squash \
  || { echo "merge blocked"; exit 1; }
sleep 3
gh workflow run brain-prod-deploy.yml --repo www-infinity4/QuantaPhi
sleep 5
gh run list --repo www-infinity4/QuantaPhi \
  --workflow brain-prod-deploy.yml --limit 1
echo "===== PROD DEPLOY RUN COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/prod_deploy_run.txt"
