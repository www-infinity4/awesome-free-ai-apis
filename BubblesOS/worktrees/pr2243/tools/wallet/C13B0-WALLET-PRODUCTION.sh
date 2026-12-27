#!/usr/bin/env bash
set -euo pipefail
umask 077
export PYTHONDONTWRITEBYTECODE=1
cd ~
trap 'printf "\nWallet setup stopped at line %s. No success or balance was assumed.\n" "$LINENO" >&2' ERR
for cmd in git gh python3 node; do
  if ! command -v "$cmd" >/dev/null 2>&1; then
    if ! command -v pkg >/dev/null 2>&1; then
      printf 'Missing command: %s\n' "$cmd" >&2; exit 1
    fi
    case "$cmd" in python3) package=python;; node) package=nodejs-lts;; *) package="$cmd";; esac
    pkg install -y "$package"
  fi
done
node -e 'if(Number(process.versions.node.split(".")[0])<24)throw Error("Node 24 or newer is required")'
gh auth status >/dev/null 2>&1 || { printf 'GitHub CLI is not signed in on this phone. Existing gh authentication is required.\n' >&2; exit 1; }
test "$(gh api user --jq .login)" = www-infinity4 || { printf 'Use the existing www-infinity4 GitHub session.\n' >&2; exit 1; }
source_ref="${C13B0_SOURCE_REF:-feat/c13b0-production-wallet-1296}"
case "$source_ref" in *[!a-zA-Z0-9_./-]*|'') printf 'Invalid source ref\n' >&2; exit 1;; esac
task_dir=$(mktemp -d "$HOME/.infinity-wallet-source.XXXXXXXX")
git clone --filter=blob:none --no-checkout https://github.com/www-infinity4/QuantaPhi.git "$task_dir/source"
cd "$task_dir/source"
git fetch --depth 1 origin "$source_ref"
git checkout --detach FETCH_HEAD
mkdir -p "$HOME/.infinity/wallet-production"
log="$HOME/.infinity/wallet-production/checks-$(date -u +%Y%m%dT%H%M%SZ).log"
if ! node --test test/wallet-production-credit.test.mjs test/bubbles-iteration-credit.test.mjs test/brain-iteration-credit.test.mjs test/bubbles-current-memory.test.cjs test/bubbles-bits.test.mjs test/bubbles-bit-session.test.mjs test/bubbles-live-bits.test.mjs test/bot-work-credit.test.mjs test/unified-wallet-account-isolation.test.cjs test/bubbles-tools.test.mjs test/bubbles-owner-tools-webview.test.cjs test/bubbles-customer-outbox.test.cjs >"$log" 2>&1; then
  cat "$log"; exit 1
fi
tail -n 8 "$log"
python3 -m unittest discover -s tools/wallet -p 'test_production_deploy.py' -v
if [ "${1:-}" != --stage ]; then
  git fetch origin main
  for file in bubbles-ai.js cloud-wallet-client.js; do
    if ! git diff --quiet HEAD origin/main -- "$file"; then
      printf 'Source tested. Production needs the reviewed wallet PR merged and published first. Existing balances and live services were preserved.\n' >&2
      exit 3
    fi
  done
fi
python3 tools/wallet/deploy_production.py "$@"
