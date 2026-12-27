#!/data/data/com.termux/files/usr/bin/bash
# Script 61: Brain versions vs deployed. READ-ONLY.
set -u
{
echo "===== VERSIONS CHECK ====="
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
items = (v.get('result') or {}).get('items') or []
for x in items[:5]:
    print('version', x.get('id','')[:8], x.get('metadata',{}).get('created_on'))
d = get('/workers/scripts/infinity-brain-clock/deployments')
deps = (d.get('result') or {}).get('deployments') or []
for x in deps[:3]:
    print('deployment', x.get('id','')[:8], x.get('created_on'),
          [(ver.get('version_id','')[:8], ver.get('percentage'))
           for ver in x.get('versions',[])])
PYEOF
echo "===== VERSIONS CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/versions_check.txt"
