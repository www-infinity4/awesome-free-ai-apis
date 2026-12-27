#!/data/data/com.termux/files/usr/bin/bash
# Script 68: add manual production deploy workflow, PR it.
set -u
Q="$HOME/QuantaPhi"
{
echo "===== PROD DEPLOY WORKFLOW ====="
date
cd "$Q"
git checkout -B brain-prod-deploy origin/main
cat > .github/workflows/brain-prod-deploy.yml <<'YMLEOF'
name: Robot Brain production deploy (owner manual)
on:
  workflow_dispatch:
permissions:
  contents: read
concurrency:
  group: unified-wallet-production
  cancel-in-progress: false
jobs:
  deploy:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
        with:
          ref: main
          persist-credentials: false
      - uses: actions/setup-node@v4
        with:
          node-version: '22'
      - name: Deploy Brain worker to production
        env:
          CLOUDFLARE_API_TOKEN: ${{ secrets.CLOUDFLARE_API_TOKEN }}
          CLOUDFLARE_ACCOUNT_ID: ${{ vars.CLOUDFLARE_ACCOUNT_ID || secrets.CLOUDFLARE_ACCOUNT_ID }}
        run: |
          npx --yes wrangler@4 deploy \
            --config workers/infinity-brain-clock/wrangler.toml
YMLEOF
git add .github/workflows/brain-prod-deploy.yml
git commit -m "Brain: owner manual production deploy workflow"
git push origin brain-prod-deploy
gh pr create --repo www-infinity4/QuantaPhi --head brain-prod-deploy \
  --base main --title "Brain: owner manual production deploy" \
  --body "Stage-only pipeline never served fixes; version promote API 500s. Manual dispatch deploys main via wrangler, keep_vars preserves secrets/bindings."
echo "===== PROD DEPLOY WORKFLOW COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/prod_deploy_workflow.txt"
