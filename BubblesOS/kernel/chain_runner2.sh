#!/data/data/com.termux/files/usr/bin/bash
# C13B0 chain runner 2 (pink fix): verify hash chain, prev links, next
# pointers and sequence. Fails plainly on any mismatch. No execution.
set -u
python3 - <<'PYEOF'
import hashlib, json, sys
from pathlib import Path

master = Path.home() / 'BubblesOS/c13b0/master.jsonl'
if not master.exists():
    print('VERDICT FAIL master registry not found:', master)
    sys.exit(1)

items = []
for n, line in enumerate(master.read_text().splitlines(), 1):
    if not line.strip():
        continue
    try:
        items.append(json.loads(line))
    except Exception as e:
        print(f'VERDICT FAIL line {n} is not valid JSON: {e}')
        sys.exit(1)

if not items:
    print('VERDICT FAIL master registry is empty')
    sys.exit(1)

prev = '0' * 64
problems = []
for idx, it in enumerate(items):
    want_i = idx + 1
    want_next = items[idx + 1].get('name') if idx + 1 < len(items) else 'complete'
    want_hash = hashlib.sha256(
        f"{prev}:{it.get('kind')}:{it.get('name')}".encode()).hexdigest()
    if it.get('i') != want_i:
        problems.append(f"link {want_i}: sequence says {it.get('i')}")
    if it.get('prev') != prev:
        problems.append(f"link {want_i} ({it.get('name')}): prev does not match previous hash")
    if it.get('hash') != want_hash:
        problems.append(f"link {want_i} ({it.get('name')}): hash does not recompute")
    if it.get('next') != want_next:
        problems.append(f"link {want_i} ({it.get('name')}): next says {it.get('next')!r}, expected {want_next!r}")
    if idx < 6 or idx >= len(items) - 3:
        print(f"RUN {it.get('i')} {it.get('kind')} {it.get('name')} -> {it.get('next')}")
    prev = it.get('hash') or prev

print(f'LINKS CHECKED {len(items)}')
print('CHAIN HEAD', prev)
if problems:
    print(f'PROBLEMS {len(problems)}')
    for p in problems[:20]:
        print(' -', p)
    print('VERDICT FAIL chain does not verify, nothing executed')
    sys.exit(1)
print('VERDICT PASS chain verified: sequence, prev, hash and next all match, no execution')
PYEOF
