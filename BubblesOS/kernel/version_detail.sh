#!/data/data/com.termux/files/usr/bin/bash
# Script 66: compare latest vs deployed version bindings. READ-ONLY.
set -u
{
echo "===== VERSION DETAIL ====="
date
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import json, os, urllib.request
TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
def get(path):
    req = urllib.request.Request(
        f'https://api.cloudflare.com/client/v4/accounts/{ACCT}{path}',
        headers={'Authorization': f'Bearer {TOKEN}'})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())
v = get('/workers/scripts/infinity-brain-clock/versions')
for x in v['result']['items'][:2]:
    d = get(f"/workers/scripts/infinity-brain-clock/versions/{x['id']}")
    res = d.get('result') or {}
    bindings = res.get('resources', {}).get('bindings') or []
    print(x['id'][:8], 'bindings', sorted(b.get('name') for b in bindings))
    print('  handlers', res.get('handlers'))
PYEOF
echo "===== VERSION DETAIL COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/version_detail.txt"
