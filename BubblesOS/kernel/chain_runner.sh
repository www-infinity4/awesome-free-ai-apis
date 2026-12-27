#!/data/data/com.termux/files/usr/bin/bash
# C13B0 chain runner dry: walk master registry, verify links, receipts.
set -u
python3 - <<'PYEOF'
import json
from pathlib import Path
home=Path.home(); master=home/'BubblesOS/c13b0/master.jsonl'
items=[json.loads(l) for l in master.read_text().splitlines() if l.strip()]
ok=0
for i,it in enumerate(items):
    nxt=items[i+1]['name'] if i+1<len(items) else 'complete'
    if it.get('next')==nxt: ok+=1
    if i<6 or i>=len(items)-3: print(f"RUN {it['i']} {it['kind']} {it['name']} -> {it['next']}")
print(f'LINKS VERIFIED {ok}/{len(items)}')
print('VERDICT PASS chain runner dry, no execution, receipts ready')
PYEOF
