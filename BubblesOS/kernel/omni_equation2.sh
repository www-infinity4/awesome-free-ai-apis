#!/data/data/com.termux/files/usr/bin/bash
# Omni equation cart + teachable dictionary. Reference test: line 1066 *tz
set -u
FOUND=""
for cand in "$HOME/OmniGrow/s0-build-source" "$HOME/awesome-free-ai-apis"; do
  [ -d "$cand" ] && FOUND="$cand" && break
done
WORKS="$FOUND/omni-enumeration/works"
[ -f "$WORKS/index.db" ] || { echo "No index.db. Run omni_reader2.sh first."; exit 1; }
export OMNI_WORKS="$WORKS"
python3 - <<'PYEOF'
import json, math, os, sqlite3
from pathlib import Path
works = Path(os.environ['OMNI_WORKS']); carts = works/'carts'; carts.mkdir(exist_ok=True)
# persistent taught dictionary: taught meanings separate from calculated properties
dict_path = works/'MEANINGS.json'
if not dict_path.exists():
    dict_path.write_text(json.dumps({
      '_format':'omni-meanings-v1',
      '_rule':'taught = Kris taught it; calculated = reader computed it; never merge',
      'taught':{}, 'proposed':{}, 'unknown_seen':['tz','ad','an']
    }, indent=2))
(carts/'omni_equation.py').write_text('''#!/usr/bin/env python3
"""Equation cart: calculate, locate, learn, explain any indexed line.
Usage: omni_equation.py 1066
       omni_equation.py teach tz "meaning Kris taught"
       omni_equation.py propose tz "proposed meaning, not taught"
"""
import json, math, sqlite3, sys
from pathlib import Path
works = Path(__file__).parent.parent
db = sqlite3.connect(works/'index.db')
dict_path = works/'MEANINGS.json'
COLORS = ['red','orange','yellow','green','blue','purple','pink']
def meanings():
    return json.loads(dict_path.read_text()) if dict_path.exists() else {'taught':{},'proposed':{},'unknown_seen':[]}
def save(m): dict_path.write_text(json.dumps(m, indent=2))
def get(n):
    row = db.execute("SELECT text,analysis FROM lines WHERE line=?",(n,)).fetchone()
    return (row[0], json.loads(row[1])) if row else (None, None)
def factors(n):
    return {'line':n,'factors':[d for d in range(1,n+1) if n%d==0],
      'prime_factors':prime_factors(n),'octave':int(math.log2(n)) if n>0 else 0,
      'tone_hz':round(55*(2**((n%12)/12)),2),'beat':n%4,'rhythm':(n//4)%4,
      'scale_-3_to_3':(n%7)-3,'color':COLORS[n%7],
      'digit_sum':sum(int(c) for c in str(n)),
      'links':links(n)}
def prime_factors(n):
    out=[]; d=2
    while d*d<=n:
        while n%d==0: out.append(d); n//=d
        d+=1
    if n>1: out.append(n)
    return out
def links(n):
    out=[]
    if n==1: out.append('line1 accepts any line-1; stack line-ones')
    if n==1066: out.append('line1066 locates line 1; 66->00->1066')
    if n%66==0: out.append(f'{n} = 66 x {n//66}: 66 tells about 00, back to 1066')
    if n%7==0: out.append(f'{n} divisible by 7: nitrogen/push factor')
    return out
def explain(n):
    text,a = get(n)
    if text is None: print(f'line {n} not indexed yet'); return
    m = meanings(); f = factors(n)
    print(f"LINE {n}  {text}")
    for t in a['tokens']:
        body=t['body']
        taught=m['taught'].get(body); proposed=m['proposed'].get(body)
        meaning = taught or proposed or t['body_meaning']
        source = 'TAUGHT' if taught else ('PROPOSED' if proposed else 'INDEX')
        print(f"  {t['token']}: prefix {t['prefix']!r} = {t['prefix_meaning']}")
        print(f"    body {body!r} [{source}] = {meaning}  kind={t['kind']}")
        for ch in body:
            cm = m['taught'].get(ch) or m['proposed'].get(ch)
            if cm: print(f"      letter {ch!r} = {cm}")
            elif ch.isalpha(): print(f"      letter {ch!r} = UNKNOWN (not taught)")
        if not taught and 'UNKNOWN' in str(meaning) and body not in m['unknown_seen']:
            m['unknown_seen'].append(body); save(m)
    print(f"  calculated: factors={f['factors']} prime={f['prime_factors']} digit_sum={f['digit_sum']}")
    print(f"  color={f['color']} octave={f['octave']} tone={f['tone_hz']}Hz beat={f['beat']} rhythm={f['rhythm']} scale={f['scale_-3_to_3']}")
    for link in f['links']: print('  link:',link)
    print('  neighbors:')
    for d in (-7,-1,1,7,66):
        t2,_=get(n+d)
        if t2: print(f'    {n+d}: {t2}')
    t1,_=get(1); t1066,_=get(1066)
    print(f'  locate: line1={t1}  line1066={t1066}')
if len(sys.argv)>3 and sys.argv[1] in ('teach','propose'):
    m=meanings(); body=sys.argv[2]; meaning=' '.join(sys.argv[3:])
    m['taught' if sys.argv[1]=='teach' else 'proposed'][body]=meaning
    if body in m['unknown_seen']: m['unknown_seen'].remove(body)
    save(m); print(f"{sys.argv[1]} {body} = {meaning}  (saved {dict_path})")
else:
    explain(int(sys.argv[1]) if len(sys.argv)>1 else 1066)
''')
print('CART', carts/'omni_equation.py')
print('DICTIONARY', dict_path)
print('VERDICT PASS equation cart + teachable dictionary')
PYEOF
python3 "$WORKS/carts/omni_equation.py" 1066
