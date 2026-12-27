#!/data/data/com.termux/files/usr/bin/bash
# Omni enumeration generator v6. One command per line. Never stacked.
# FIX vs v5 (pink audit 2026-12-16 night): v5 deduped chunks preserving first
# occurrence, then resumed by skipping that many stream lines. If merged chunks
# were scrambled (migration copies one chunk set over another, extra chunks
# remain), the deduped order is not the stream order: resume would skip lines
# never written and rewrite lines already present, and line numbers would lie.
# v6 verifies chunk content against the exact stream prefix for the saved
# position; on any mismatch it backs up chunks, rewrites the canonical prefix,
# and only then resumes. Backup is kept; nothing is lost.
# * = touches everything, connection to anything anywhere (Kris teaching 2026-12-16).
# FIXES vs v3 (pink audit of 2026-12-16 receipt):
#  1. v3 bash found the Free API repo but never exported it to python, so chunks
#     kept writing to ~/OmniCodeEnum and the scanner watched an empty folder.
#     v4 migrates those chunks into the Free API repo, verifies the count, and
#     writes there. Source folder is kept, not deleted.
#  2. v3 stream ended after triples+dictionary (~143k lines, ~25 min total).
#     v4 continues to 4-letter, then 5-letter combos after words/symbols/
#     relationships, so it truly runs all night.
#  3. Writes a fixed scanner (omni_scan3.sh) that starts at the newest lines
#     instead of flooding the terminal with the whole backlog.
# Stop: touch <repo>/omni-enumeration/STOP  (or Ctrl-C). Commits every 30 min.
set -u
FOUND=""
for cand in "$HOME/OmniGrow/s0-build-source" "$HOME/awesome-free-ai-apis" "$HOME/OmniGrow/source/awesome-free-ai-apis"; do
  [ -d "$cand" ] && FOUND="$cand" && break
done
if [ -z "$FOUND" ]; then
  FOUND=$(find "$HOME" -maxdepth 4 -type d -name 'awesome-free-ai-apis' 2>/dev/null | head -1)
fi
if [ -n "$FOUND" ]; then
  REPO="${OMNI_REPO:-$FOUND/omni-enumeration}"
  echo "Free API repo found: $FOUND"
else
  REPO="${OMNI_REPO:-$HOME/OmniCodeEnum}"
  echo "Free API repo not found on phone; using $REPO"
fi
export OMNI_REPO="$REPO"
mkdir -p "$REPO/chunks" "$REPO/state"

# --- migrate v3 output from ~/OmniCodeEnum if it is ahead of the destination ---
SRC="$HOME/OmniCodeEnum"
if [ "$SRC" != "$REPO" ] && [ -f "$SRC/state/position.txt" ]; then
  src_pos=$(cat "$SRC/state/position.txt" 2>/dev/null || echo 0)
  dest_pos=0
  [ -f "$REPO/state/position.txt" ] && dest_pos=$(cat "$REPO/state/position.txt" 2>/dev/null || echo 0)
  case "$src_pos" in *[!0-9]*) src_pos=0;; esac
  case "$dest_pos" in *[!0-9]*) dest_pos=0;; esac
  if [ "$src_pos" -gt "$dest_pos" ]; then
    echo "Migrating $src_pos lines from $SRC into $REPO ..."
    cp -a "$SRC/chunks/." "$REPO/chunks/" || { echo "MIGRATE FAIL copying chunks"; exit 1; }
    cp -a "$SRC/state/position.txt" "$REPO/state/position.txt" || { echo "MIGRATE FAIL copying state"; exit 1; }
    echo "Migrated. Source kept at $SRC (not deleted)."
  else
    echo "Destination already at $dest_pos lines; no migration needed."
  fi
fi

# --- verify destination content before writing more ---
# Canonical stream definitions below must match the generator at the bottom.
python3 - <<'PYEOF'
import itertools, os, string
from pathlib import Path
repo = Path(os.environ['OMNI_REPO'])
state = repo/'state'/'position.txt'
pos = int(state.read_text()) if state.exists() else 0
files = sorted((repo/'chunks').glob('chunk-*.txt'))
existing = []
for f in files:
    existing += f.read_text(errors='ignore').splitlines()
total = len(existing)
first = existing[0] if existing else None
last = existing[-1] if existing else None
print(f'verify: state={pos} chunk_lines={total} chunks={len(files)} first={first} last={last}', flush=True)

letters = string.ascii_lowercase + string.ascii_uppercase
symbols = "$/\\#@&%!?+-_=<>~^|()[]{}:;,.0123456789'\"`"
seed_words = """Apple asteroid ample bubble bubbles infinity quanta phi omni code radio music
avatar complete zeus oracle octave star quest wallet ticket brain memory journal kernel
green blue red yellow orange purple pink black white nitrogen carbon calcium scandium
aluminum magnesium cesium xenon sulfur genesis sampson connection touches everything
anywhere command program build repair import export decide investigate engineer route""".split()
def dictionary():
    words = []
    for cand in ['/usr/share/dict/words', str(Path.home()/'words.txt')]:
        p = Path(cand)
        if p.exists():
            words += [w.strip() for w in p.read_text(errors='ignore').splitlines() if w.strip().isalpha()]
    seen=set(); out=[]
    for w in seed_words + words:
        k=w.lower()
        if k not in seen: seen.add(k); out.append(w)
    return out
def stream():
    for n in (1,2,3):
        for combo in itertools.product(letters, repeat=n):
            yield '*' + ''.join(combo)
    for w in dictionary():
        yield '*' + w
        yield '*' + w.capitalize()
    for s in symbols:
        yield '*' + s
    for a in symbols:
        for b in letters:
            yield '*' + a + b
    for w in dictionary():
        for code in ('6','1','3','7','54','55','411'):
            yield f'*{w} *{code}'
    for n in (4,5):
        for combo in itertools.product(letters, repeat=n):
            yield '*' + ''.join(combo)

canonical = list(itertools.islice(stream(), pos))
if existing != canonical:
    dupes = total - len(set(existing))
    print(f'REPAIR: chunks do not match stream prefix for state={pos} '
          f'(chunk_lines={total} duplicates={dupes}); backup, then rewrite canonical prefix')
    import shutil, time
    backup = repo/f'chunks-backup-{int(time.time())}'
    if files:
        shutil.copytree(repo/'chunks', backup)
    for f in files: f.unlink()
    for i in range(0, len(canonical), 500):
        (repo/'chunks'/f'chunk-{i//500:06d}.txt').write_text('\n'.join(canonical[i:i+500])+'\n')
    state.write_text(str(pos))
    # read back and prove it
    back = []
    for f in sorted((repo/'chunks').glob('chunk-*.txt')):
        back += f.read_text(errors='ignore').splitlines()
    assert back == canonical, 'REPAIR FAIL readback mismatch'
    # note: the stream itself contains a few duplicate commands (e.g. *Apple
    # from seed + capitalize, *phi/*red from triples + dictionary); position
    # counting includes them, so canonical equality - not uniqueness - is proof.
    print(f'REPAIR PASS lines={len(back)} first={back[0] if back else None} '
          f'last={back[-1] if back else None} backup={backup}')
print('VERIFY PASS', flush=True)
PYEOF
[ $? -eq 0 ] || exit 1

cd "$REPO" || exit 1
[ -d .git ] || git init -q
git config user.name >/dev/null 2>&1 || git config user.name "Kris Watson"
git config user.email >/dev/null 2>&1 || git config user.email "kris@infinity4.local"
cat > README.md <<'EOF'
# OmniCodeEnum
One Omni command per line. * touches everything: connection to anything, anywhere.
Order: single letters, pairs, triples, dictionary words, symbols (*$ */ ...),
relationships (*apple *6 *1 *3), then 4-letter and 5-letter combos.
Generated on phone in Termux inside the Free API repo, where the AI being
built reads its programs. Scanner reads chunks in a separate terminal.
EOF

# --- fixed scanner, written next to this script's home in BubblesOS/kernel ---
mkdir -p "$HOME/BubblesOS/kernel"
cat > "$HOME/BubblesOS/kernel/omni_scan3.sh" <<'SCANEOF'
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
SCANEOF
chmod +x "$HOME/BubblesOS/kernel/omni_scan3.sh"
echo "Scanner written: ~/BubblesOS/kernel/omni_scan3.sh (run in second terminal)"

echo "Omni enumeration running. Repo: $REPO"
echo "Stop: touch $REPO/STOP   (or Ctrl-C)"
python3 - <<'PYEOF'
import itertools, os, string, subprocess, time
from pathlib import Path
repo = Path(os.environ['OMNI_REPO'])  # v4 fix: bash exports the Free API path
chunks = repo/'chunks'; state = repo/'state'/'position.txt'
CHUNK = int(os.environ.get('OMNI_CHUNK','500'))
MAX_SECONDS = int(os.environ.get('OMNI_MAX_SECONDS','0'))
COMMIT_EVERY = int(os.environ.get('OMNI_COMMIT_SECONDS','1800'))
start = time.time(); last_commit = time.time()
letters = string.ascii_lowercase + string.ascii_uppercase
symbols = "$/\\#@&%!?+-_=<>~^|()[]{}:;,.0123456789'\"`"
seed_words = """Apple asteroid ample bubble bubbles infinity quanta phi omni code radio music
avatar complete zeus oracle octave star quest wallet ticket brain memory journal kernel
green blue red yellow orange purple pink black white nitrogen carbon calcium scandium
aluminum magnesium cesium xenon sulfur genesis sampson connection touches everything
anywhere command program build repair import export decide investigate engineer route""".split()
def dictionary():
    words = []
    for cand in ['/usr/share/dict/words', str(Path.home()/'words.txt')]:
        p = Path(cand)
        if p.exists():
            words += [w.strip() for w in p.read_text(errors='ignore').splitlines() if w.strip().isalpha()]
    seen=set(); out=[]
    for w in seed_words + words:
        k=w.lower()
        if k not in seen: seen.add(k); out.append(w)
    return out
def stream():
    for n in (1,2,3):
        for combo in itertools.product(letters, repeat=n):
            yield '*' + ''.join(combo)
    for w in dictionary():
        yield '*' + w
        yield '*' + w.capitalize()
    for s in symbols:
        yield '*' + s
    for a in symbols:
        for b in letters:
            yield '*' + a + b
    for w in dictionary():
        for code in ('6','1','3','7','54','55','411'):
            yield f'*{w} *{code}'
    # v4: keep adding characters so it runs all night (4-letter = 7.3M lines)
    for n in (4,5):
        for combo in itertools.product(letters, repeat=n):
            yield '*' + ''.join(combo)
skip = int(state.read_text()) if state.exists() else 0
print(f'resuming after {skip} lines', flush=True)
count = skip; buf = []
def flush(final=False):
    global buf, last_commit
    if not buf: return
    idx = (count - len(buf)) // CHUNK
    f = chunks / f'chunk-{idx:06d}.txt'
    with f.open('a') as fh: fh.write('\n'.join(buf) + '\n')
    state.write_text(str(count))
    print(f'{count} lines -> {f.name}', flush=True)
    buf = []
    if final or time.time() - last_commit >= COMMIT_EVERY:
        subprocess.run(['git','add','-A'], cwd=repo)
        subprocess.run(['git','commit','-q','-m',f'Omni enumeration {count} lines'], cwd=repo)
        last_commit = time.time()
        print('committed', count, flush=True)
for i, line in enumerate(stream()):
    if i < skip: continue
    buf.append(line); count += 1
    if len(buf) >= CHUNK: flush()
    if count % 100 == 0:
        print(count, 'lines written so far, last:', line, flush=True)
        time.sleep(float(os.environ.get('OMNI_DELAY','1')))
    if (repo/'STOP').exists():
        print('STOP file found'); break
    if MAX_SECONDS and time.time() - start >= MAX_SECONDS:
        print('time limit reached'); break
flush(final=True)
print('DONE lines', count)
PYEOF
