#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 8: install GPT Phase 3 into phase3-stage ONLY,
# run its tests on the phone, migrate a COPY of the preservation
# backup database, verify. Live kernel and live database untouched.
set -u
umask 077
BUBBLES_HOME="${BUBBLES_HOME:-$HOME/BubblesOS}"
MD="$HOME/storage/downloads/BubblesOS_Phase3_Implementation.md"
STAGE="$BUBBLES_HOME/phase3-stage"
PY="$(command -v python3 || command -v python)"
{
echo "===== PHASE 3 STAGE INSTALL ====="
date
[ -f "$MD" ] || { echo "missing $MD"; exit 1; }
echo "doc sha256: $(sha256sum "$MD" | awk '{print $1}')"
echo "expected:   ea0b2105980c9f7f9466e18d3d1734c9467a8abe10afd77c9c992992059269e5"
mkdir -p "$STAGE"/{kernel,api,tests,memory,journal,logs,backups,imports}
cp "$MD" "$STAGE/"
MD="$MD" STAGE="$STAGE" "$PY" <<'PYEOF'
import os, pathlib, re
text = pathlib.Path(os.environ["MD"]).read_text()
stage = pathlib.Path(os.environ["STAGE"])
pattern = re.compile(r'### File: `([^`]+)`\s*```python\n(.*?)```', re.S)
count = 0
for path, code in pattern.findall(text):
    p = stage / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(code)
    count += 1
    print("extracted", path)
print("files extracted:", count)
PYEOF
touch "$STAGE/kernel/__init__.py" "$STAGE/api/__init__.py" "$STAGE/tests/__init__.py"
echo "===== RUN TESTS ON PHONE ====="
cd "$STAGE" && "$PY" -m unittest discover -s tests 2>&1 | tail -5
echo "===== MIGRATE COPY OF PRESERVATION BACKUP ====="
SRC="$BUBBLES_HOME/backups/20261214-230615-405039/bubbles.db"
if [ -f "$SRC" ] && [ ! -e "$STAGE/memory/bubbles.db" ]; then
  cp -p "$SRC" "$STAGE/memory/bubbles.db"
  chmod 600 "$STAGE/memory/bubbles.db"
  cd "$STAGE" && "$PY" -m kernel.journal_v2 init
  cd "$STAGE" && "$PY" -m kernel.journal_v2 verify
else
  echo "skipped: source missing or stage db already exists"
fi
echo "live database untouched: $BUBBLES_HOME/memory/bubbles.db"
echo "===== PHASE 3 STAGE INSTALL COMPLETE ====="
} | tee "$BUBBLES_HOME/logs/phase3_stage_install.txt"
