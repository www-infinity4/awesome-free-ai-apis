#!/data/data/com.termux/files/usr/bin/bash
# One run, two owed receipts: Awaken #2376 on phone + Omni Indexer morning run.
# PASS only on verified end state. Nothing deleted, nothing overwritten.
set -u
FAIL=0
echo "=== AWAKEN PHONE CHECK DEC25 $(date) ==="

REPO=""
for d in "$HOME/QuantaPhi" "$HOME/quantaphi" "$HOME/BubblesOS/QuantaPhi" "$HOME/storage/shared/QuantaPhi"; do
  [ -d "$d/.git" ] && { REPO="$d"; break; }
done
if [ -z "$REPO" ]; then
  REPO=$(find "$HOME" -maxdepth 3 -type d -name QuantaPhi 2>/dev/null | head -n 1)
fi
if [ -z "$REPO" ] || [ ! -d "$REPO/.git" ]; then
  echo "BLOCKED QuantaPhi repo not found on phone - tell Bubbles where it lives"
  FAIL=1
else
  echo "repo: $REPO"
  cd "$REPO" || exit 1
  if [ -n "$(git status --porcelain 2>/dev/null)" ]; then
    echo "BLOCKED repo has uncommitted changes - not pulling over your work"
    git status --short | head -n 20
    FAIL=1
  else
    echo "pulling main..."
    if git pull --ff-only > "$HOME/.awaken_pull.log" 2>&1; then tail -n 5 "$HOME/.awaken_pull.log"; else tail -n 5 "$HOME/.awaken_pull.log"; echo "BLOCKED git pull failed - see above"; FAIL=1; fi
    echo "head: $(git rev-parse --short HEAD 2>/dev/null)"
  fi
  for f in src/awaken-indexer.mjs src/test/awaken-indexer.test.mjs; do
    if [ -f "$f" ]; then echo "found $f $(sha256sum "$f" | cut -c1-16)"; else echo "BLOCKED missing $f - pull did not bring Awaken"; FAIL=1; fi
  done
  H=$(sha256sum src/awaken-indexer.mjs 2>/dev/null | cut -c1-16)
  if [ "$H" = "858c1e7910f8aacf" ]; then echo "awaken hash MATCHES merged #2376"; else echo "BLOCKED awaken hash $H != merged 858c1e7910f8aacf"; FAIL=1; fi
  if command -v node >/dev/null 2>&1 && [ -f src/test/awaken-indexer.test.mjs ]; then
    echo "running awaken tests..."
    if node --test src/test/awaken-indexer.test.mjs > "$HOME/.awaken_test.log" 2>&1; then tail -n 15 "$HOME/.awaken_test.log"; echo "awaken tests PASS"; else tail -n 15 "$HOME/.awaken_test.log"; echo "BLOCKED awaken tests failed"; FAIL=1; fi
  else
    echo "BLOCKED node missing or test file missing - tests not run"; FAIL=1
  fi
fi

echo "--- omni indexer (morning script) ---"
if [ -f "$HOME/BubblesOS/omni-indexer/omni_indexer.py" ]; then
  python3 "$HOME/BubblesOS/omni-indexer/omni_indexer.py" 'c*ode 43 411' && echo "omni indexer on phone: RAN" || { echo "BLOCKED omni indexer run failed"; FAIL=1; }
else
  echo "BLOCKED omni indexer not on phone yet - morning script omni_indexer_dec25.sh not run"
  FAIL=1
fi

if [ "$FAIL" -eq 0 ]; then
  echo "VERDICT PASS awaken on phone + tests + omni indexer ran - paste whole output"
else
  echo "VERDICT BLOCKED see BLOCKED lines above - paste whole output, Bubbles fixes next"
fi
