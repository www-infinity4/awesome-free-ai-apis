#!/data/data/com.termux/files/usr/bin/bash
# Script 81: pink-verify the Brain tables script 79 brought home.
# Script 80 only checks the top-level .sql files in imports/d1; the
# 28 Brain tables live in imports/d1/rogers-consensus-tables and are
# NOT covered by it. This script covers them: streaming hash checked
# against script 79's MANIFEST.txt, restore-test + integrity check
# for every table up to 20 MB, hash-only for the two that should not
# be restore-tested here (the 1.33 GB screenshot chunks and the FTS5
# message index, which rebuilds from bubbles_messages).
# Smallest first, so memory tables verify first and progress is
# visible immediately. Every line flushes; nothing looks frozen.
# No network, no token, nothing on Cloudflare touched, nothing deleted
# except its own throwaway restore copies.
set -u
mkdir -p "$HOME/BubblesOS/logs"
{
echo "===== BRAIN VERIFY TABLES (pink) ====="
date
python3 - <<'PYEOF'
import hashlib, os, sqlite3, sys

sys.stdout.reconfigure(line_buffering=True)
DEST = os.path.expanduser('~/BubblesOS/imports/d1/rogers-consensus-tables')
LOGDIR = os.path.expanduser('~/BubblesOS/logs')
RESTORE_LIMIT = 20_000_000
HASH_ONLY = {
    'robot_visual_evidence_chunks.sql':
        '1.33 GB screenshot chunks; hash-sealed, restore is its own step',
    'bubbles_message_index.sql':
        'FTS5 index; rebuilds from bubbles_messages',
}

if not os.path.isdir(DEST):
    print('FAIL no Brain tables dir:', DEST)
    print('RESULT restored-ok 0 hash-only 0 fail 1 of 0')
    print('VERDICT FAIL - script 79 output not found, nothing verified')
    sys.exit(0)

manifest = {}
mpath = os.path.join(DEST, 'MANIFEST.txt')
if os.path.exists(mpath):
    for line in open(mpath, encoding='utf-8', errors='replace'):
        parts = line.split()
        if len(parts) >= 3 and not line.startswith('#'):
            manifest[parts[1]] = (parts[0], parts[2])
print('manifest entries:', len(manifest))

files = [f for f in os.listdir(DEST) if f.endswith('.sql')]
files.sort(key=lambda f: os.path.getsize(os.path.join(DEST, f)))
print('brain table files:', len(files), '(smallest first)')

ok = hashed = fail = 0
for name in files:
    path = os.path.join(DEST, name)
    size = os.path.getsize(path)
    print('checking', name, size, flush=True)
    if size == 0:
        print(' FAIL empty file'); fail += 1; continue
    h = hashlib.sha256()
    done = 0
    with open(path, 'rb') as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b''):
            h.update(chunk); done += len(chunk)
            if size > 100_000_000 and done % (256 << 20) < (1 << 20):
                print(' hashing', done, 'of', size, flush=True)
    digest = h.hexdigest()
    expected = manifest.get(name)
    if expected and expected[0] != digest:
        print(' FAIL hash does not match MANIFEST.txt', digest[:12])
        fail += 1; continue
    sealed = 'manifest-match' if expected else 'no-manifest-entry'
    if name in HASH_ONLY or size > RESTORE_LIMIT:
        why = HASH_ONLY.get(name, 'over 20 MB restore limit')
        print(' hash-only', digest[:12], sealed, '-', why)
        hashed += 1; continue
    tmp = os.path.join(LOGDIR, '.brain_verify_tmp.db')
    try:
        if os.path.exists(tmp):
            os.unlink(tmp)
        con = sqlite3.connect(tmp)
        with open(path, encoding='utf-8', errors='replace') as fh:
            con.executescript(fh.read())
        ic = con.execute('PRAGMA integrity_check').fetchone()[0]
        tables = [r[0] for r in con.execute(
            "SELECT name FROM sqlite_master WHERE type='table' "
            "AND name NOT LIKE 'sqlite_%'")]
        rows = 0
        for t in tables:
            try:
                rows += con.execute(
                    'SELECT COUNT(*) FROM "' + t.replace('"', '""') + '"'
                ).fetchone()[0]
            except sqlite3.Error:
                pass
        con.close()
        if ic == 'ok':
            print(' restore ok tables', len(tables), 'rows', rows,
                  'hash', digest[:12], sealed)
            ok += 1
        else:
            print(' FAIL integrity_check =', ic); fail += 1
    except Exception as e:
        print(' FAIL restore error:', str(e)[:150]); fail += 1
    finally:
        try:
            os.unlink(tmp)
        except OSError:
            pass

print(f'RESULT restored-ok {ok} hash-only {hashed} fail {fail} '
      f'of {len(files)}')
if fail == 0 and files:
    print('VERDICT PASS - Brain memory tables restore on the phone; '
          'hash-only files are sealed, not restore-proven. '
          'Nothing disconnected.')
else:
    print('VERDICT FAILURES ABOVE - do not disconnect anything yet')
PYEOF
echo "===== BRAIN VERIFY TABLES COMPLETE ====="
} | tee "$HOME/BubblesOS/logs/brain_verify_tables.txt"
