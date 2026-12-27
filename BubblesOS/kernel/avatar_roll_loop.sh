#!/data/data/com.termux/files/usr/bin/bash
# Avatar continual hash rolling. Ctrl-C stop. Rolls every 5s, chain appends.
set -u
OUT="$HOME/BubblesOS/logs/avatar_hash_roller.jsonl"; mkdir -p "$(dirname "$OUT")"
echo "Avatar rolling continually, Ctrl-C stop, chain $OUT"
python3 - "$OUT" <<'PYEOF'
import hashlib, json, secrets, sys, time
from pathlib import Path
out = Path(sys.argv[1]); prev = '0'*64; i = 0
if out.exists() and out.stat().st_size:
    lines = out.read_text().splitlines(); prev = json.loads(lines[-1])['hash']; i = len(lines)
try:
    while True:
        roll = secrets.token_hex(16)
        h = hashlib.sha256(f'{prev}:{roll}:{i}:{time.time_ns()}'.encode()).hexdigest()
        with out.open('a') as fh: fh.write(json.dumps({'roll':i,'dice':roll,'prev':prev,'hash':h})+'\n')
        print(f'AVATAR roll {i} hash {h[:16]}', flush=True)
        prev = h; i += 1; time.sleep(5)
except KeyboardInterrupt:
    print('CHAIN HEAD', prev); print('VERDICT PASS avatar rolling stopped clean')
PYEOF
