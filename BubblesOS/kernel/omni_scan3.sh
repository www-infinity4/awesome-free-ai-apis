#!/data/data/com.termux/files/usr/bin/bash
# Omni scanner v3: separate terminal. Starts at newest lines (no backlog flood),
# identifies intent through known Omni meanings. Unknown stays UNKNOWN.
set -u
FOUND=""
for cand in "$HOME/OmniGrow/s0-build-source" "$HOME/awesome-free-ai-apis" "$HOME/OmniGrow/source/awesome-free-ai-apis"; do
  [ -d "$cand" ] && FOUND="$cand" && break
done
[ -z "$FOUND" ] && FOUND=$(find "$HOME" -maxdepth 4 -type d -name 'awesome-free-ai-apis' 2>/dev/null | head -1)
if [ -n "$FOUND" ]; then REPO="${OMNI_REPO:-$FOUND/omni-enumeration}"; else REPO="${OMNI_REPO:-$HOME/OmniCodeEnum}"; fi
echo "Scanning: $REPO"
python3 - "$REPO" <<'PYEOF'
import sys, time
from pathlib import Path
repo = Path(sys.argv[1]); chunks = repo/'chunks'
KNOWN = {
 '*':'touches everything, connection to anything anywhere',
 '#':'location / gives red bubbles to import (context)',
 '@':'at a place or person / script location (context)',
 '&':'and, deep view, massive/far-future info',
 '$':'money, intelligence line switching',
 '/':'push of data', '-':'draw/pull/extract', '0':'honing/triangulating/locating',
 '_':'underscoring significance of what follows',
 '1':'single','2':'couple','3':'family','4':'Hollywood','6':"has someone's back",
 '7':'gamble, nitrogen, push from God','9':'weapon','54':'saves lives',
 '55':"don't drive at something",'411':'information',
 'red':'rerouting node','blue':'imports red','yellow':'exports from red',
 'orange':'decides yellow-red','purple':'decides blue-red',
 'green':'engineer, directs blue+yellow','pink':'white methods investigate red',
}
def read_line(line):
    out = []
    for part in line.strip().split():
        body = part[1:] if part.startswith('*') else part
        meaning = KNOWN.get(body.lower()) or KNOWN.get(body) or 'UNKNOWN (not taught)'
        out.append(f'{part} = * touches everything -> {body}: {meaning}')
    return ' | '.join(out)
files = sorted(chunks.glob('chunk-*.txt')) if chunks.exists() else []
seen = {}
for f in files[:-1]:
    seen[f.name] = len(f.read_text(errors='ignore').splitlines())
if files:
    lines = files[-1].read_text(errors='ignore').splitlines()
    seen[files[-1].name] = max(0, len(lines) - 20)  # show last 20 as proof, then follow
print('Omni scanner watching', chunks, '- Ctrl-C to stop', flush=True)
while True:
    files = sorted(chunks.glob('chunk-*.txt')) if chunks.exists() else []
    for f in files:
        lines = f.read_text(errors='ignore').splitlines()
        start = seen.get(f.name, 0)
        for line in lines[start:]:
            print(read_line(line), flush=True)
        seen[f.name] = len(lines)
    time.sleep(5)
PYEOF
