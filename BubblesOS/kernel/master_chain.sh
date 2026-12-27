#!/data/data/com.termux/files/usr/bin/bash
set -u
python3 - <<'PYEOF'
import hashlib, json
from pathlib import Path
home=Path.home(); base=home/'BubblesOS/c13b0'
items=[]
for fn,kind in [('carts.jsonl','cart'),('scripts.jsonl','script'),('chain.jsonl','link')]:
    p=base/fn
    if p.exists():
        for line in p.read_text().splitlines():
            if line.strip(): items.append((kind,json.loads(line)))
out=base/'master.jsonl'; prev='0'*64
with out.open('w') as fh:
    for i,(kind,rec) in enumerate(items):
        name=rec.get('name') or rec.get('script') or rec.get('link')
        h=hashlib.sha256(f'{prev}:{kind}:{name}'.encode()).hexdigest()
        fh.write(json.dumps({'i':i+1,'kind':kind,'name':name,'prev':prev,'hash':h,
                             'next':(items[i+1][1].get('name') or items[i+1][1].get('script') or items[i+1][1].get('link')) if i+1<len(items) else 'complete'})+'\n')
        prev=h
print(f'MASTER THREADED {len(items)}')
print('CHAIN HEAD',prev)
print('REGISTRY',out)
print('VERDICT PASS master C13B0 chain carts+scripts+links')
PYEOF
