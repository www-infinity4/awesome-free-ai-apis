#!/data/data/com.termux/files/usr/bin/bash
# Script 79: Brain memory (rogers-consensus) export, table by table.
# Why: whole-DB export (script 75) died on Cloudflare's free-tier daily
# D1 row-read limit (error 7500). This exports each table as its own file,
# so whatever lands is kept: rerunning skips finished tables and resumes.
# Uses sqlite3_cli_only compatibility so the FTS5 virtual table
# (bubbles_message_index) can export at all; the dump restores into local
# SQLite on the phone, which is the destination. READ-ONLY on Cloudflare.
# Stops immediately if the daily limit hits again instead of failing
# through every table. Limit resets midnight UTC (6 PM CST).
set -u
mkdir -p "$HOME/BubblesOS/logs" "$HOME/BubblesOS/imports/d1/rogers-consensus-tables"
{
echo "===== BRAIN EXPORT CHUNKED ====="
date
if [ ! -s "$HOME/BubblesOS/.cf-token" ] || [ ! -s "$HOME/BubblesOS/.cf-account" ]; then
  echo "STOP: token/account file missing on phone. Nothing exported."
  echo "===== BRAIN EXPORT CHUNKED COMPLETE ====="
  exit 0
fi
TOKEN=$(cat "$HOME/BubblesOS/.cf-token"); ACCT=$(cat "$HOME/BubblesOS/.cf-account")
TOKEN="$TOKEN" ACCT="$ACCT" python3 - <<'PYEOF'
import hashlib, json, os, time, urllib.request, urllib.error

TOKEN, ACCT = os.environ['TOKEN'], os.environ['ACCT']
BASE = os.environ.get('CF_API_BASE', 'https://api.cloudflare.com/client/v4')
DB = '4aa6a463-02c6-48c3-854f-a87c0ca5f41c'  # rogers-consensus
DEST = os.path.expanduser('~/BubblesOS/imports/d1/rogers-consensus-tables')
os.makedirs(DEST, exist_ok=True)

# Most important first, so if the daily limit cuts us off again,
# memory itself is already home and only bulk/index remains.
PRIORITY = ['bubbles_messages', 'bubbles_sessions',
            'bubbles_session_messages', 'work_tickets',
            'brain_experiences', 'bubbles_voice',
            'continuity_owner_backlog_v1', 'continuity_cycle_receipts']
SHADOW_SUFFIXES = ('_data', '_idx', '_docsize', '_config', '_content')

class LimitHit(Exception):
    pass

def api(path, body):
    req = urllib.request.Request(
        f'{BASE}/accounts/{ACCT}{path}',
        data=json.dumps(body).encode(),
        headers={'Authorization': f'Bearer {TOKEN}',
                 'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        text = e.read().decode('utf-8', 'replace')
        if '7500' in text or 'exceeded' in text.lower():
            raise LimitHit(text[:300])
        raise RuntimeError(f'HTTP {e.code}: {text[:300]}')

def query(sql):
    out = api(f'/d1/database/{DB}/query', {'sql': sql})
    return out['result'][0]['results']

def export_table(table, dest):
    body = {'output_format': 'polling',
            'dump_options': {'tables': [table],
                             'compatibility': 'sqlite3_cli_only'}}
    result = (api(f'/d1/database/{DB}/export', body).get('result') or {})
    for _ in range(1800):  # poll up to ~1 hour per table
        if result.get('status') == 'complete':
            break
        if result.get('status') == 'error':
            raise RuntimeError(f"export error: {result.get('error')}")
        time.sleep(2)
        poll = {'output_format': 'polling',
                'current_bookmark': result.get('at_bookmark')}
        result = (api(f'/d1/database/{DB}/export', poll).get('result') or {})
    url = (result.get('result') or {}).get('signed_url')
    if not url:
        raise RuntimeError('export finished without a download URL')
    part = dest + '.part'
    urllib.request.urlretrieve(url, part)
    if os.path.getsize(part) == 0:
        os.remove(part)
        raise RuntimeError('downloaded export was empty')
    os.replace(part, dest)

rows = query("SELECT name, sql FROM sqlite_master WHERE type='table' "
             "AND name NOT LIKE 'sqlite_%' ORDER BY name")
virtual = {r['name'] for r in rows
           if (r.get('sql') or '').upper().startswith('CREATE VIRTUAL TABLE')}
tables, shadows = [], []
for r in rows:
    name = r['name']
    if any(name == v + s for v in virtual for s in SHADOW_SUFFIXES):
        shadows.append(name)  # FTS index internals; rebuilt from content
    else:
        tables.append(name)
tables.sort(key=lambda t: (PRIORITY.index(t) if t in PRIORITY else 99,
                           t in virtual, t))
print('tables', len(rows), 'export', len(tables),
      'fts-shadow-skipped', len(shadows))

ok = fail = 0
limit_stop = False
manifest = []
for t in tables:
    dest = os.path.join(DEST, t + '.sql')
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        print('have', t, os.path.getsize(dest)); ok += 1
    else:
        try:
            print('exporting', t, '...', flush=True)
            export_table(t, dest)
            print('saved', t, os.path.getsize(dest)); ok += 1
        except LimitHit:
            print('STOP daily row-read limit hit at', t,
                  '- finished tables are kept, rerun after 6 PM CST reset')
            limit_stop = True
            break
        except Exception as e:
            print('FAIL', t, str(e)[:200]); fail += 1
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        h = hashlib.sha256()
        with open(dest, 'rb') as f:
            for chunk in iter(lambda: f.read(1 << 20), b''):
                h.update(chunk)
        manifest.append(f'{h.hexdigest()}  {t}.sql  {os.path.getsize(dest)}')

with open(os.path.join(DEST, 'MANIFEST.txt'), 'w') as f:
    f.write('\n'.join(manifest) + '\n')
    f.write(f'# fts shadow tables skipped (index rebuilds): '
            f'{", ".join(shadows) or "none"}\n')
print('RESULT ok', ok, 'fail', fail, 'of', len(tables),
      'shadow-skipped', len(shadows))
if limit_stop:
    print('VERDICT PARTIAL - limit stopped us; rerun this same script '
          'after 6 PM CST and it resumes where it left off')
elif fail:
    print('VERDICT PARTIAL - failures named above; rerun resumes')
else:
    print('VERDICT COMPLETE - every real Brain table is home on the phone')
PYEOF
echo "===== BRAIN EXPORT CHUNKED COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_export_chunked.txt"
