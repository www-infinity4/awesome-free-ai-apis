#!/data/data/com.termux/files/usr/bin/bash
# Script 91: manifest shard hashes = snapshot file hash.
set -u
{
echo "===== MANIFEST FIX ====="
date
python3 - <<'PYEOF'
import hashlib, json, os
out = os.path.expanduser('~/BubblesOS/session4-input')
snap = os.path.join(out, 'rogers-consensus.sqlite')
h = hashlib.sha256()
with open(snap, 'rb') as f:
    for chunk in iter(lambda: f.read(1 << 20), b''):
        h.update(chunk)
digest = h.hexdigest()
mpath = os.path.join(out, 'manifest.json')
manifest = json.load(open(mpath))
for t in manifest['tables']:
    t['sha256'] = digest
open(mpath, 'w').write(json.dumps(manifest, indent=2))
print('tables', len(manifest['tables']))
print('snapshot sha256', digest)
print('manifest sha256', hashlib.sha256(open(mpath,'rb').read()).hexdigest())
PYEOF
echo "===== MANIFEST FIX COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/manifest_fix.txt"
