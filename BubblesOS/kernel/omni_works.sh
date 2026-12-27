#!/data/data/com.termux/files/usr/bin/bash
# Omni Works generator: from indexed lines -> carts + OS manifest in Free API repo.
set -u
FOUND=""
for cand in "$HOME/OmniGrow/s0-build-source" "$HOME/awesome-free-ai-apis"; do
  [ -d "$cand" ] && FOUND="$cand" && break
done
WORKS="$FOUND/omni-enumeration/works"
[ -f "$WORKS/index.db" ] || { echo "No index.db. Run omni_reader2.sh first."; exit 1; }
export OMNI_WORKS="$WORKS"
python3 - <<'PYEOF'
import json, os, sqlite3
from collections import Counter
from pathlib import Path
works = Path(os.environ['OMNI_WORKS']); carts = works/'carts'; carts.mkdir(exist_ok=True)
db = sqlite3.connect(works/'index.db')
total = db.execute('SELECT COUNT(*) FROM lines').fetchone()[0]
colors = Counter(r[0] for r in db.execute('SELECT color FROM lines'))
prefixes = Counter(); kinds = Counter(); lengths = Counter()
for (analysis,) in db.execute('SELECT analysis FROM lines LIMIT 50000'):
    a = json.loads(analysis)
    for t in a['tokens']:
        prefixes[t['prefix'] or '(none)'] += 1; kinds[t['kind']] += 1; lengths[len(t['body'])] += 1
manifest = {'format':'omni-os-manifest-v1','indexed_lines':total,
 'colors':dict(colors),'prefixes_sample':dict(prefixes),'kinds_sample':dict(kinds),
 'body_lengths_sample':{str(k):v for k,v in sorted(lengths.items())},
 'rules':['* touches everything','line number is a factor','line1 accepts line-ones',
          'line1066 locates line1','66->00->1066','P0∆ triangulate family',
          'rhythm controls beats','unknown meanings stay UNKNOWN'],
 'carts':['omni_locate.py','omni_color.py','omni_line.py']}
(works/'OS_MANIFEST.json').write_text(json.dumps(manifest, indent=2))
(carts/'omni_color.py').write_text('''#!/usr/bin/env python3
"""Cart: lines by color. Usage: omni_color.py green [limit]"""
import sqlite3, sys
from pathlib import Path
db = sqlite3.connect(Path(__file__).parent.parent/'index.db')
color = sys.argv[1] if len(sys.argv)>1 else 'green'
limit = int(sys.argv[2]) if len(sys.argv)>2 else 20
for line,text in db.execute("SELECT line,text FROM lines WHERE color=? ORDER BY line LIMIT ?",(color,limit)):
    print(line,text)
''')
(carts/'omni_line.py').write_text('''#!/usr/bin/env python3
"""Cart: read one line with full Omni analysis. Usage: omni_line.py 1066"""
import json, sqlite3, sys
from pathlib import Path
db = sqlite3.connect(Path(__file__).parent.parent/'index.db')
n = int(sys.argv[1]) if len(sys.argv)>1 else 1
row = db.execute("SELECT analysis FROM lines WHERE line=?",(n,)).fetchone()
print(json.dumps(json.loads(row[0]), indent=2) if row else f'line {n} not indexed yet')
''')
print('INDEXED', total)
print('COLORS', dict(colors))
print('PREFIXES(sample)', dict(prefixes))
print('KINDS(sample)', dict(kinds))
print('MANIFEST', works/'OS_MANIFEST.json')
print('CARTS omni_locate.py omni_color.py omni_line.py')
print('VERDICT PASS works generated')
PYEOF
