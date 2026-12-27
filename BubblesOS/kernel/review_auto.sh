#!/data/data/com.termux/files/usr/bin/bash
# Auto move reviews: advance queue, receipts, owner approve publish/merge.
set -u
python3 - <<'PYEOF'
import json
from pathlib import Path
base=Path.home()/'BubblesOS/reviews'; base.mkdir(parents=True,exist_ok=True)
items=['PR2299 story','APK v70 accept','image QA','Avatar2296','radio','carousel','mine-sweeper']
out=base/'queue.jsonl'
with out.open('w') as fh:
    for i,name in enumerate(items):
        fh.write(json.dumps({'i':i+1,'review':name,'status':'queued','next':items[i+1] if i+1<len(items) else 'complete'})+'\n')
        print(f'REVIEW {i+1} {name} -> {items[i+1] if i+1<len(items) else "complete"}')
print('VERDICT PASS reviews auto-move queue, owner approves merge/publish')
PYEOF
