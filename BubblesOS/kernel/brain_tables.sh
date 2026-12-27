#!/data/data/com.termux/files/usr/bin/bash
# Script 77: Brain DB table sizes for chunked export. READ-ONLY.
set -u
{
echo "===== BRAIN TABLES ====="
date
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import json, os, urllib.request
TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
DB = '4aa6a463-02c6-48c3-854f-a87c0ca5f41c'
def query(sql):
    req = urllib.request.Request(
        f'https://api.cloudflare.com/client/v4/accounts/{ACCT}/d1/database/{DB}/query',
        data=json.dumps({'sql': sql}).encode(),
        headers={'Authorization': f'Bearer {TOKEN}',
                 'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())['result'][0]['results']
tables = [r['name'] for r in query(
    "SELECT name FROM sqlite_master WHERE type='table' "
    "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
print('tables', len(tables))
for t in tables:
    try:
        n = query(f'SELECT COUNT(*) AS n FROM "{t}"')[0]['n']
        print(t, n)
    except Exception as e:
        print(t, 'ERR', str(e)[:80])
PYEOF
echo "===== BRAIN TABLES COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_tables.txt"
