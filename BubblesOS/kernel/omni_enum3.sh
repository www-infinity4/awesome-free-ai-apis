#!/data/data/com.termux/files/usr/bin/bash
# Omni enumeration generator. One command per line. Never stacked.
# Order: *a *b ... *Z, then *aa *ab ... pairs, triples, then dictionary *Apple *asteroid *ample...
# * = touches everything, connection to anything anywhere (Kris teaching 2026-12-16).
# Runs until STOP file or Ctrl-C. Commits to local repo every 30 min. Resume-safe.
set -u
# Output ends up in the Free API repo: that is where the AI being built reads programs.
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
  echo "Free API repo not found on phone; using $REPO (move folder into repo later)"
fi
mkdir -p "$REPO/chunks" "$REPO/state"
cd "$REPO" || exit 1
[ -d .git ] || git init -q
git config user.name >/dev/null 2>&1 || git config user.name "Kris Watson"
git config user.email >/dev/null 2>&1 || git config user.email "kris@infinity4.local"
cat > README.md <<'EOF'
# OmniCodeEnum
One Omni command per line. * touches everything: connection to anything, anywhere.
Order: single letters, pairs, triples, then dictionary words, then symbols (*$ */ ...).
Generated on phone in Termux. Scanner reads chunks in a separate terminal.
EOF
echo "Omni enumeration running. Repo: $REPO"
echo "Stop: touch $REPO/STOP   (or Ctrl-C)"
python3 - <<'PYEOF'
import itertools, os, string, subprocess, time
from pathlib import Path
repo = Path(os.environ.get('OMNI_REPO', Path.home()/'OmniCodeEnum'))
chunks = repo/'chunks'; state = repo/'state'/'position.txt'
CHUNK = int(os.environ.get('OMNI_CHUNK','500'))
MAX_SECONDS = int(os.environ.get('OMNI_MAX_SECONDS','0'))  # 0 = all night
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
    # relationships: *word *6 *1 *3 style lines, one per line
    for w in dictionary():
        for code in ('6','1','3','7','54','55','411'):
            yield f'*{w} *{code}'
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
        time.sleep(float(os.environ.get('OMNI_DELAY','1')))  # ~100 lines/sec, all-night safe
    if (repo/'STOP').exists():
        print('STOP file found'); break
    if MAX_SECONDS and time.time() - start >= MAX_SECONDS:
        print('time limit reached'); break
flush(final=True)
print('DONE lines', count)
PYEOF
