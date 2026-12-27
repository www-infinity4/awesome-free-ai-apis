#!/data/data/com.termux/files/usr/bin/bash
# Script 78: one Brain query, full error body. READ-ONLY.
set -u
{
echo "===== BRAIN QUERY ERR ====="
date
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import json, os, urllib.request, urllib.error
TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
DB = '4aa6a463-02c6-48c3-854f-a87c0ca5f41c'
for sql in ['SELECT COUNT(*) AS n FROM bubbles_messages',
            'SELECT COUNT(*) AS n FROM work_tickets']:
    req = urllib.request.Request(
        f'https://api.cloudflare.com/client/v4/accounts/{ACCT}/d1/database/{DB}/query',
        data=json.dumps({'sql': sql}).encode(),
        headers={'Authorization': f'Bearer {TOKEN}',
                 'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            print(sql, r.status, r.read().decode()[:300])
    except urllib.error.HTTPError as e:
        print(sql, e.code, e.read().decode()[:500])
PYEOF
echo "===== BRAIN QUERY ERR COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_query_err.txt"
