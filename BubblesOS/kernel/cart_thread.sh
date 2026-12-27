#!/data/data/com.termux/files/usr/bin/bash
# Thread Infinity-Carts + nuance + mongoose into C13B0 chain registry.
set -u
python3 - <<'PYEOF'
import hashlib, json
from pathlib import Path
home=Path.home(); out=home/'BubblesOS/c13b0/carts.jsonl'; out.parent.mkdir(parents=True,exist_ok=True)
carts=[]
ic=home/'Infinity-Carts'
if ic.exists():
    for p in sorted(ic.iterdir()):
        if 'AI' in p.name: carts.append(('infinity-cart',p.name,str(p)))
for name in ['C13B0-NUANCE-34.sh','C13B0-NUANCE-35.sh']:
    p=home/name
    if p.exists(): carts.append(('nuance',name,str(p)))
for rel in ['QuantaPhi/nuance-discovery-core.mjs','QuantaPhi/nuance-discovery-card.mjs',
            'Moltnook/scripts/mongoose_cart_inventory.py','Moltnook/scripts/bubbles-legacy-cart-smoke.mjs',
            'Infinity-Carts/scripts/body_room/carts.py']:
    p=home/rel
    if p.exists(): carts.append(('specialty',rel,str(p)))
prev='0'*64
with out.open('w') as fh:
    for i,(kind,name,path) in enumerate(carts):
        h=hashlib.sha256(f'{prev}:{kind}:{name}'.encode()).hexdigest()
        fh.write(json.dumps({'i':i+1,'kind':kind,'name':name,'path':path,'prev':prev,'hash':h,
                             'next':carts[i+1][1] if i+1<len(carts) else 'complete'})+'\n')
        prev=h
print(f'CARTS THREADED {len(carts)}')
for c in carts[:10]: print(c[0],c[1])
print('CHAIN HEAD',prev)
print('REGISTRY',out)
print('VERDICT PASS carts threaded C13B0, mongoose historical ~1000 inaccessible not manufactured')
PYEOF
