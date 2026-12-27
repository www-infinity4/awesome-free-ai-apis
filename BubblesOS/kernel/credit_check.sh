#!/data/data/com.termux/files/usr/bin/bash
# Script 44: are bit/git credits actually landing? READ-ONLY.
set -u
{
echo "===== CREDIT CHECK ====="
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
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        print('API HTTP', e.code, e.read().decode()[:300])
        return {}
s = api('GET', '/workers/scripts/unified-wallet/settings')
bindings = (s.get('result') or {}).get('bindings') or []
for b in bindings:
    print('binding', b.get('name'), b.get('type'),
          b.get('database_id') or b.get('id') or '')
db = next((b.get('database_id') for b in bindings
           if b.get('name') == 'DB'), None)
if db:
    for sql in ["SELECT COUNT(*) AS n FROM bubble_bit_credits",
                "SELECT name FROM sqlite_master WHERE type='table'"]:
        out = api('POST', f'/d1/database/{db}/query', {'sql': sql})
        print(sql, '->', json.dumps(out.get('result'))[:500])
PYEOF
echo "===== CREDIT CHECK COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/credit_check.txt"
