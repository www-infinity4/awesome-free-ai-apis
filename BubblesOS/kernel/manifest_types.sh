#!/data/data/com.termux/files/usr/bin/bash
# Script 92: normalize manifest column types to SQLite affinities.
set -u
{
echo "===== MANIFEST TYPES ====="
date
python3 - <<'PYEOF'
import hashlib, json, os
out = os.path.expanduser('~/BubblesOS/session4-input')
mpath = os.path.join(out, 'manifest.json')
manifest = json.load(open(mpath))
def affinity(t):
    t = (t or 'TEXT').upper()
    if 'INT' in t: return 'INTEGER'
    if any(x in t for x in ('CHAR','CLOB','TEXT')): return 'TEXT'
    if 'BLOB' in t or t == '': return 'BLOB'
    if any(x in t for x in ('REAL','FLOA','DOUB')): return 'REAL'
    return 'NUMERIC'
changed = 0
for table in manifest['tables']:
    for col, typ in list(table['columns'].items()):
        new = affinity(typ)
        if new != typ:
            print(table['name'], col, typ, '->', new)
            table['columns'][col] = new; changed += 1
open(mpath, 'w').write(json.dumps(manifest, indent=2))
print('changed', changed)
print('manifest sha256', hashlib.sha256(open(mpath,'rb').read()).hexdigest())
PYEOF
echo "===== MANIFEST TYPES COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/manifest_types.txt"
