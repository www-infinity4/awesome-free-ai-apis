#!/data/data/com.termux/files/usr/bin/bash
# Script 76: pink-verify D1 exports on the phone. No network, no token,
# nothing on Cloudflare touched. Hashes every .sql export, restore-tests
# each one up to 200 MB into a throwaway SQLite database, integrity-checks
# it, counts tables and rows, then deletes the throwaway copy.
# The big Brain export (>200 MB) is hash-sealed here; its full restore
# test is its own step so this one stays fast.
set -u
mkdir -p "$HOME/BubblesOS/logs"
{
echo "===== D1 VERIFY IMPORTS (pink) ====="
date
python3 - << 'PYEOF'
import hashlib, os, sqlite3, sys, tempfile

d1dir = os.path.expanduser('~/BubblesOS/imports/d1')
logdir = os.path.expanduser('~/BubblesOS/logs')
LIMIT = 200 * 1024 * 1024
expected_missing_ok = {'electri-phi-handbook.sql', 'rogers-consensus.sql'}

if not os.path.isdir(d1dir):
    print('FAIL no imports dir:', d1dir); sys.exit(1)

files = sorted(f for f in os.listdir(d1dir) if f.endswith('.sql'))
print(f'exports found: {len(files)}')
manifest = []
passed = failed = hash_only = 0

for name in files:
    path = os.path.join(d1dir, name)
    size = os.path.getsize(path)
    h = hashlib.sha256()
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b''):
            h.update(chunk)
    digest = h.hexdigest()
    manifest.append(f'{digest}  {size}  {name}')
    if size == 0:
        print(f'FAIL {name} empty file'); failed += 1; continue
    if size > LIMIT:
        print(f'HASH-ONLY {name} {size} bytes sha256={digest[:16]}... (restore test is its own step)')
        hash_only += 1; continue
    tmp = tempfile.NamedTemporaryFile(suffix='.db', delete=False)
    tmp.close()
    try:
        con = sqlite3.connect(tmp.name)
        with open(path, 'r', encoding='utf-8', errors='replace') as fh:
            con.executescript(fh.read())
        integrity = con.execute('PRAGMA integrity_check').fetchone()[0]
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
        rows = 0
        for t in tables:
            try:
                rows += con.execute(
                    'SELECT COUNT(*) FROM "' + t.replace('"', '""') + '"'
                ).fetchone()[0]
            except sqlite3.Error:
                pass
        con.close()
        if integrity == 'ok':
            print(f'PASS {name} {size} bytes tables={len(tables)} rows={rows} sha256={digest[:16]}...')
            passed += 1
        else:
            print(f'FAIL {name} integrity_check={integrity}'); failed += 1
    except Exception as e:
        print(f'FAIL {name} restore error: {str(e)[:160]}'); failed += 1
    finally:
        try: os.unlink(tmp.name)
        except OSError: pass

with open(os.path.join(logdir, 'd1_manifest.txt'), 'w') as fh:
    fh.write('\n'.join(manifest) + '\n')
print(f'manifest written: ~/BubblesOS/logs/d1_manifest.txt ({len(manifest)} entries)')
for name in sorted(expected_missing_ok):
    if name not in files:
        print(f'NOT HOME YET {name}')
print(f'RESULT pass={passed} hash_only={hash_only} fail={failed} total={len(files)}')
if failed == 0 and files:
    print('VERDICT exports on phone are restorable SQLite. Nothing disconnected.')
else:
    print('VERDICT do not disconnect anything yet - failures above need repair first.')
PYEOF
echo "===== D1 VERIFY IMPORTS COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/d1_verify.txt"
