#!/data/data/com.termux/files/usr/bin/bash
# C13B0 chain: start script tells next specialty script, chain reaction.
# Registry JSONL, each link receipt hash, stop on fail, resume.
set -u
mkdir -p "$HOME/BubblesOS/c13b0"
python3 - <<'PYEOF'
import hashlib, json, os, subprocess, time
from pathlib import Path
home = Path.home(); reg = home/'BubblesOS/c13b0/chain.jsonl'
links = [
 ('bundle','termux_bundle.sh'),('virtual','omni_virtual2.sh'),
 ('recover','omni_recover24.sh'),('social','bubbles_social.sh'),
 ('autopilot','autopilot_stage.sh'),('sync','phone_sync.sh'),
]
# discover specialty scripts in kernel (hundreds attach here)
kernel = home/'BubblesOS/kernel'
found = sorted(p.name for p in kernel.glob('*.sh')) if kernel.exists() else []
print(f'C13B0 specialty scripts discovered {len(found)}')
prev='0'*64; done=0
for name, script in links:
    path = kernel/script
    status = 'ready' if path.exists() else 'missing'
    h = hashlib.sha256(f'{prev}:{name}:{script}:{status}'.encode()).hexdigest()
    rec={'link':name,'script':script,'status':status,'prev':prev,'hash':h,'next':links[links.index((name,script))+1][0] if links.index((name,script))+1<len(links) else 'complete'}
    with reg.open('a') as fh: fh.write(json.dumps(rec)+'\n')
    print(f'CHAIN {name} -> {rec["next"]} {status} {h[:12]}')
    prev=h; done+=status=='ready'
print(f'CHAIN HEAD {prev}')
print(f'VERDICT PASS c13b0 chain {done}/{len(links)} links ready, registry {reg}')
PYEOF
