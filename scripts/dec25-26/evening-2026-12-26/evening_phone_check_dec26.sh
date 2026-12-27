#!/data/data/com.termux/files/usr/bin/bash
# One run, four owed phone receipts: lab #2381, awaken exact-key #2381,
# wallet diagnostic #2380, resonance Phase 2 #2384. PASS only on verified tests.
# Nothing deleted, nothing overwritten, no pull over uncommitted work.
set -u
FAIL=0
echo "=== EVENING PHONE CHECK DEC26 $(date) ==="
REPO=""
for d in "$HOME/QuantaPhi" "$HOME/quantaphi" "$HOME/BubblesOS/QuantaPhi" "$HOME/storage/shared/QuantaPhi"; do
  [ -d "$d/.git" ] && { REPO="$d"; break; }
done
if [ -z "$REPO" ]; then REPO=$(find "$HOME" -maxdepth 3 -type d -name QuantaPhi 2>/dev/null | head -n 1); fi
if [ -z "$REPO" ] || [ ! -d "$REPO/.git" ]; then
  echo "BLOCKED QuantaPhi repo not found on phone - tell Bubbles where it lives"
  echo "VERDICT BLOCKED repo not found - paste whole output"
  exit 1
fi
echo "repo: $REPO"
cd "$REPO" || exit 1
if [ -n "$(git status --porcelain 2>/dev/null)" ]; then
  echo "BLOCKED repo has uncommitted changes - not pulling over your work"
  git status --short | head -n 20
  FAIL=1
else
  echo "pulling main..."
  if git pull --ff-only > "$HOME/.evening_pull.log" 2>&1; then tail -n 5 "$HOME/.evening_pull.log"; else tail -n 5 "$HOME/.evening_pull.log"; echo "BLOCKED git pull failed - see above"; FAIL=1; fi
fi
echo "head: $(git rev-parse --short HEAD 2>/dev/null)"
for f in src/omni_index_lab.py src/awaken-indexer.mjs src/wallet-diagnostic.mjs src/resonance_phase2.py; do
  if [ -f "$f" ]; then echo "found $f $(sha256sum "$f" | cut -c1-16)"; else echo "BLOCKED missing $f"; FAIL=1; fi
done
run() {
  name="$1"; shift
  echo "--- $name ---"
  if "$@" > "$HOME/.evening_test.log" 2>&1; then tail -n 6 "$HOME/.evening_test.log"; echo "$name PASS"; else tail -n 20 "$HOME/.evening_test.log"; echo "BLOCKED $name failed"; FAIL=1; fi
}
if command -v python3 >/dev/null 2>&1; then
  run "lab tests 17" python3 -m unittest discover -s src/test -p 'test_omni_index_lab.py'
  run "resonance tests 16" python3 -m unittest discover -s src/test -p 'test_resonance_phase2.py'
else echo "BLOCKED python3 missing"; FAIL=1; fi
if command -v node >/dev/null 2>&1; then
  run "awaken tests 10" node --test src/test/awaken-indexer.test.mjs
  run "wallet diagnostic tests 11" node --test src/test/wallet-diagnostic.test.mjs
else echo "BLOCKED node missing"; FAIL=1; fi
if [ "$FAIL" -eq 0 ]; then
  echo "VERDICT PASS lab+awaken+wallet+resonance on phone - paste whole output"
else
  echo "VERDICT BLOCKED see BLOCKED lines above - paste whole output, Bubbles fixes next"
fi
