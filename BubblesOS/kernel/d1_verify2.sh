#!/data/data/com.termux/files/usr/bin/bash
# Script 80: verify exports, progress per file, big files hash-only.
set -u
{
echo "===== D1 VERIFY 2 ====="
date
python3 - <<'PYEOF'
import hashlib, os, sqlite3, tempfile
d = os.path.expanduser('~/BubblesOS/imports/d1')
files = sorted(f for f in os.listdir(d) if f.endswith('.sql'))
ok = fail = hashed = 0
for f in files:
    path = os.path.join(d, f)
    size = os.path.getsize(path)
    print('checking', f, size, flush=True)
    h = hashlib.sha256(open(path,'rb').read()).hexdigest()[:12]
    if size > 50_000_000:
        print(' hash-only', h); hashed += 1; continue
    try:
        with tempfile.NamedTemporaryFile(suffix='.db', delete=False) as t:
            tmp = t.name
        con = sqlite3.connect(tmp)
        con.executescript(open(path, encoding='utf-8', errors='replace').read())
        ic = con.execute('PRAGMA integrity_check').fetchone()[0]
        tables = con.execute(
            "SELECT COUNT(*) FROM sqlite_master WHERE type='table'"
        ).fetchone()[0]
        con.close(); os.unlink(tmp)
        print(' restore', ic, 'tables', tables, 'hash', h)
        ok += 1 if ic == 'ok' else 0
        fail += 0 if ic == 'ok' else 1
    except Exception as e:
        print(' FAIL', str(e)[:150]); fail += 1
print(f'RESULT restored-ok {ok} fail {fail} hash-only {hashed} of {len(files)}')
print('VERDICT', 'PASS' if fail == 0 else 'FAILURES ABOVE')
PYEOF
echo "===== D1 VERIFY 2 COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/d1_verify2.txt"
