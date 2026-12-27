#!/data/data/com.termux/files/usr/bin/bash
# 2-of-3 recovery: split checkpoint into 3 shares, any 2 restore, corrupt rejected.
# XOR parity: share3 = share1 XOR share2 (padded). Black seals, Pink verifies.
set -u
FOUND=""
for cand in "$HOME/OmniGrow/s0-build-source" "$HOME/awesome-free-ai-apis"; do
  [ -d "$cand" ] && FOUND="$cand" && break
done
WORKS="$FOUND/omni-enumeration/works"; mkdir -p "$WORKS/carts" "$WORKS/shares"
export OMNI_WORKS="$WORKS"
python3 - <<'PYEOF'
import hashlib, json, os, sys
from pathlib import Path
works = Path(os.environ['OMNI_WORKS']); carts = works/'carts'; shares = works/'shares'
(carts/'omni_recover23.py').write_text('''#!/usr/bin/env python3
"""2-of-3 checkpoint recovery. Any 2 shares restore, corrupt share rejected.
Share format JSON: {index, length, data_hex, sha256}
share1=first half, share2=second half, share3=XOR parity padded.
Usage: omni_recover23.py split <file> | restore <out> <shareA> <shareB>
"""
import hashlib, json, sys
from pathlib import Path
def xor(a,b): return bytes(x^y for x,y in zip(a,b))
def split(path, outdir):
    data = Path(path).read_bytes(); half = (len(data)+1)//2
    s1, s2 = data[:half], data[half:]
    s2p = s2 + b"\\0"*(half-len(s2)); s3 = xor(s1, s2p)
    for i, chunk in enumerate([s1,s2,s3],1):
        rec = {'index':i,'length':len(data),'half':half,'data_hex':chunk.hex(),
               'sha256':hashlib.sha256(chunk).hexdigest()}
        f = Path(outdir)/f'share{i}.json'; f.write_text(json.dumps(rec))
        print('SHARE', i, f, len(chunk), 'bytes')
def load(p):
    r = json.loads(Path(p).read_text()); chunk = bytes.fromhex(r['data_hex'])
    if hashlib.sha256(chunk).hexdigest() != r['sha256']:
        print('REJECT corrupt share', p); return None
    r['chunk'] = chunk; return r
def restore(out, pa, pb):
    a, b = load(pa), load(pb)
    if not a or not b: print('RESTORE FAIL corrupt share'); return False
    pair = {a['index']:a, b['index']:b}; length = a['length']; half = a['half']
    if 1 in pair and 2 in pair: data = pair[1]['chunk'] + pair[2]['chunk']
    elif 1 in pair and 3 in pair: data = pair[1]['chunk'] + xor(pair[1]['chunk'], pair[3]['chunk'])
    elif 2 in pair and 3 in pair:
        s2p = pair[2]['chunk'] + b"\\0"*(half-len(pair[2]['chunk']))
        data = xor(s2p, pair[3]['chunk']) + pair[2]['chunk']
    else: print('RESTORE FAIL need 2 distinct shares'); return False
    data = data[:length]; Path(out).write_bytes(data)
    print('RESTORED', out, len(data), hashlib.sha256(data).hexdigest()[:16]); return True
if __name__ == '__main__':
    if sys.argv[1]=='split': split(sys.argv[2], sys.argv[3])
    elif sys.argv[1]=='restore': sys.exit(0 if restore(sys.argv[2],sys.argv[3],sys.argv[4]) else 1)
''')
# test on trillion checkpoint
ckpt = works/'checkpoints'/'checkpoint-1000000000000.json'
if not ckpt.exists():
    ckpt.write_text(json.dumps({'line':1000000000000,'text':'*XDhHRjN','rules':'omni-virtual-v2'}))
orig = hashlib.sha256(ckpt.read_bytes()).hexdigest()
sys.path.insert(0,str(carts))
import subprocess
subprocess.run([sys.executable,str(carts/'omni_recover23.py'),'split',str(ckpt),str(shares)],check=True)
ok=0
for pair in [(1,2),(1,3),(2,3)]:
    out = shares/f'restored-{pair[0]}{pair[1]}.json'
    r = subprocess.run([sys.executable,str(carts/'omni_recover23.py'),'restore',str(out),
        str(shares/f'share{pair[0]}.json'),str(shares/f'share{pair[1]}.json')],
        capture_output=True,text=True)
    match = out.exists() and hashlib.sha256(out.read_bytes()).hexdigest()==orig
    print(f'PAIR {pair} {"PASS" if match else "FAIL"}', r.stdout.strip())
    ok += match
# corrupt test
bad = json.loads((shares/'share1.json').read_text()); bad['data_hex']='00'+bad['data_hex'][2:]
(shares/'share-bad.json').write_text(json.dumps(bad))
r = subprocess.run([sys.executable,str(carts/'omni_recover23.py'),'restore',str(shares/'restored-bad.json'),
    str(shares/'share-bad.json'),str(shares/'share2.json')],capture_output=True,text=True)
print('CORRUPT', 'PASS rejected' if r.returncode!=0 else 'FAIL accepted', r.stdout.strip())
print(f'VERDICT {"PASS" if ok==3 and r.returncode!=0 else "FAIL"} 2-of-3 recovery {ok}/3 pairs, corrupt rejected')
PYEOF
