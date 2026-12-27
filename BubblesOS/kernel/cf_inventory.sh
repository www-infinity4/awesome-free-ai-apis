#!/data/data/com.termux/files/usr/bin/bash
# Script 71: Cloudflare inventory for mirror/export. READ-ONLY.
set -u
{
echo "===== CF INVENTORY ====="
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
w = get('/workers/scripts')
print('workers:', len(w.get('result') or []))
for x in w.get('result') or []:
    print(' worker', x.get('id'), x.get('modified_on'))
d = get('/d1/database')
print('d1 databases:', len(d.get('result') or []))
for x in d.get('result') or []:
    print(' d1', x.get('name'), x.get('uuid','')[:8], x.get('file_size'))
PYEOF
echo "===== CF INVENTORY COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/cf_inventory.txt"
