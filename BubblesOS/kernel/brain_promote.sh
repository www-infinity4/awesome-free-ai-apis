#!/data/data/com.termux/files/usr/bin/bash
# Script 62: promote latest Brain version to 100% traffic.
set -u
{
echo "===== BRAIN PROMOTE ====="
date
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import json, os, urllib.request, urllib.error
TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
def api(method, path, body=None):
    req = urllib.request.Request(
        f'https://api.cloudflare.com/client/v4/accounts/{ACCT}{path}',
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization': f'Bearer {TOKEN}',
                 'Content-Type': 'application/json'}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')
_, v = api('GET', '/workers/scripts/infinity-brain-clock/versions')
latest = v['result']['items'][0]['id']
print('latest version', latest[:8])
status, out = api('POST',
    '/workers/scripts/infinity-brain-clock/deployments',
    {'strategy': 'percentage',
     'versions': [{'version_id': latest, 'percentage': 100}]})
print('deploy HTTP', status, json.dumps(out)[:400])
PYEOF
echo "===== BRAIN PROMOTE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_promote.txt"
