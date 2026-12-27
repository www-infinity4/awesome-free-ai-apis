#!/data/data/com.termux/files/usr/bin/bash
# Avatar dice roller: never stops, search attempt accelerates rolls.
set -u
python3 - <<'PYEOF'
import hashlib, os, time
seed=os.urandom(32); prev=hashlib.sha256(seed).hexdigest(); roll=0
print('AVATAR ROLLING search hash accelerates, Ctrl-C stop')
try:
    while True:
        roll+=1
        dice=int.from_bytes(os.urandom(2),'big')%6+1
        prev=hashlib.sha256(f'{prev}:{roll}:{dice}:{time.time_ns()}'.encode()).hexdigest()
        if roll%20==0: print(f'ROLL {roll} dice{dice} head {prev[:16]}')
        time.sleep(0.05)
except KeyboardInterrupt:
    print(f'STOPPED rolls={roll} head={prev}')
PYEOF
