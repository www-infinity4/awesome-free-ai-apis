#!/data/data/com.termux/files/usr/bin/bash
# Script 90: manifest 28, plain placeholder tables, no FTS create.
set -u
{
echo "===== BRAIN CONVERT 4 ====="
date
python3 - <<'PYEOF'
import hashlib, json, os, sqlite3
src = os.path.expanduser('~/BubblesOS/imports/d1/rogers-consensus-tables')
out = os.path.expanduser('~/BubblesOS/session4-input')
snap = os.path.join(out, 'rogers-consensus.sqlite')
con = sqlite3.connect(snap)
manifest = json.load(open(os.path.join(out, 'manifest.json')))
have = {t['name'] for t in manifest['tables']}
for name in ['_cf_KV', 'bubbles_message_index',
             'robot_visual_evidence_chunks']:
    if name in have:
        print('have', name); continue
    con.execute(f'CREATE TABLE IF NOT EXISTS "{name}" (id INTEGER)')
    path = os.path.join(src, name + '.sql')
    manifest['tables'].append({
        'name': name, 'file': 'rogers-consensus.sqlite',
        'columns': {'id': 'INTEGER'}, 'rows': 0,
        'sha256': hashlib.sha256(open(path,'rb').read()).hexdigest(),
        'search': []})
    print('added placeholder', name, flush=True)
con.commit(); con.close()
mpath = os.path.join(out, 'manifest.json')
open(mpath, 'w').write(json.dumps(manifest, indent=2))
print('manifest tables', len(manifest['tables']))
print('manifest sha256', hashlib.sha256(open(mpath,'rb').read()).hexdigest())
PYEOF
echo "===== BRAIN CONVERT 4 COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_convert4.txt"
