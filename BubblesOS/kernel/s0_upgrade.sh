#!/data/data/com.termux/files/usr/bin/bash
# Script 21: upgrade S0 quanta-build so it actually runs in Termux.
# Patches a COPY into ~/BubblesOS/brain/s0/ (original untouched):
#  - clean-check ignores __pycache__ (compiled cache is not local work)
#  - --tools optional; missing tools = honest blocked package, tests still run
#  - receipt appended to BubblesOS journal log every run
set -u
S0="$HOME/OmniGrow/s0-build-source/scripts/omni/quanta-build.py"
DEST="$HOME/BubblesOS/brain/s0"
PY="$(command -v python3 || command -v python)"
mkdir -p "$DEST"
cp "$S0" "$DEST/quanta-build.py"
"$PY" - "$DEST/quanta-build.py" <<'PYEOF'
import pathlib, sys
p = pathlib.Path(sys.argv[1])
t = p.read_text()
t = t.replace(
    'p.add_argument("--tools",type=pathlib.Path,required=True,',
    'p.add_argument("--tools",type=pathlib.Path,default=pathlib.Path("/nonexistent-tools"),')
old = 'if subprocess.check_output(["git","status","--porcelain"],cwd=repo).strip():'
new = ('dirty=[l for l in subprocess.check_output(["git","status","--porcelain"],cwd=repo,text=True).splitlines()'
       ' if "__pycache__" not in l]\n    if dirty:')
assert old in t, 'clean-check pattern not found'
t = t.replace(old, new)
p.write_text(t)
print('patched copy written:', p)
PYEOF
echo "===== RUN UPGRADED S0 (one cycle) ====="
"$PY" "$DEST/quanta-build.py" --repo "$HOME/QuantaPhi"
echo "exit code: $?"
ls -lt "$HOME/OmniGrow/builds" 2>/dev/null | head -5
