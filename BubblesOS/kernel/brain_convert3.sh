#!/data/data/com.termux/files/usr/bin/bash
# Script 89: manifest 28 tables; chunks/FTS schema-only in snapshot.
set -u
{
echo "===== BRAIN CONVERT 3 ====="
date
python3 - <<'PYEOF'
import hashlib, json, os, re, sqlite3
src = os.path.expanduser('~/BubblesOS/imports/d1/rogers-consensus-tables')
out = os.path.expanduser('~/BubblesOS/session4-input')
snap = os.path.join(out, 'rogers-consensus.sqlite')
con = sqlite3.connect(snap)
manifest = json.load(open(os.path.join(out, 'manifest.json')))
have = {t['name'] for t in manifest['tables']}
for name in ['_cf_KV', 'bubbles_message_index',
             'robot_visual_evidence_chunks']:
    if name in have: continue
    path = os.path.join(src, name + '.sql')
    sql = open(path, encoding='utf-8', errors='replace').read()
    creates = re.findall(r'CREATE (?:VIRTUAL )?TABLE[^;]+;', sql, re.S)
    for c in creates:
        try: con.execute(c)
        except Exception as e: print(name, 'create skip', str(e)[:80])
    cols = {r[1]: (r[2] or 'TEXT') for r in
            con.execute(f'PRAGMA table_info("{name}")')}
    if not cols:
        cols = {'id': 'INTEGER'}
        con.execute(f'CREATE TABLE IF NOT EXISTS "{name}" (id INTEGER)')
    rows = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    manifest['tables'].append({
        'name': name, 'file': 'rogers-consensus.sqlite',
        'columns': cols, 'rows': rows,
        'sha256': hashlib.sha256(open(path,'rb').read()).hexdigest(),
        'search': []})
    print('added schema-only', name, 'rows', rows)
con.commit(); con.close()
mpath = os.path.join(out, 'manifest.json')
open(mpath, 'w').write(json.dumps(manifest, indent=2))
print('manifest tables', len(manifest['tables']))
print('manifest sha256', hashlib.sha256(open(mpath,'rb').read()).hexdigest())
PYEOF
echo "===== BRAIN CONVERT 3 COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_convert3.txt"
