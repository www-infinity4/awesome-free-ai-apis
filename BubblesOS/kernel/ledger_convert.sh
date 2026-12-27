#!/data/data/com.termux/files/usr/bin/bash
# Script 93: convert infinity-ledger + starquest-ledger D1 dumps to
# Session 4 snapshots + manifests, in one run.
# Lessons from Brain baked in: affinity types normalized up front,
# shard hash = snapshot file hash, FTS virtual/shadow tables skipped
# (index rebuilds; creating FTS crashed Termux), empty tables kept,
# snapshot closed with no -wal/-journal left behind. Staging only:
# reads exports, writes ~/BubblesOS/session4-input, touches nothing live.
set -u
set -o pipefail
mkdir -p "$HOME/BubblesOS/logs" "$HOME/BubblesOS/session4-input"
{
echo "===== LEDGER CONVERT ====="
date
python3 - <<'PYEOF'
import hashlib, json, os, re, sqlite3, sys

HOME = os.path.expanduser('~')
SRC = os.path.join(HOME, 'BubblesOS/imports/d1')
OUT = os.path.join(HOME, 'BubblesOS/session4-input')
KINDS = ['infinity-ledger', 'starquest-ledger']
SHADOW = ('_data', '_idx', '_docsize', '_config', '_content')

def affinity(t):
    t = (t or 'TEXT').upper()
    if 'INT' in t: return 'INTEGER'
    if any(x in t for x in ('CHAR', 'CLOB', 'TEXT')): return 'TEXT'
    if 'BLOB' in t or t == '': return 'BLOB'
    if any(x in t for x in ('REAL', 'FLOA', 'DOUB')): return 'REAL'
    return 'NUMERIC'

def statements(sql):
    buf = ''
    for line in sql.splitlines(True):
        buf += line
        if sqlite3.complete_statement(buf):
            yield buf
            buf = ''
    if buf.strip():
        yield buf

def convert(kind):
    dump = os.path.join(SRC, kind + '.sql')
    if not os.path.isfile(dump):
        print('FAIL missing export', dump)
        print(' exports present:', sorted(f for f in os.listdir(SRC)
              if f.endswith('.sql')) if os.path.isdir(SRC) else 'no dir')
        return None
    print(kind, 'dump bytes', os.path.getsize(dump), flush=True)
    sql = open(dump, encoding='utf-8', errors='replace').read()
    # First pass: find virtual tables so their shadows can be skipped too.
    virtual = set()
    for st in statements(sql):
        m = re.search(r'CREATE\s+VIRTUAL\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?'
                      r'["`\[]?([A-Za-z_][A-Za-z_0-9]*)', st, re.I)
        if m:
            virtual.add(m.group(1))
    skip = set(virtual)
    for v in virtual:
        skip.update(v + s for s in SHADOW)
    snap_name = kind + '.sqlite'
    snap = os.path.join(OUT, snap_name)
    for ext in ('', '-wal', '-journal', '-shm'):
        if os.path.exists(snap + ext):
            os.unlink(snap + ext)
    con = sqlite3.connect(snap)
    con.execute('PRAGMA journal_mode=DELETE')
    kept = dropped = 0
    for st in statements(sql):
        head = st.strip()[:200].upper()
        target = None
        m = re.search(r'(?:CREATE\s+(?:VIRTUAL\s+)?TABLE|INSERT\s+INTO|'
                      r'CREATE\s+(?:UNIQUE\s+)?INDEX\s+\S+\s+ON|'
                      r'CREATE\s+TRIGGER\s+\S+\s+(?:BEFORE|AFTER|INSTEAD\s+OF)'
                      r'\s+\S+\s+ON)\s+(?:IF\s+NOT\s+EXISTS\s+)?'
                      r'["`\[]?([A-Za-z_][A-Za-z_0-9]*)', st, re.I)
        if m:
            target = m.group(1)
        if target in skip or 'CREATE VIRTUAL' in head:
            dropped += 1
            continue
        try:
            con.execute(st)
            kept += 1
        except Exception as e:
            # Indexes/triggers/views are rebuildable; a failed one must
            # not lose the table data. Anything else is a real failure.
            if head.startswith(('CREATE INDEX', 'CREATE UNIQUE',
                                'CREATE TRIGGER', 'CREATE VIEW')):
                print(' skip rebuildable', head.split('(')[0][:60],
                      str(e)[:80])
                dropped += 1
            else:
                print('FAIL', kind, str(e)[:160])
                print(' statement:', st.strip()[:160])
                con.close()
                return None
    con.commit()
    tables = []
    names = [r[0] for r in con.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "AND name NOT LIKE 'sqlite_%' ORDER BY name")]
    for name in names:
        if name in skip:
            continue
        if not re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', name) \
                or name.lower().startswith('s4_'):
            print('FAIL table name Session 4 cannot take:', name)
            con.close()
            return None
        cols = {}
        for r in con.execute(f'PRAGMA table_xinfo("{name}")'):
            if r[6]:  # hidden/generated column: rebuild cannot insert it
                print('FAIL generated/hidden column', name, r[1])
                con.close()
                return None
            cols[r[1]] = affinity(r[2])
        if not cols:
            print('FAIL no columns', name)
            con.close()
            return None
        rows = con.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
        tables.append({'name': name, 'file': snap_name, 'columns': cols,
                       'rows': rows, 'sha256': '', 'search': []})
        print(' ok', name, 'rows', rows, flush=True)
    integrity = con.execute('PRAGMA integrity_check').fetchone()[0]
    con.commit()
    con.close()
    if integrity != 'ok':
        print('FAIL integrity', kind, integrity)
        return None
    h = hashlib.sha256()
    with open(snap, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    digest = h.hexdigest()
    for t in tables:
        t['sha256'] = digest
    manifest = {'database': kind, 'tables': tables}
    mpath = os.path.join(OUT, kind + '-manifest.json')
    open(mpath, 'w').write(json.dumps(manifest, indent=2))
    mhash = hashlib.sha256(open(mpath, 'rb').read()).hexdigest()
    print(kind, 'tables', len(tables),
          'rows', sum(t['rows'] for t in tables),
          'statements kept', kept, 'skipped', dropped,
          'virtual skipped', sorted(virtual) or 'none')
    print(kind, 'integrity ok snapshot bytes', os.path.getsize(snap))
    print(kind, 'manifest', mpath)
    print(kind, 'manifest sha256', mhash)
    return mpath, mhash

results = {}
for kind in KINDS:
    r = convert(kind)
    if r:
        results[kind] = r
print('converted', len(results), 'of', len(KINDS))
for kind, (mpath, mhash) in results.items():
    print('NEXT', kind)
    print(' cd ~/BubblesOS/session4-code && python3 rebuild.py', mpath)
    print(' hash to paste at prompt:', mhash)
sys.exit(0 if len(results) == len(KINDS) else 1)
PYEOF
rc=$?
echo "===== LEDGER CONVERT COMPLETE rc=$rc ====="
exit $rc
} | tee "$HOME/BubblesOS/logs/ledger_convert.txt"
