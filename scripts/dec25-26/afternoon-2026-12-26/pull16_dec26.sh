#!/usr/bin/env bash
# pull16 Dec26: phone-verify today's merged packets (wallet #2380, lab #2381,
# Lush #2382). Carousel #2383 NOT merged yet (1 failing check), so the
# Neosporin/Blue Star test buttons are EXPECTED still in index.html on main.
# Read-only except git pull --ff-only. No secrets, nothing deleted.
set -u
set -o pipefail
echo "=== PULL16 DEC26 $(date) ==="
if [ ! -d "$HOME/QuantaPhi/.git" ]; then
  echo "VERDICT BLOCKED no repo at $HOME/QuantaPhi - paste whole output"
  exit 1
fi
cd "$HOME/QuantaPhi" || { echo "VERDICT BLOCKED cannot cd"; exit 1; }
git pull --ff-only 2>&1 | tail -n 6
echo "HEAD $(git rev-parse --short HEAD)"
git log --oneline -3
FAIL=0
run_node() {
  if [ -f "$1" ]; then
    echo "--- node --test $1"
    if node --test "$1" 2>&1 | tail -n 8; then echo "OK $1"; else echo "FAIL $1"; FAIL=1; fi
  else
    echo "MISSING $1"; FAIL=1
  fi
}
run_node src/test/wallet-diagnostic.test.mjs
run_node src/test/awaken-indexer.test.mjs
run_node src/test/lush-quick-cards.test.mjs
if [ -f src/test/test_omni_index_lab.py ]; then
  echo "--- python lab tests"
  if python3 -m unittest discover -s src/test -p 'test_omni_index_lab.py' 2>&1 | tail -n 5; then
    echo "OK lab python"
  else
    echo "FAIL lab python"; FAIL=1
  fi
else
  echo "MISSING src/test/test_omni_index_lab.py"; FAIL=1
fi
echo "--- carousel test buttons on main (expected PRESENT until #2383 merges)"
grep -c "oracle-essentials-jumps" index.html || echo "0 jumps found"
if [ "$FAIL" -eq 0 ]; then
  echo "VERDICT PASS pull16 wallet+lab+lush tests on phone - paste whole output"
else
  echo "VERDICT BLOCKED pull16 some test missing/failed above - paste whole output"
fi
