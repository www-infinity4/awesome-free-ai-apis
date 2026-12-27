#!/data/data/com.termux/files/usr/bin/bash
# Script 43: read current flags + deployment state both workers.
set -u
{
echo "===== FLAGS CHECK ====="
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
for worker in ['infinity-brain-clock', 'unified-wallet']:
    s = get(f'/workers/scripts/{worker}/settings')
    bindings = (s.get('result') or {}).get('bindings') or []
    flags = {b['name']: b.get('text') for b in bindings
             if b.get('name') in ('BUBBLE_BITS_ENABLED', 'GITS_ENABLED')}
    print(worker, 'bindings:', len(bindings), 'flags:', flags)
    d = get(f'/workers/scripts/{worker}/deployments')
    deps = (d.get('result') or {}).get('deployments') or []
    print(worker, 'deployments:', len(deps),
          [(x.get('id','')[:8], x.get('created_on')) for x in deps[:3]])
PYEOF
echo "===== FLAGS CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/flags_check.txt"
