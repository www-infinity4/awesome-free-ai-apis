#!/data/data/com.termux/files/usr/bin/bash
# Script 73: export all D1 except 4 largest (separate plan).
set -u
{
echo "===== D1 EXPORT ALL ====="
date
mkdir -p "$HOME/BubblesOS/imports/d1"
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import json, os, time, urllib.request
TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
SKIP = {'rogers-consensus','infinity-suite-observer',
        'monitor-phi','infinity-ai-meter'}
def api(method, path, body=None):
    req = urllib.request.Request(
        f'https://api.cloudflare.com/client/v4/accounts/{ACCT}{path}',
        data=json.dumps(body).encode() if body else None,
        headers={'Authorization': f'Bearer {TOKEN}',
                 'Content-Type': 'application/json'}, method=method)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())
dbs = api('GET', '/d1/database').get('result') or []
ok = fail = 0
for db in dbs:
    name = db['name']
    if name in SKIP:
        print('skip large', name); continue
    dest = os.path.expanduser(f'~/BubblesOS/imports/d1/{name}.sql')
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        print('have', name); ok += 1; continue
    try:
        out = api('POST', f"/d1/database/{db['uuid']}/export",
                  {'output_format': 'polling'})
        result = out.get('result') or {}
        for _ in range(60):
            if result.get('status') == 'complete':
                break
            time.sleep(2)
            out = api('POST', f"/d1/database/{db['uuid']}/export",
                      {'output_format': 'polling',
                       'current_bookmark': result.get('at_bookmark')})
            result = out.get('result') or {}
        url = (result.get('result') or {}).get('signed_url')
        urllib.request.urlretrieve(url, dest)
        print('saved', name, os.path.getsize(dest)); ok += 1
    except Exception as e:
        print('FAIL', name, str(e)[:120]); fail += 1
print('ok', ok, 'fail', fail)
PYEOF
ls "$HOME/BubblesOS/imports/d1" | wc -l
du -sh "$HOME/BubblesOS/imports/d1"
echo "===== D1 EXPORT ALL COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/d1_export_all.txt"
