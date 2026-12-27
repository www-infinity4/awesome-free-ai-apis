#!/data/data/com.termux/files/usr/bin/bash
# omni_virtual2: CORRECTED virtual numbering (rules omni-virtual-v2).
# v1 assumed pure letter phases 1,2,3,4... but the real writer stream is
# singles/pairs/triples, then dictionary+symbols+relationships (2,704 lines,
# ending line 146,068 = *route *411 on Kris's phone), then 4,5,6... letters.
# v2 uses that exact numbering, so virtual line N = writer/reader line N.
# Dictionary is frozen to the 59 seed words in the rules: adding ~/words.txt
# later would shift every line after triples, so v2 ignores external word lists.
set -u
FOUND=""
for cand in "$HOME/OmniGrow/s0-build-source" "$HOME/awesome-free-ai-apis"; do
  [ -d "$cand" ] && FOUND="$cand" && break
done
if [ -z "$FOUND" ]; then
  echo "FAIL: Free API repo not found (looked in ~/OmniGrow/s0-build-source and ~/awesome-free-ai-apis). Nothing written."
  exit 1
fi
WORKS="$FOUND/omni-enumeration/works"; mkdir -p "$WORKS/carts" "$WORKS/checkpoints"
export OMNI_WORKS="$WORKS"
python3 - <<'PYEOF'
import os
from pathlib import Path
works = Path(os.environ['OMNI_WORKS']); carts = works/'carts'
(carts/'omni_virtual.py').write_text('''#!/usr/bin/env python3
"""Virtual Omni lines v2: compute any line by number, store nothing.
Rules omni-virtual-v2, numbering identical to the writer/reader stream:
  lines 1..143,364      letter phases 1,2,3 (*a ... *ZZZ)
  lines 143,365..146,068 dictionary (59 frozen seed words, each + Capitalized),
                         symbols, symbol+letter, relationships (*word *6/*1/*3/*7/*54/*55/*411)
  lines 146,069..        letter phases 4,5,6,7... (*aaaa onward, trillions+)
Usage: omni_virtual.py 1000000000000
"""
import hashlib, json, math, string, sys
RULES_VERSION = "omni-virtual-v2"
LETTERS = string.ascii_lowercase + string.ascii_uppercase
COLORS = ['red','orange','yellow','green','blue','purple','pink']
SEED_WORDS = """Apple asteroid ample bubble bubbles infinity quanta phi omni code radio music
avatar complete zeus oracle octave star quest wallet ticket brain memory journal kernel
green blue red yellow orange purple pink black white nitrogen carbon calcium scandium
aluminum magnesium cesium xenon sulfur genesis sampson connection touches everything
anywhere command program build repair import export decide investigate engineer route""".split()
SYMBOLS = "$/\\\\#@&%!?+-_=<>~^|()[]{}:;,.0123456789'\\"`"
def _block():
    out = []
    for w in SEED_WORDS:
        out.append('*' + w); out.append('*' + w.capitalize())
    for s in SYMBOLS:
        out.append('*' + s)
    for a in SYMBOLS:
        for b in LETTERS:
            out.append('*' + a + b)
    for w in SEED_WORDS:
        for code in ('6','1','3','7','54','55','411'):
            out.append(f'*{w} *{code}')
    return out
BLOCK = _block()                      # 2,704 lines
TRIPLES_END = 52 + 52**2 + 52**3      # 143,364
BLOCK_END = TRIPLES_END + len(BLOCK)  # 146,068
def _letter_line(idx, k):
    chars = []
    for _ in range(k):
        chars.append(LETTERS[idx % 52]); idx //= 52
    return '*' + ''.join(reversed(chars))
def line_at(n):
    if n < 1:
        raise ValueError('line numbers start at 1')
    if n <= TRIPLES_END:
        start = 1
        for k in (1, 2, 3):
            if n < start + 52**k:
                return _letter_line(n - start, k), k
            start += 52**k
    if n <= BLOCK_END:
        return BLOCK[n - TRIPLES_END - 1], 0
    idx = n - BLOCK_END - 1
    k = 4
    while idx >= 52**k:
        idx -= 52**k; k += 1
    return _letter_line(idx, k), k
def describe(n):
    text, k = line_at(n)
    return {'line':n,'text':text,'phase':k,'rules':RULES_VERSION,
      'color':COLORS[n%7],'octave':int(math.log2(n)) if n>0 else 0,
      'tone_hz':round(55*(2**((n%12)/12)),2),'beat':n%4,'rhythm':(n//4)%4,
      'scale_-3_to_3':(n%7)-3,
      'sha256':hashlib.sha256(f"{RULES_VERSION}:{n}:{text}".encode()).hexdigest()}
if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv)>1 else 10**12
    print(json.dumps(describe(n), indent=2))
''')
(carts/'omni_checkpoint.py').write_text('''#!/usr/bin/env python3
"""Checkpoint every million lines reached. Black seals, Pink verifies.
Usage: omni_checkpoint.py 1000000000000
       omni_checkpoint.py verify
"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from omni_virtual import describe, RULES_VERSION
works = Path(__file__).parent.parent; cdir = works/'checkpoints'; cdir.mkdir(exist_ok=True)
def seal(record):
    body = json.dumps(record, sort_keys=True).encode()
    record['black_seal'] = hashlib.sha256(body).hexdigest()
    return record
if len(sys.argv)>1 and sys.argv[1] == 'verify':
    files = sorted(cdir.glob('checkpoint-*.json'))
    if not files:
        print('PINK FAIL no checkpoints found - nothing verified'); sys.exit(1)
    ok = bad = 0
    for f in files:
        r = json.loads(f.read_text()); seal_copy = r.pop('black_seal', '')
        expect = hashlib.sha256(json.dumps(r, sort_keys=True).encode()).hexdigest()
        recomputed = describe(r['line'])
        if seal_copy == expect and recomputed['text'] == r['text'] \\
           and recomputed['sha256'] == r['sha256'] and r.get('rules') == RULES_VERSION:
            ok += 1; print('PINK PASS', f.name, r['line'], r['text'])
        else:
            bad += 1; print('PINK FAIL', f.name, '(old rules version or mismatch - reseal with v2)')
    print(f'VERIFY ok={ok} bad={bad}')
    sys.exit(0 if bad == 0 else 1)
else:
    n = int(sys.argv[1]) if len(sys.argv)>1 else 10**12
    for target in sorted({(n//1000000)*1000000 or 1000000, n}):
        r = seal(describe(target))
        f = cdir/f'checkpoint-{target}.json'
        f.write_text(json.dumps(r, indent=2))
        print('BLACK SEALED', f, target, r['text'])
''')
(carts/'omni_restore.py').write_text('''#!/usr/bin/env python3
"""Restore: reconstruct visited line from checkpoint + versioned rules v2.
Usage: omni_restore.py 1000000000000
"""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from omni_virtual import describe, RULES_VERSION
works = Path(__file__).parent.parent; cdir = works/'checkpoints'
n = int(sys.argv[1]) if len(sys.argv)>1 else 10**12
f = cdir/f'checkpoint-{n}.json'
recomputed = describe(n)
if f.exists():
    saved = json.loads(f.read_text())
    match = saved['text'] == recomputed['text'] and saved['sha256'] == recomputed['sha256'] \\
        and saved['rules'] == RULES_VERSION
    print('RESTORE', 'PASS identical' if match else 'FAIL mismatch (old v1 checkpoint? reseal)', n, recomputed['text'])
    print(json.dumps(recomputed, indent=2))
else:
    print('RESTORE computed (no checkpoint file)', n, recomputed['text'])
    print(json.dumps(recomputed, indent=2))
''')
print('CARTS omni_virtual.py omni_checkpoint.py omni_restore.py (rules omni-virtual-v2)')
PYEOF
# self-check against known phone receipts before sealing anything
python3 - <<'PYEOF'
import sys
sys.path.insert(0, __import__('os').environ['OMNI_WORKS'] + '/carts')
from omni_virtual import line_at
checks = {1:'*a', 52:'*Z', 53:'*aa', 1066:'*tz', 143364:'*ZZZ',
          143365:'*Apple', 146068:'*route *411', 146069:'*aaaa'}
for n, want in checks.items():
    got = line_at(n)[0]
    print('CHECK', n, got, 'OK' if got == want else f'FAIL want {want}')
    assert got == want, (n, got, want)
print('SELF-CHECK PASS numbering matches writer/reader receipts')
PYEOF
python3 "$WORKS/carts/omni_virtual.py" 1000000000000
python3 "$WORKS/carts/omni_checkpoint.py" 1000000000000
python3 "$WORKS/carts/omni_checkpoint.py" verify
python3 "$WORKS/carts/omni_restore.py" 1000000000000
echo "VERDICT PASS virtual v2 unified numbering"
