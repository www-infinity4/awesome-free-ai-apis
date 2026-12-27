#!/data/data/com.termux/files/usr/bin/bash
# Script 84: export electri cards table via query (FTS blocks dump).
set -u
{
echo "===== ELECTRI CARDS ====="
date
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import json, os, sqlite3, urllib.request
TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
DB = '5b463fdd-9e69-415a-b7ee-f2cf38e8dcdf'
def query(sql, params=None):
    body = {'sql': sql}
    if params: body['params'] = params
    req = urllib.request.Request(
        f'https://api.cloudflare.com/client/v4/accounts/{ACCT}/d1/database/{DB}/query',
        data=json.dumps(body).encode(),
        headers={'Authorization': f'Bearer {TOKEN}',
                 'Content-Type': 'application/json'}, method='POST')
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())['result'][0]['results']
schema = query("SELECT sql FROM sqlite_master WHERE name='cards'")[0]['sql']
cols = [r['name'] for r in query('PRAGMA table_info(cards)')]
print('columns', cols)
dest = os.path.expanduser('~/BubblesOS/imports/d1/electri-phi-handbook.db')
if os.path.exists(dest): os.unlink(dest)
con = sqlite3.connect(dest)
con.execute(schema)
offset, total = 0, 0
while True:
    rows = query('SELECT * FROM cards LIMIT 500 OFFSET ?', [offset])
    if not rows: break
    con.executemany(
        f"INSERT INTO cards ({','.join(cols)}) VALUES ({','.join('?'*len(cols))})",
        [[r[c] for c in cols] for r in rows])
    total += len(rows); offset += len(rows)
    print('rows', total, flush=True)
con.commit()
print('integrity', con.execute('PRAGMA integrity_check').fetchone()[0])
con.close()
print('saved', dest, os.path.getsize(dest), 'rows', total)
PYEOF
sha256sum "$HOME/BubblesOS/imports/d1/electri-phi-handbook.db"
echo "===== ELECTRI CARDS COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/electri_cards.txt"
