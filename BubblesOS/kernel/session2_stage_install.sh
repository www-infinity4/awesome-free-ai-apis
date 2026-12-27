#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 9: install GPT Session 2 into session2-stage ONLY,
# run its 43 tests on the phone, migrate a COPY of the preservation
# backup. Live kernel and live database untouched.
set -u
umask 077
BUBBLES_HOME="${BUBBLES_HOME:-$HOME/BubblesOS}"
STAGE="$BUBBLES_HOME/session2-stage"
PY="$(command -v python3 || command -v python)"
MD="$(ls -t "$HOME"/storage/downloads/BubblesOS_Session2*.md 2>/dev/null | head -1)"
{
echo "===== SESSION 2 STAGE INSTALL ====="
date
[ -n "$MD" ] || { echo "no BubblesOS_Session2*.md in Downloads"; exit 1; }
echo "doc: $MD"
echo "sha256: $(sha256sum "$MD" | awk '{print $1}')"
echo "expected: 19a11803c9850312070912773757e5276f21815631a56450ddd00c49ce041bdc"
mkdir -p "$STAGE"/{kernel,api,tests,memory,logs}
cp "$MD" "$STAGE/"
MD="$MD" STAGE="$STAGE" "$PY" <<'PYEOF'
import os, pathlib, re
root, doc = pathlib.Path(os.environ["STAGE"]), pathlib.Path(os.environ["MD"])
expected = set("""api/client.py api/health.py api/keys.py api/local_api.py
api/speech.py kernel/backup.py kernel/gates.py kernel/inspect_memory.py
kernel/journal_v2.py kernel/portable.py kernel/transfer.py
tests/test_api.py tests/test_gates.py tests/test_journal_v2.py
tests/test_recovery.py tests/test_session2.py tests/vectors.json
tests/verify.cjs""".split())
pieces = re.findall(
    r'^### File: `([a-z0-9_./]+)`\n\n[`]{3}(?:python|json|javascript)\n(.*?)^[`]{3}$',
    doc.read_text(encoding='utf-8'), re.M | re.S)
assert len(pieces) == len(expected) and {p for p, _ in pieces} == expected, 'file set mismatch'
for name, body in pieces:
    target = root / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(body, encoding='utf-8')
print(len(pieces), 'files extracted')
PYEOF
touch "$STAGE/kernel/__init__.py" "$STAGE/api/__init__.py" "$STAGE/tests/__init__.py"
echo "===== RUN TESTS ON PHONE ====="
cd "$STAGE" && "$PY" -m unittest discover -s tests 2>&1 | tail -4
if command -v node >/dev/null 2>&1; then
  cd "$STAGE" && node tests/verify.cjs
else
  echo "node not found - JavaScript vectors skipped on phone"
fi
echo "===== MIGRATE COPY OF PRESERVATION BACKUP ====="
SRC="$BUBBLES_HOME/backups/20261214-230615-405039/bubbles.db"
if [ -f "$SRC" ] && [ ! -e "$STAGE/memory/bubbles.db" ]; then
  cp -p "$SRC" "$STAGE/memory/bubbles.db"
  chmod 600 "$STAGE/memory/bubbles.db"
  cd "$STAGE" && "$PY" -m kernel.journal_v2 --db memory/bubbles.db init
  cd "$STAGE" && "$PY" -m kernel.journal_v2 --db memory/bubbles.db verify
else
  echo "skipped: source missing or stage db already exists"
fi
echo "live database untouched: $BUBBLES_HOME/memory/bubbles.db"
echo "===== SESSION 2 STAGE INSTALL COMPLETE ====="
} | tee "$BUBBLES_HOME/logs/session2_stage_install.txt"
