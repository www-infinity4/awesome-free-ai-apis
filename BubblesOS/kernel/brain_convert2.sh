#!/data/data/com.termux/files/usr/bin/bash
# Script 86: convert Brain SQL dumps to Session4 snapshot + manifest.
set -u
{
echo "===== BRAIN CONVERT ====="
date
python3 - <<'PYEOF'
import hashlib, json, os, sqlite3
src = os.path.expanduser('~/BubblesOS/imports/d1/rogers-consensus-tables')
out = os.path.expanduser('~/BubblesOS/session4-input')
os.makedirs(out, exist_ok=True)
snap = os.path.join(out, 'rogers-consensus.sqlite')
if os.path.exists(snap): os.unlink(snap)
con = sqlite3.connect(snap)
tables = []
for f in sorted(os.listdir(src)):
    if not f.endswith('.sql'): continue
    name = f[:-4]
    path = os.path.join(src, f)
    size = os.path.getsize(path)
    print('converting', name, size, flush=True)
    if name == 'robot_visual_evidence_chunks':
        print(' skip chunks in snapshot (hash-sealed separately)')
        continue
    if name == 'bubbles_message_index':
        print(' skip FTS index (rebuilds from messages)')
        continue
    sql = open(path, encoding='utf-8', errors='replace').read()
    try:
        con.executescript(sql)
    except Exception as e:
        print(' FAIL', name, str(e)[:150]); continue
    cols = {r[1]: (r[2] or 'TEXT') for r in
            con.execute(f'PRAGMA table_info("{name}")')}
    if not cols:
        print(' skip empty dump', name); continue
    rows = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    tables.append({'name': name, 'file': 'rogers-consensus.sqlite',
                   'columns': cols, 'rows': rows,
                   'sha256': hashlib.sha256(open(path,'rb').read()).hexdigest(),
                   'search': ['text'] if name == 'bubbles_messages' else []})
    print(' ok rows', rows)
con.commit()
print('integrity', con.execute('PRAGMA integrity_check').fetchone()[0])
con.close()
manifest = {'database': 'rogers-consensus', 'tables': tables}
mpath = os.path.join(out, 'manifest.json')
open(mpath, 'w').write(json.dumps(manifest, indent=2))
print('manifest tables', len(tables))
print('manifest sha256', hashlib.sha256(open(mpath,'rb').read()).hexdigest())
print('snapshot bytes', os.path.getsize(snap))
PYEOF
echo "===== BRAIN CONVERT COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_convert.txt"
