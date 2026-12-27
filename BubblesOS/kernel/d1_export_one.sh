#!/data/data/com.termux/files/usr/bin/bash
# Script 72: export one D1 database to phone (infinity-ledger wallet).
set -u
{
echo "===== D1 EXPORT ONE ====="
date
mkdir -p "$HOME/BubblesOS/imports/d1"
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import json, os, time, urllib.request
TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
DB = '711b3e05-f318-4d30-9a67-4de2af92aa6d'  # infinity-ledger
def api(method, path, body=None):
    req = urllib.request.Request(
        f'https://api.cloudflare.com/client/v4/accounts/{ACCT}{path}',
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization': f'Bearer {TOKEN}',
                 'Content-Type': 'application/json'}, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())
out = api('POST', f'/d1/database/{DB}/export',
          {'output_format': 'polling'})
result = out.get('result') or {}
for _ in range(30):
    if result.get('status') == 'complete':
        break
    time.sleep(2)
    out = api('POST', f'/d1/database/{DB}/export',
              {'output_format': 'polling',
               'current_bookmark': result.get('at_bookmark')})
    result = out.get('result') or {}
print('export status', result.get('status'))
url = (result.get('result') or {}).get('signed_url')
if url:
    dest = os.path.expanduser('~/BubblesOS/imports/d1/infinity-ledger.sql')
    urllib.request.urlretrieve(url, dest)
    print('saved', dest, os.path.getsize(dest), 'bytes')
PYEOF
sha256sum "$HOME/BubblesOS/imports/d1/infinity-ledger.sql" 2>/dev/null
echo "===== D1 EXPORT ONE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/d1_export_one.txt"
