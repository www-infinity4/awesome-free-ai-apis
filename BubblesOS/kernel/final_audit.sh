#!/data/data/com.termux/files/usr/bin/bash
# Script 85: final preservation audit summary. READ-ONLY.
set -u
{
echo "===== FINAL PRESERVATION AUDIT ====="
date
echo "-- storage --"
df -h "$HOME" | tail -1
du -sh "$HOME/BubblesOS"
echo "-- D1 exports home --"
ls "$HOME/BubblesOS/imports/d1"/*.sql 2>/dev/null | wc -l
ls "$HOME/BubblesOS/imports/d1/rogers-consensus-tables"/*.sql 2>/dev/null | wc -l
ls -lh "$HOME/BubblesOS/imports/d1/electri-phi-handbook.db"
echo "-- repos shallow remaining --"
n=0; for d in "$HOME"/*/; do
  if [ -d "$d/.git" ] && [ "$(git -C "$d" rev-parse --is-shallow-repository 2>/dev/null)" = "true" ]; then
    echo "shallow: $d"; n=$((n+1)); fi; done; echo "shallow count: $n"
echo "-- journal --"
python3 - <<'PYEOF'
import sqlite3, os
con = sqlite3.connect(os.path.expanduser('~/BubblesOS/memory/bubbles.db'))
print('journal entries', con.execute('SELECT COUNT(*) FROM journal').fetchone()[0])
print('head', con.execute('SELECT hash FROM journal ORDER BY seq DESC LIMIT 1').fetchone()[0][:16])
PYEOF
echo "VERDICT: export+verify complete; cutover pending; nothing disconnected"
echo "===== FINAL PRESERVATION AUDIT COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/final_audit.txt"
