#!/data/data/com.termux/files/usr/bin/bash
# Script 83: electri-phi-handbook table-by-table export.
set -u
{
echo "===== ELECTRI EXPORT ====="
date
mkdir -p "$HOME/BubblesOS/imports/d1/electri-tables"
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import json, os, time, urllib.request, urllib.error
TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
def api(method, path, body=None):
    req = urllib.request.Request(
        f'https://api.cloudflare.com/client/v4/accounts/{ACCT}{path}',
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization': f'Bearer {TOKEN}',
                 'Content-Type': 'application/json'}, method=method)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')
_, dbs = api('GET', '/d1/database')
db = next(x for x in dbs['result'] if x['name'] == 'electri-phi-handbook')
print('db', db['uuid'][:8], db.get('file_size'))
status, out = api('POST', f"/d1/database/{db['uuid']}/query",
    {'sql': "SELECT name FROM sqlite_master WHERE type='table'"})
print('tables query', status, json.dumps(out)[:400])
status, out = api('POST', f"/d1/database/{db['uuid']}/export",
    {'output_format': 'polling',
     'dump_options': {'sqlite3_cli_only': True}})
print('export', status, json.dumps(out)[:500])
result = out.get('result') or {}
for _ in range(60):
    if result.get('status') == 'complete':
        break
    time.sleep(2)
    _, out = api('POST', f"/d1/database/{db['uuid']}/export",
        {'output_format': 'polling',
         'current_bookmark': result.get('at_bookmark'),
         'dump_options': {'sqlite3_cli_only': True}})
    result = out.get('result') or {}
print('final status', result.get('status'))
url = (result.get('result') or {}).get('signed_url')
if url:
    dest = os.path.expanduser('~/BubblesOS/imports/d1/electri-phi-handbook.sql')
    urllib.request.urlretrieve(url, dest)
    print('saved', dest, os.path.getsize(dest))
PYEOF
echo "===== ELECTRI EXPORT COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/electri_export.txt"
