#!/data/data/com.termux/files/usr/bin/bash
# Omni notes crawler: AI identifies patterns from Kris's own notes/repos.
# Extracted candidates go to proposed with source file. Taught stays Kris-only.
set -u
FOUND=""
for cand in "$HOME/OmniGrow/s0-build-source" "$HOME/awesome-free-ai-apis"; do
  [ -d "$cand" ] && FOUND="$cand" && break
done
WORKS="$FOUND/omni-enumeration/works"; mkdir -p "$WORKS"
export OMNI_WORKS="$WORKS"
python3 - <<'PYEOF'
import json, os, re
from pathlib import Path
works = Path(os.environ['OMNI_WORKS'])
dict_path = works/'MEANINGS.json'
m = json.loads(dict_path.read_text()) if dict_path.exists() else {'taught':{},'proposed':{},'unknown_seen':[]}
# Kris-taught 2026-12-16 22:34 CST
taught_now = {
 'Z':'switch (by design, like S, 2, 5)', 'S':'switch (by design, like Z, 2, 5)',
 '2':'switch (by design, like 5, Z, S)', '5':'switch (by design, like 2, Z, S)',
 'f':'uses - to center and level a far right or left character into center, level headed',
 't':'uses - to center and level a far right or left character into center, level headed',
}
m.setdefault('taught',{}).update(taught_now)
for k in taught_now:
    if k in m.get('unknown_seen',[]): m['unknown_seen'].remove(k)
# crawl Kris notes/repos for Omni pattern candidates
roots = [Path.home()/r for r in ('QuantaPhi','OmniGrow','BubblesOS','Moltnook','Omni-Phi','c13b0-knowledge')]
pat = re.compile(r'(?m)^\s*[-*]?\s*`?([A-Za-z0-9_*#@$&/+\-∆|]{1,12})`?\s*(?:=|:|means|is)\s+(.{4,120})$')
candidates = []
for root in roots:
    if not root.exists(): continue
    for p in root.rglob('*'):
        if p.suffix.lower() not in ('.md','.txt','.json') or '.git' in p.parts or 'node_modules' in p.parts: continue
        if 'omni-enumeration' in p.parts: continue
        try: text = p.read_text(errors='ignore')[:200000]
        except Exception: continue
        if 'omni' not in text.lower() and 'bubble' not in text.lower(): continue
        for key, meaning in pat.findall(text):
            if key.lower() in ('http','https','the','and','for','th','this','status','client','output','color','quantaphi'): continue
            if len(key) > 4 and not any(c in key for c in '*#@$∆|'): continue
            ctx = meaning.lower()
            if not any(w in ctx for w in ('omni','bubble','switch','center','level','locate','triangulat','import','export','rerout','decide','engineer','investigat','nitrogen','octave','tone','beat','rhythm','touches','connection')): continue
            candidates.append({'key':key,'candidate':meaning.strip(),
                               'source':str(p.relative_to(Path.home()))})
            if len(candidates) >= 500: break
# dedupe, keep source provenance, proposed only
seen=set(); uniq=[]
for c in candidates:
    k=(c['key'],c['candidate'][:60])
    if k not in seen: seen.add(k); uniq.append(c)
m['note_candidates'] = uniq[:200]
dict_path.write_text(json.dumps(m, indent=2))
out = works/'NOTE_CANDIDATES.md'
out.write_text('# Omni note candidates (proposed, source-cited, not taught)\n\n' +
  '\n'.join(f"- `{c['key']}` candidate: {c['candidate']}  (source: {c['source']})" for c in uniq[:200]) + '\n')
print('TAUGHT added:', ', '.join(taught_now))
print('NOTE candidates:', len(uniq))
for c in uniq[:10]: print(' ', c['key'], '->', c['candidate'][:80], '|', c['source'])
print('DICTIONARY', dict_path)
print('CANDIDATES', out)
print('VERDICT PASS notes crawled, proposed separated from taught')
PYEOF
