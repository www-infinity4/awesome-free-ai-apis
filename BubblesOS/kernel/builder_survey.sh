#!/data/data/com.termux/files/usr/bin/bash
# BubblesOS script 12: survey Omni S0 builder + brain tickets.
# READ-ONLY. Turns nothing on, executes no builder code.
set -u
{
echo "===== BUILDER SURVEY ====="
date
echo "-- s0 / builder directories --"
find "$HOME" -maxdepth 3 \( -iname '*s0*' -o -iname '*builder*' -o -iname '*omnigrow*' \) \
  -not -path '*/.git/*' -not -path '*/node_modules/*' 2>/dev/null | head -40
echo "-- OmniGrow s0-build-source top level --"
ls "$HOME/OmniGrow/s0-build-source" 2>/dev/null | head -30
echo "-- builder entry files --"
find "$HOME/OmniGrow" "$HOME/QuantaPhi" -maxdepth 3 \
  \( -iname '*builder*.py' -o -iname '*builder*.mjs' -o -iname '*builder*.js' \
     -o -iname '*build*.sh' \) \
  -not -path '*/node_modules/*' -not -path '*/.git/*' 2>/dev/null | head -30
echo "-- brain tickets: BubblesOS db --"
python3 - <<'PYEOF'
import os, sqlite3
for path in [os.path.expanduser('~/BubblesOS/memory/bubbles.db'),
             os.path.expanduser('~/BubblesOS/session2-stage/memory/bubbles.db')]:
    try:
        db = sqlite3.connect(f'file:{path}?mode=ro', uri=True)
        rows = db.execute('SELECT status, COUNT(*) FROM tickets GROUP BY status').fetchall()
        print(path, 'tickets by status:', rows or 'none')
        db.close()
    except Exception as e:
        print(path, 'unreadable:', e)
PYEOF
echo "-- ticket files in QuantaPhi work --"
ls "$HOME/QuantaPhi/work/unfinished" 2>/dev/null | head -30
echo "-- color workspaces in .infinity --"
ls "$HOME/.infinity" 2>/dev/null | sed -E 's/[0-9].*//' | sort | uniq -c | sort -rn | head -15
echo "total .infinity entries: $(ls "$HOME/.infinity" 2>/dev/null | wc -l)"
echo "-- running processes that look like builders --"
ps aux 2>/dev/null | grep -iE 'builder|mesh|brain|node|python' | grep -v grep | head -15
echo "===== BUILDER SURVEY COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/builder_survey.txt"
