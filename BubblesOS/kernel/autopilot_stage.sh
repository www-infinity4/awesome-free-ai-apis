#!/data/data/com.termux/files/usr/bin/bash
# Script 95: autopilot gate staging test. Session 4 operations.py, temp home only.
# Proves the narrowed gate in staging code; live Brain gate is NOT changed by this.
set -u
{
echo "===== AUTOPILOT STAGE ====="
date
cd "$HOME/BubblesOS/session4-code"
python3 - <<'PYEOF'
import sqlite3, tempfile
from pathlib import Path
import operations

cases = [
    ('build auto-runs', 'build', 'complete'),
    ('repair auto-runs', 'repair', 'complete'),
    ('toolbox auto-runs', 'toolbox', 'complete'),
    ('secret parked for owner', 'secret', 'owner_approval_required'),
    ('payment parked for owner', 'payment', 'owner_approval_required'),
    ('credential parked for owner', 'credential', 'owner_approval_required'),
    ('unknown refused', 'launch-missiles', 'unsupported'),
]
ok = 0
with tempfile.TemporaryDirectory() as td:
    home = Path(td)
    for name, job, want in cases:
        got = operations.job(job, home)
        print(name, got, 'OK' if got == want else f'FAIL want {want}')
        ok += got == want
    db = sqlite3.connect(home / 'jobs.sqlite')
    rows = db.execute(
        "select name, state, notice from jobs order by id").fetchall()
    db.close()
    print('jobs recorded', rows)
    notice_ok = len(rows) == 3 and all(
        r[1] == 'complete' and r[2] == 'queued' for r in rows)
    print('task-complete notices queued', 'OK' if notice_ok else 'FAIL')
    ok += notice_ok
total = len(cases) + 1
print(f'RESULT {ok}/{total}')
print('VERDICT', 'PASS' if ok == total else 'FAIL')
print('NOTE staging gate only; live autopilot unchanged until cutover')
PYEOF
echo "===== AUTOPILOT STAGE COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/autopilot_stage.txt"
