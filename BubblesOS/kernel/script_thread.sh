#!/data/data/com.termux/files/usr/bin/bash
# Thread specialty kernel scripts into C13B0 registry.
set -u
python3 - <<'PYEOF'
import hashlib, json
from pathlib import Path
home=Path.home(); kernel=home/'BubblesOS/kernel'
scripts=sorted(kernel.glob('*.sh'))
out=home/'BubblesOS/c13b0/scripts.jsonl'; out.parent.mkdir(parents=True,exist_ok=True)
prev='0'*64
with out.open('w') as fh:
    for i,p in enumerate(scripts):
        h=hashlib.sha256(f'{prev}:{p.name}'.encode()).hexdigest()
        fh.write(json.dumps({'i':i+1,'script':p.name,'prev':prev,'hash':h,
                             'next':scripts[i+1].name if i+1<len(scripts) else 'complete'})+'\n')
        prev=h
print(f'SCRIPTS THREADED {len(scripts)}')
print('CHAIN HEAD',prev)
print('REGISTRY',out)
print('VERDICT PASS specialty scripts threaded C13B0')
PYEOF
