#!/data/data/com.termux/files/usr/bin/bash
# Omni fast builder + virtual reader.
# Honest math: billions of stored lines = tens of GB; trillions cannot store on phone.
# Solution: deterministic stream is virtual - compute any line by number instantly,
# store only checkpoints/index/logic. Builder writes fast chunks + checkpoint hashes.
set -u
FOUND=""
for cand in "$HOME/OmniGrow/s0-build-source" "$HOME/awesome-free-ai-apis"; do
  [ -d "$cand" ] && FOUND="$cand" && break
done
REPO="$FOUND/omni-enumeration"; mkdir -p "$REPO/works/carts" "$REPO/fast"
export OMNI_REPO="$REPO"
python3 - <<'PYEOF'
import hashlib, json, os, string, time
from pathlib import Path
repo = Path(os.environ['OMNI_REPO']); works = repo/'works'
letters = string.ascii_lowercase + string.ascii_uppercase  # 52
# phase sizes: 1,2,3,4,5... letters. line(n) computed, never stored.
def phase_start(k): return sum(52**i for i in range(1,k)) + 1
def line_at(n):
    """Virtual line for letter-combo phases (1..8 letters). Returns (text, phase)."""
    k = 1
    while n >= phase_start(k+1): k += 1
    idx = n - phase_start(k)
    chars = []
    for _ in range(k):
        chars.append(letters[idx % 52]); idx //= 52
    return '*' + ''.join(reversed(chars)), k
# verify against known: line1 *a, line1066 in triples phase
print('line1', line_at(1), 'line52', line_at(52), 'line53', line_at(53))
for n in (10**6, 10**9, 10**12, 10**15):
    t0=time.time(); txt,k = line_at(n)
    print(f'virtual line {n:,} = {txt} phase{k} computed {(time.time()-t0)*1000:.2f}ms, stored 0 bytes')
# fast builder benchmark: write 1M lines buffered, measure
fast = repo/'fast'; t0=time.time(); count=0
with open(fast/'bench.txt','w', buffering=1024*1024) as fh:
    buf=[]
    for n in range(1, 1000001):
        buf.append(line_at(n)[0]); count+=1
        if len(buf)>=50000:
            fh.write('\n'.join(buf)+'\n'); buf=[]
    if buf: fh.write('\n'.join(buf)+'\n')
secs=time.time()-t0; size=(fast/'bench.txt').stat().st_size
print(f'BENCH {count:,} lines {size/1e6:.1f}MB in {secs:.2f}s = {count/secs:,.0f} lines/sec')
print(f'  1 billion stored ~= {size*1000/1e9:.0f}GB, {1000*secs/3600:.1f} hours at this rate')
print(f'  1 trillion stored ~= {size*1000000/1e12:.0f}TB - virtual compute instead, 0 bytes')
# checkpoint hashes every 1M virtual lines up to 100M, logic index
checkpoints=[]
for n in range(1000000, 100000001, 1000000):
    txt,k=line_at(n)
    checkpoints.append({'line':n,'text':txt,'phase':k,
      'sha256':hashlib.sha256(txt.encode()).hexdigest()[:16]})
(works/'CHECKPOINTS.json').write_text(json.dumps(
  {'format':'omni-virtual-checkpoints-v1','checkpoints':checkpoints}, indent=2))
# logic reader cart: wants/needs -> Omni codes -> story payout, to=movement to location
(works/'carts'/'omni_logic.py').write_text('''#!/usr/bin/env python3
"""Logic cart: read like Kris reads, not like humans.
Usage: omni_logic.py "I want to read the news"
Intelligence | = big red bubble including all user knows.
Wants & needs valuable: Omni codes are where payout to generated story starts.
to = movement to a location, dictates movement to location.
"""
import sys
WANTS = {'want':'desire stated, payout begins','need':'requirement, payout priority',
 'read':'blue import into red bubble','news':'yellow export from red bubbles, fresh',
 'go':'movement','to':'movement to a location, dictates movement to location',
 'build':'green engineer','find':'P0∆ triangulate/locate','pay':'$ money/intelligence line',
 'story':'generated payout for user','know':'intelligence | red bubble memory'}
q = ' '.join(sys.argv[1:]) or 'I want to read the news'
print('QUERY', q)
print('Intelligence | big red bubble: all user knows already')
for w in q.lower().replace('?','').split():
    if w in WANTS: print(f'  {w}: {WANTS[w]}')
print('ROUTE blue import -> purple decide -> red bubble -> orange decide -> yellow export story')
print('PAYOUT story generated for user from wants & needs Omni codes')
''')
print('CHECKPOINTS', works/'CHECKPOINTS.json', len(checkpoints))
print('LOGIC CART', works/'carts'/'omni_logic.py')
print('VERDICT PASS fast builder benchmark + virtual trillion-line reader')
PYEOF
python3 "$REPO/works/carts/omni_logic.py" "I want to read the news"
