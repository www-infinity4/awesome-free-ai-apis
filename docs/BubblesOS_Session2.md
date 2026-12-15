# BubblesOS — Work session 2 | Phase 3 replacement files

**[Direction]** Kris Watson · Bubbles / QuantaPhi / Robot Brain · December 14, 2026 · Android 15 and Termux target · staging only.

**[Verified]** The original 20 tests and 23 additional Python tests passed in isolated staging. Node independently reproduced six byte strings and digests. These results cover temporary fixtures on the authoring host. No owner phone test, deployment, disconnection, live kernel change or live database operation occurred.

**[Pattern]** Read this as a replacement tree. Each file heading occurs once. Copy its entire fenced body including the final newline. The four original test files are unchanged. Appendix files are part of the same tree.

## Evidence and scope

| Label | Scope |
|---|---|
| [Direction] | Requested constraint or goal |
| [Source] | Named source or supplied artifact |
| [Pattern] | Engineering rationale under the stated assumptions |
| [Prototype] | Implemented behavior, including all file bodies and their comments |
| [Verified] | Observed staging result with the named fixture or test |
| [Proposal] | Operator procedure or future integration |
| [Unverified] | Evidence still missing or limitation of the design |

**[Source]** Baseline BubblesOS_Phase3_Implementation.md, 1,101 lines. **[Verified]** SHA-256 `ea0b2105980c9f7f9466e18d3d1734c9467a8abe10afd77c9c992992059269e5`. Extraction produced 11 Python files. The unmodified suite passed before editing.

**[Verified]** Authoring runtimes were Python 3.12.16, SQLite 3.55.0 and Node v24.24.0. Python uses its standard library. Only the independent JavaScript check needs Node and its built-ins.

**[Direction]** Preserve all existing connections. Keep the single durable writer, passive replicas and existing services in place. No DNS, routing, account, background process, cloud, pairing or installation changes are part of this exercise.

### Reproduce in a fresh directory

**[Proposal]** Run from the directory containing this reviewed document, in private local storage with Python and Node already available. The extractor creates a new random directory, permits exactly the listed paths and refuses to overwrite files. Review code before running it. The tests create disposable databases and loopback servers on ephemeral ports. They never require production inputs. Keep the shell in the new directory for the remaining examples.

```sh
set -eu
umask 077
STAGE=$(mktemp -d ./bubbles-session2.XXXXXXXX)
python - "$STAGE" BubblesOS_Session2.md <<'PY'
from pathlib import Path
import re, sys
root,doc=map(Path,sys.argv[1:])
expected=set("""api/client.py
api/health.py
api/keys.py
api/local_api.py
api/speech.py
kernel/backup.py
kernel/gates.py
kernel/inspect_memory.py
kernel/journal_v2.py
kernel/portable.py
kernel/transfer.py
tests/test_api.py
tests/test_gates.py
tests/test_journal_v2.py
tests/test_recovery.py
tests/test_session2.py
tests/vectors.json
tests/verify.cjs""".split())
pieces=re.findall(r'^### File: `([a-z0-9_./]+)`\n\n[`]{3}(?:python|json|javascript)\n(.*?)^[`]{3}$',doc.read_text(encoding='utf-8'),re.M|re.S)
if len(pieces)!=len(expected) or {p for p,_ in pieces}!=expected:
    raise SystemExit('file set mismatch')
for name,body in pieces:
    target=root/name
    target.parent.mkdir(mode=0o700,exist_ok=True)
    with target.open('xb') as out:
        out.write(body.encode('utf-8'))
print(len(pieces),'files extracted')
PY
cd "$STAGE"
python -m unittest discover -s tests -v
node tests/verify.cjs
```

**[Proposal]** Stop on any missing file, failed assertion, runtime error or unexpected network requirement. Leave the directory for inspection. Rollback consists of leaving this isolated tree unused. No live restoration step is needed for this procedure. The tools accept filesystem paths, so do not point them at production or shared storage.

## 1. Verified journal checkpoints

**[Prototype]** Keep a Journal object alive for the writer. The initial scan validates SQLite integrity, sequence from zero, previous links, versions, canonical payloads, timestamps, hashes and any v1 migration seal. A v1-only database must first pass initialize on a disposable copy. The original legacy hash calculation, seal, v2 fields, genesis and migration boundary remain in place. No checkpoint table or additional journal event is required.

**[Prototype]** The private connection is serialized by a lock. A write uses BEGIN IMMEDIATE. Each call pins a snapshot before reading SQLite data_version on that same connection. The cache contains the verified sequence and hash, legacy count, data version and last committed sequence and hash. A fresh per-instance in-memory HMAC authenticates the tuple. No request parameter or database metadata supplies the checkpoint. A changed tag, missing anchor, lost committed tip or replaced file fails closed. The cache is published after commit. Failed writes roll back.

**[Prototype]** By design the verified prefix can lag the committed tip by one transaction. The next incremental call reads rows strictly above that prefix in sequence order and rechecks their links, types, v2 fields and digests. A change from another SQLite connection forces a full scan. Closing clears the checkpoint. A new instance starts cold. Use incremental() for the fast path and verify(expected_head) for full validation against an independently saved tip. The command-line verify always performs the full check.

**[Pattern]** For n rows and k new rows, the warm path uses indexed lookups and an ordered suffix scan, roughly O(log n + k) database work and O(k) row hashes for bounded payloads. A one-shot command cannot reuse process memory. Initialization, cold starts, full verification, imports, exports and current retrieval scans can cost O(n). The optimization assumes a cooperative writer and ordinary SQLite commits. A digest chain cannot identify an attacker who replaces the entire history before startup. Keep an independently trusted receipt outside the database for that comparison.

**[Verified]** test_work_bound counted one v2 hash for a warm append, one for reading its suffix and zero for the next unchanged incremental call. Full verification hashed all 102 rows. Separate tests alter a pre-checkpoint payload, forge the tuple, copy a tag between instances, insert fake disk metadata and delete a committed tip. The prefix test uses another SQLite connection, so incremental validation also detects that edit.

### File: `kernel/journal_v2.py`

```python
"""Local, append-only convention; SHA-256 is not an authentication mechanism."""
import argparse, threading, hmac
import hashlib
import json
import os
import re
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

ZERO = '0' * 64
FIELDS = ('seq','ts','kind','payload_json','prev_hash','hash','version','context')
SELECT = 'SELECT '+','.join(FIELDS)+' FROM journal ORDER BY seq'
MAX_PAYLOAD = 65536
MAX_BATCH = 500
RESERVED = {'genesis','migration.v2'}

class JournalError(ValueError): pass

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False)

def unique(pairs):
    out = {}
    for k,v in pairs:
        if k in out: raise JournalError('duplicate JSON key')
        out[k] = v
    return out

def parse(s):
    return json.loads(s, object_pairs_hook=unique, parse_constant=lambda _: (_ for _ in ()).throw(JournalError('nonfinite JSON')))

def sha(s): return hashlib.sha256(s.encode('utf-8')).hexdigest()
def now(): return datetime.now(timezone.utc).isoformat(timespec='microseconds')
def legacy_hash(r):
    return sha(json.dumps({'seq':r['seq'],'kind':r['kind'],'payload':json.loads(r['payload_json']),'prev':r['prev_hash']},sort_keys=True))
def v2_hash(r):
    return sha(canonical({'version':2,'seq':r['seq'],'ts':r['ts'],'kind':r['kind'],'payload':parse(r['payload_json']),'prev':r['prev_hash'],'context':r['context']}))
def seal(rows):
    return sha(canonical([{k:r[k] for k in FIELDS} for r in rows]))
def valid_hash(s): return isinstance(s,str) and re.fullmatch('[0-9a-f]{64}',s) is not None

def check_v2(r):
    if not isinstance(r['ts'],str) or not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}\+00:00',r['ts']): raise JournalError('invalid timestamp')
    datetime.fromisoformat(r['ts'])
    if not isinstance(r['context'],str) or not re.fullmatch(r'[0-9a-f]{32}',r['context']): raise JournalError('invalid context')
    if not isinstance(r['kind'],str) or not re.fullmatch(r'[a-zA-Z0-9_.-]{1,64}',r['kind']): raise JournalError('invalid kind')
    if not isinstance(r['payload_json'],str) or len(r['payload_json'].encode())>MAX_PAYLOAD: raise JournalError('payload too large')
    if canonical(parse(r['payload_json'])) != r['payload_json']: raise JournalError('noncanonical payload')

class Journal:
    def __init__(self,path):
        self.path=Path(path).expanduser().resolve()
        self._lock=threading.Lock()
        self._conn=None
        self._key=os.urandom(32)
        self._cache=None

    def close(self):
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn=None
            self._cache=None

    def _tag(self,point):
        return hmac.digest(self._key,canonical(point).encode(),'sha256')

    def _scan(self,c,dv,full):
        point=None
        if self._cache is not None:
            point,tag=self._cache
            if not hmac.compare_digest(self._tag(point),tag):
                raise JournalError('checkpoint authentication failed')
            n,h,count,old,end,last=point
            tip=c.execute("SELECT hash FROM journal WHERE seq=?",(end,)).fetchone()
            if tip is None or tip[0]!=last: raise JournalError("committed tip lost")
            row=c.execute('SELECT hash FROM journal WHERE seq=?',(n,)).fetchone()
            if row is None or row[0]!=h:
                raise JournalError('checkpoint missing or replaced')
        if full or point is None or old!=dv:
            if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok':
                raise JournalError('SQLite integrity failure')
            state=self.verify_rows(self.rows(c))
            return state
        sql='SELECT '+','.join(FIELDS)+' FROM journal WHERE seq>? ORDER BY seq'
        for r in c.execute(sql,(n,)):
            if (r['seq']!=n+1 or r['prev_hash']!=h or r['version']!=2
                    or r['kind'] in RESERVED):
                raise JournalError('invalid suffix')
            check_v2(r)
            if v2_hash(r)!=r['hash']:
                raise JournalError('suffix mismatch')
            n,h=r['seq'],r['hash']
        return dict(seq=n,head=h,legacy_count=count,version=2)

    def _run(self,operation=None,full=False,expected=None):
        with self._lock:
            st=self.path.stat()
            identity=(st.st_dev,st.st_ino)
            if self._conn is None:
                self._conn=sqlite3.connect(self.path.as_uri()+'?mode=rw',uri=True,
                    timeout=10,isolation_level=None,check_same_thread=False)
                self._identity=identity
                self._conn.row_factory=sqlite3.Row
                self._conn.execute('PRAGMA synchronous=FULL')
            if identity!=self._identity:
                raise JournalError('database replaced')
            c=self._conn
            try:
                c.execute('BEGIN IMMEDIATE' if operation else 'BEGIN')
                c.execute('SELECT seq FROM journal LIMIT 1').fetchone()
                dv=c.execute('PRAGMA data_version').fetchone()[0]
                state=self._scan(c,dv,full)
                if expected is not None and state['head']!=expected:
                    raise JournalError('trusted head mismatch')
                point=(state['seq'],state['head'],state['legacy_count'],dv)
                # Cache only the verified prefix. Read back this transaction's
                # new suffix on the next call, including both rows of a pair.
                result=operation(c,state) if operation else state
                c.commit()
                point+=(state["seq"],state["head"])
                self._cache=(point,self._tag(point))
                return result
            except BaseException:
                c.rollback()
                raise

    def incremental(self,expected_head=None):
        return self._run(expected=expected_head)

    def _next(self,c,state,kind,payload):
        if kind in RESERVED: raise JournalError('reserved kind')
        context=c.execute("SELECT value FROM journal_meta WHERE key='context'").fetchone()[0]
        r=dict(seq=state['seq']+1,ts=now(),kind=kind,payload_json=canonical(payload),
               prev_hash=state['head'],hash='',version=2,context=context)
        check_v2(r)
        r['hash']=v2_hash(r)
        self._put(c,r)
        state.update(seq=r['seq'],head=r['hash'])
        return r

    @contextmanager
    def tx(self,write=False,create=False):
        if not create and not self.path.is_file(): raise JournalError('database missing')
        con=sqlite3.connect(self.path,timeout=10,isolation_level=None)
        con.row_factory=sqlite3.Row
        try:
            con.execute('PRAGMA busy_timeout=10000')
            con.execute('PRAGMA synchronous=FULL')
            if not write: con.execute('PRAGMA query_only=ON')
            con.execute('BEGIN IMMEDIATE' if write else 'BEGIN')
            yield con
            con.commit()
        except BaseException:
            con.rollback(); raise
        finally: con.close()
    def rows(self,c): return [dict(r) for r in c.execute(SELECT)]
    def verify_rows(self,rows,expected_head=None,require_v2=True):
        prev=ZERO; legacy=[]; modern=False
        if not rows: raise JournalError('empty chain')
        for i,r in enumerate(rows):
            if set(r)!=set(FIELDS) or type(r['seq']) is not int or r['seq']!=i or r['prev_hash']!=prev or not valid_hash(r['hash']): raise JournalError(f'broken link at {i}')
            if type(r['version']) is not int: raise JournalError('invalid version')
            if r['version']==1:
                if modern or r['context'] is not None or legacy_hash(r)!=r['hash']: raise JournalError(f'legacy mismatch at {i}')
                legacy.append(r)
            elif r['version']==2:
                check_v2(r)
                if v2_hash(r)!=r['hash']: raise JournalError(f'v2 mismatch at {i}')
                if not modern:
                    if legacy:
                        if r['kind']!='migration.v2' or parse(r['payload_json'])!={'legacy_count':len(legacy),'legacy_seal':seal(legacy),'legacy_head':prev}: raise JournalError('legacy seal mismatch')
                    elif r['kind']!='genesis': raise JournalError('missing genesis')
                elif r['kind'] in RESERVED: raise JournalError('repeated boundary')
                modern=True
            else: raise JournalError('unknown version')
            prev=r['hash']
        if require_v2 and not modern: raise JournalError('migration required')
        if expected_head is not None and prev!=expected_head: raise JournalError('trusted head mismatch')
        return {'seq':len(rows)-1,'head':prev,'legacy_count':len(legacy),'version':2 if modern else 1}
    def verify(self,expected_head=None):
        return self._run(full=True,expected=expected_head)
    def _put(self,c,r):
        c.execute('INSERT INTO journal ('+','.join(FIELDS)+') VALUES (?,?,?,?,?,?,?,?)',tuple(r[k] for k in FIELDS))
    def _append(self,c,rows,kind,payload):
        context=c.execute("SELECT value FROM journal_meta WHERE key='context'").fetchone()[0]
        r=dict(seq=len(rows),ts=now(),kind=kind,payload_json=canonical(payload),prev_hash=rows[-1]['hash'] if rows else ZERO,hash='',version=2,context=context)
        check_v2(r); r['hash']=v2_hash(r); self._put(c,r); return r
    def initialize(self):
        # Existing v1 DB is changed only after successful verification in one transaction.
        self.path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
        with self.tx(write=True,create=True) as c:
            if c.execute('PRAGMA integrity_check').fetchone()[0]!='ok': raise JournalError('SQLite integrity failure')
            exists=c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='journal'").fetchone()
            if not exists:
                if c.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'").fetchone(): raise JournalError('not an empty journal database')
                c.execute('CREATE TABLE journal(seq INTEGER PRIMARY KEY,ts TEXT NOT NULL,kind TEXT NOT NULL,payload_json TEXT NOT NULL,prev_hash TEXT NOT NULL,hash TEXT NOT NULL,version INTEGER NOT NULL,context TEXT)')
            else:
                cols={r[1] for r in c.execute('PRAGMA table_info(journal)')}
                if not set(FIELDS[:6])<=cols: raise JournalError('unrecognized journal schema')
                if ('version' in cols)!=('context' in cols): raise JournalError('partial schema')
                if 'version' not in cols:
                    c.execute('ALTER TABLE journal ADD COLUMN version INTEGER NOT NULL DEFAULT 1')
                    c.execute('ALTER TABLE journal ADD COLUMN context TEXT')
            c.execute('CREATE TABLE IF NOT EXISTS journal_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
            c.execute('CREATE TABLE IF NOT EXISTS tickets(id TEXT PRIMARY KEY,ts TEXT,title TEXT,status TEXT,payload_json TEXT)')
            c.execute('CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY,value TEXT)')
            c.execute("INSERT OR IGNORE INTO journal_meta VALUES('context',?)",(uuid.uuid4().hex,))
            rows=self.rows(c)
            if not rows:
                if exists: raise JournalError('existing journal is empty')
                self._append(c,rows,'genesis',{'format':2})
            else:
                state=self.verify_rows(rows,require_v2=False)
                if state['version']==1:
                    self._append(c,rows,'migration.v2',{'legacy_count':len(rows),'legacy_seal':seal(rows),'legacy_head':state['head']})
            return self.verify_rows(self.rows(c))
    def append(self,kind,payload):
        return self._run(lambda c,state:self._next(c,state,kind,payload))
    def export_after(self,head,limit=MAX_BATCH):
        if not valid_hash(head) or type(limit) is not int or not 1<=limit<=MAX_BATCH: raise JournalError('invalid export')
        with self.tx() as c:
            rows=self.rows(c); self.verify_rows(rows)
            matches=[i for i,r in enumerate(rows) if r['hash']==head]
            if len(matches)!=1: raise JournalError('unknown head')
            entries=rows[matches[0]+1:matches[0]+1+limit]
            return {'base':head,'head':entries[-1]['hash'] if entries else head,'entries':entries,'more':matches[0]+1+len(entries)<len(rows)}
    def import_after(self,batch,expected_head):
        # expected_head must be obtained from an independently trusted source.
        if not isinstance(batch,dict) or set(batch)!={'base','head','entries','more'} or not isinstance(batch['entries'],list) or len(batch['entries'])>MAX_BATCH or type(batch['more']) is not bool or not valid_hash(expected_head) or expected_head!=batch['head']: raise JournalError('invalid or untrusted batch')
        with self.tx(write=True) as c:
            rows=self.rows(c); state=self.verify_rows(rows)
            if batch['base']!=state['head']: raise JournalError('fork or stale base')
            combined=rows+batch['entries']; result=self.verify_rows(combined,expected_head)
            for r in batch['entries']:
                if r['version']!=2: raise JournalError('legacy append forbidden')
                self._put(c,r)
            return result

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); sub=p.add_subparsers(dest='cmd',required=True)
    sub.add_parser('init'); v=sub.add_parser('verify'); v.add_argument('--expected-head'); a=sub.add_parser('append'); a.add_argument('kind'); a.add_argument('payload'); e=sub.add_parser('export'); e.add_argument('head'); i=sub.add_parser('import'); i.add_argument('file'); i.add_argument('expected_head')
    args=p.parse_args(); j=Journal(args.db)
    if args.cmd=='init': result=j.initialize()
    elif args.cmd=='verify': result=j.verify(args.expected_head)
    elif args.cmd=='append': result=j.append(args.kind,parse(args.payload))
    elif args.cmd=='export': result=j.export_after(args.head)
    else:
        with open(args.file,encoding='utf-8') as f: result=j.import_after(parse(f.read(100_000_000)),args.expected_head)
    print(canonical(result))
if __name__=='__main__': main()
```

### File: `tests/test_journal_v2.py`

```python
import json
from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from kernel.journal_v2 import Journal, JournalError, ZERO, legacy_hash

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.path=Path(self.tmp.name)/'db'; self.j=Journal(self.path)
    def legacy(self):
        row=dict(seq=0,ts='2026-12-14T00:00:00',kind='genesis',payload_json=json.dumps({'format':1}),prev_hash=ZERO)
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute('CREATE TABLE journal(seq INTEGER PRIMARY KEY,ts TEXT,kind TEXT,payload_json TEXT,prev_hash TEXT,hash TEXT)')
            c.execute('INSERT INTO journal VALUES(?,?,?,?,?,?)',(*row.values(),legacy_hash(row)))
            c.execute('CREATE TABLE kv(key TEXT PRIMARY KEY,value TEXT)'); c.execute("INSERT INTO kv VALUES('existing','retained')")
        return legacy_hash(row)
    def test_genesis(self):
        result=self.j.initialize(); self.assertEqual(result['seq'],0); self.assertEqual(result,self.j.initialize()); self.assertEqual(result,self.j.verify())
    def test_migration(self):
        old=self.legacy(); r=self.j.initialize(); self.assertEqual(r['seq'],1); self.assertEqual(r['legacy_count'],1)
        with self.j.tx() as c:
            self.assertEqual(c.execute('SELECT hash FROM journal WHERE seq=0').fetchone()[0],old)
            self.assertEqual(c.execute('SELECT value FROM kv').fetchone()[0],'retained')
        self.assertEqual(r,self.j.initialize())
    def test_bad_legacy_rolls_back(self):
        self.legacy()
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE journal SET payload_json='{}'")
        with self.assertRaises(JournalError): self.j.initialize()
        with closing(sqlite3.connect(self.path)) as c, c: self.assertEqual(len(c.execute('PRAGMA table_info(journal)').fetchall()),6)
    def test_payload(self):
        self.j.initialize(); self.j.append('note',{'text':'original'})
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE journal SET payload_json='{}' WHERE seq=1")
        with self.assertRaises(JournalError): self.j.verify()
    def test_timestamp(self):
        self.j.initialize()
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE journal SET ts='2000-01-01T00:00:00.000000+00:00'")
        with self.assertRaises(JournalError): self.j.verify()
    def test_legacy_timestamp_sealed(self):
        self.legacy(); self.j.initialize()
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE journal SET ts='changed' WHERE seq=0")
        with self.assertRaises(JournalError): self.j.verify()
    def clone(self):
        target=Path(self.tmp.name)/'copy'
        with closing(sqlite3.connect(self.path)) as src, closing(sqlite3.connect(target)) as dst: src.backup(dst)
        return Journal(target)
    def test_sync_after_head(self):
        base=self.j.initialize()['head']; peer=self.clone(); self.j.append('note',{'x':1}); self.j.append('note',{'x':2})
        batch=self.j.export_after(base,1); self.assertTrue(batch['more']); peer.import_after(batch,batch['head']); final=self.j.export_after(batch['head']); peer.import_after(final,self.j.verify()['head']); self.assertEqual(peer.verify(),self.j.verify())
    def test_fork(self):
        base=self.j.initialize()['head']; peer=self.clone(); peer.append('note',{'side':'peer'}); self.j.append('note',{'side':'source'}); batch=self.j.export_after(base)
        before=peer.verify()
        with self.assertRaises(JournalError): peer.import_after(batch,batch['head'])
        self.assertEqual(before,peer.verify())
    def test_truncated_tail(self):
        self.j.initialize(); self.j.append('note',{}); head=self.j.verify()['head']
        with closing(sqlite3.connect(self.path)) as c, c: c.execute('DELETE FROM journal WHERE seq=1')
        with self.assertRaises(JournalError): self.j.verify(head)
    def test_bad_sync_atomic(self):
        base=self.j.initialize()['head']; peer=self.clone(); self.j.append('note',{}); self.j.append('note',{'x':2}); batch=self.j.export_after(base); batch['entries'][1]['payload_json']='{}'
        with self.assertRaises(JournalError): peer.import_after(batch,batch['head'])
        self.assertEqual(peer.verify()['head'],base)
if __name__=='__main__': unittest.main()
```


## 2. Atomic decisions and recovery

**[Prototype]** For a journal mutation call commit with a trusted principal, route, action, allowed event kind and validated payload. Inside the writer transaction it evaluates policy, checks the action-to-kind mapping and appends the decision. On approval it appends the effect immediately after it. An effect exception rolls back both. A denial commits only its decision and raises after commit. The HTTP handler checks denied guests before parsing mutation bodies. Owner mutations use commit directly after validation. Malformed owner bodies return a validation error without an approval.

**[Prototype]** authorize and require remain available for access checks. A returned Boolean cannot reserve a future mutation. The low-level Journal, raw SQL and local command line are trusted maintenance interfaces. The color gates constrain cooperative application callers. They cannot isolate arbitrary code running under the same OS identity.

**[Prototype]** Transfers use a separate audit journal so receipts do not fork the replicated chain. The workflow is as follows.

1. **[Prototype]** Generate a unique operation ID. Commit the purple import or orange export decision and external.intent together. Bind the operation to the supplied head and a digest of the local path pair.
2. **[Prototype]** Invoke the effect only after that commit. Exports use exclusive file creation. Imports require an independently supplied final head and a matching base. An error leaves the intent visible.
3. **[Prototype]** On success append external.completed with that ID, operation and resulting head. pending validates the audit chain and pairs records by ID. It rejects duplicate intents and unmatched completions. A repeat with the same unresolved descriptor is blocked in the serial transfer path.
4. **[Proposal]** At restart scan before resuming transfers. For exports verify the file and compare its base, rows and final digest with the expected source batch. For imports verify the destination against the trusted target head. If successful, record the matching completion only after independent review. If ambiguous, preserve evidence and leave pending. A future external adapter should pass the ID as its deduplication key and query the recipient by that ID before retrying. Never infer success or failure from a missing receipt.

**[Proposal]** For an existing synthetic transfer audit in the staging directory, this read-only scan prints only the number of incomplete operations.

```sh
python - <<'PY'
from kernel.journal_v2 import Journal
from kernel.transfer import pending
print(len(pending(Journal('fixture-audit.db'))))
PY
```

**[Verified]** test_process_exit_before_and_after_effect exits a child with status 37 after intent commit, once before writing a marker and once after. Both intents survive. The marker identifies which effect ran. Repeated scans do not replay it. test_parallel_writers verifies 32 contiguous decision/effect pairs across four threads. test_atomic_rollback fails the second insert path with an oversized payload.

### File: `kernel/gates.py`

```python
"""Policy boundary for cooperative, authenticated application callers."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Principal:
    role: str  # assigned by trusted local authentication, never request JSON

POLICY={
    'purple': {'import.memory','import.journal','adviser.ask'},
    'orange': {'export.memory','export.journal'},
    'green': {'chat.read','ticket.create','ticket.read','journal.append','pair.request','pair.approve','proposal.accept'},
    'pink': {'audit.read','memory.search','journal.head'},
    'white': {'health.read','defense.check'},
    'black': set(),
}

def decision(principal,gate,action,*,approved=False):
    # Only fixed strings reach the audit journal; never store untrusted content.
    role=principal.role if isinstance(principal,Principal) and principal.role in {'owner','auditor','guest','black'} else 'unknown'
    g=gate if isinstance(gate,str) and gate in POLICY else 'unknown'
    known={a for actions in POLICY.values() for a in actions}
    a=action if isinstance(action,str) and action in known else 'unknown'
    allowed=False
    if role not in {'black','unknown'} and a in POLICY.get(g,set()):
        if role=='owner':
            allowed=g not in {'purple','orange'} or approved is True
            if a in ('pair.approve','proposal.accept'): allowed=approved is True
        elif role=='auditor': allowed=g=='pink' and a=='audit.read'
        elif role=='guest': allowed=g=='white' and a=='health.read'
    return dict(role=role,gate=g,action=a,allowed=allowed)

def authorize(journal,principal,gate,action,*,approved=False):
    d=decision(principal,gate,action,approved=approved)
    if not (d['allowed'] and action=='health.read'):
        journal.append('gate.decision',d)
    return d['allowed']

def require(journal,principal,gate,action,**kwargs):
    if not authorize(journal,principal,gate,action,**kwargs):
        raise PermissionError('gate denied')

EFFECTS={
    ('green','journal.append'):{'memory.note','owner.note'},
    ('green','ticket.create'):{'ticket.created'},
    ('green','proposal.accept'):{'proposal.accepted'},
    ('orange','export.journal'):{'external.intent'},
    ('purple','import.journal'):{'external.intent'},
}

def commit(journal,principal,gate,action,kind,payload,*,approved=False):
    def write(c,state):
        d=decision(principal,gate,action,approved=approved)
        if kind not in EFFECTS.get((d['gate'],d['action']),()):
            d['allowed']=False
        journal._next(c,state,'gate.decision',d)
        if d['allowed']:
            return journal._next(c,state,kind,payload)
    result=journal._run(write)
    if result is None:
        raise PermissionError('gate denied')
    return result
```

### File: `kernel/transfer.py`

```python
"""Owner-reviewed external operations with a separate recovery journal."""
import argparse
import os
import uuid
from kernel.journal_v2 import Journal, canonical, parse, sha, valid_hash
from kernel.gates import Principal, commit

def pending(log):
    outstanding={}
    seen=set()
    with log.tx() as c:
        rows=log.rows(c)
        log.verify_rows(rows)
    for r in rows:
        if r['version']!=2 or r['kind'] not in ('external.intent','external.completed'):
            continue
        p=parse(r['payload_json'])
        ident=p['id']
        if r['kind']=='external.intent':
            if ident in seen: raise ValueError('duplicate intent')
            seen.add(ident)
            outstanding[ident]=p
        elif ident not in outstanding or outstanding[ident]['operation']!=p['operation']:
            raise ValueError('unmatched completion')
        else:
            del outstanding[ident]
    return outstanding

def external(log,operation,descriptor,effect,approved):
    gate={'export':'orange','import':'purple'}[operation]
    ident=uuid.uuid4().hex
    intent=dict(id=ident,operation=operation,descriptor=descriptor)
    commit(log,Principal('owner'),gate,operation+'.journal','external.intent',
           intent,approved=approved)
    result=effect(ident)
    log.append('external.completed',dict(id=ident,operation=operation,head=result['head']))
    return result

def transfer(source,audit,operation,path,head,approved):
    j=Journal(source)
    log=Journal(audit)
    if j.path==log.path or (j.path.exists() and log.path.exists() and os.path.samefile(j.path,log.path)):
        raise ValueError('audit must be separate')
    if not valid_hash(head): raise ValueError('invalid head')
    log.initialize()
    desc=dict(head=head,target=sha(canonical([str(j.path),os.path.abspath(path)])))
    if any(p['descriptor']==desc and p['operation']==operation for p in pending(log).values()):
        raise ValueError('reconcile outstanding intent')
    def perform(ident):
        if operation=='export':
            batch=j.export_after(head)
            with open(path,'x',encoding='utf-8') as f:
                f.write(canonical(batch))
                f.flush()
                os.fsync(f.fileno())
            return dict(head=batch['head'],entries=len(batch['entries']),more=batch['more'])
        with open(path,encoding='utf-8') as f:
            data=f.read(100_000_001)
        if len(data)>100_000_000: raise ValueError('batch too large')
        return j.import_after(parse(data),head)
    return external(log,operation,desc,perform,approved)

def main():
    os.umask(0o077); p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--audit',default='journal/transfer-audit.db'); p.add_argument('--approve',action='store_true'); p.add_argument('operation',choices=['export','import']); p.add_argument('path'); p.add_argument('head'); a=p.parse_args(); print(canonical(transfer(a.db,a.audit,a.operation,a.path,a.head,a.approve)))
if __name__=='__main__': main()
```

### File: `tests/test_gates.py`

```python
import tempfile
import unittest
from pathlib import Path
from kernel.journal_v2 import Journal, parse
from kernel.gates import Principal, authorize, require

class GateTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.j=Journal(Path(t.name)/'db'); self.j.initialize()
    def test_black_denied(self):
        for gate,action in [('purple','import.memory'),('orange','export.memory'),('black','import.memory')]:
            self.assertFalse(authorize(self.j,Principal('black'),gate,action,approved=True))
        with self.j.tx() as c: self.assertEqual(len([r for r in self.j.rows(c) if r['kind']=='gate.decision' and not parse(r['payload_json'])['allowed']]),3)
    def test_pink_cannot_mutate(self):
        for role in ('owner','auditor'):
            self.assertFalse(authorize(self.j,Principal(role),'pink','journal.append'))
        self.assertFalse(authorize(self.j,Principal('auditor'),'green','journal.append'))
        self.assertTrue(authorize(self.j,Principal('auditor'),'pink','audit.read'))
    def test_approval_and_default(self):
        self.assertFalse(authorize(self.j,Principal('owner'),'purple','import.memory'))
        self.assertTrue(authorize(self.j,Principal('owner'),'purple','import.memory',approved=True))
        self.assertFalse(authorize(self.j,Principal('owner'),'green','unlisted'))
        with self.assertRaises(PermissionError): require(self.j,Principal('guest'),'pink','memory.search')
if __name__=='__main__': unittest.main()
```


## 3. Health without routine journal growth

**[Prototype]** A successful white health.read returns liveness and increments only an in-memory counter. It neither verifies the database nor asserts inference readiness. Missing credentials permit guest health. A supplied invalid credential or disallowed host/origin produces a denial. The ordinary per-role sliding window allows 10 guest or 60 owner requests per minute. Limits are shared across routes for that role.

**[Prototype]** The single-threaded server tracks allowed, denied and limited counts. Each saturates at 65,535 and resets at restart. The first denial and first rate-limit event each emit a snapshot, with a separate 60-second cooldown per category. These are cumulative samples. Events during cooldown are counted without a separate row. No request values are included. Outside health, ordinary gate decisions retain their audit behavior.

**[Verified]** test_sustained_allowed_health made 1,000 loopback requests seven simulated seconds apart and compared the database bytes before and after. test_health_load also exercised 70 allowed reads, 1,000 over-limit replies in one sampling interval, a later summary and counter saturation. Only the summary clock advances in the latter interval test. test_rotation checks repeated health denials.

### File: `api/health.py`

```python
import time

class Health:
    def __init__(self,journal):
        self.journal=journal
        self.counts=dict(allowed=0,denied=0,limited=0)
        self.next_event=dict(denied=0,limited=0)

    def record(self,event):
        self.counts[event]=min(65535,self.counts[event]+1)
        now=time.monotonic()
        if event!='allowed' and now>=self.next_event[event]:
            self.journal.append('health.'+event,dict(self.counts))
            self.next_event[event]=now+60
```


## 4. Credential lifecycle

**[Prototype]** Provision a missing file in a private directory. Reject an existing file unless it is regular, owned by the effective user, single-linked and exactly 0600 including special bits. The reader opens with no final symlink following, checks the opened descriptor and enforces exact content length and format. The client uses the same reader. Startup validates before binding. The server rereads the file on every request and returns 503 if it becomes unreadable or unsafe.

**[Prototype]** Rotation validates the old file, writes fresh randomness to a sibling temporary file, enforces mode, flushes and syncs, atomically replaces the path and syncs the parent directory. No value is printed. A request already authenticated can finish. The next authentication uses the replaced file. Serialize provisioning and rotation in a trusted directory. If an error occurs after replacement, check which credential is active before trying again.

**[Proposal]** Optional rehearsal inside the newly extracted tree only. This creates a disposable credential, rotates it and checks the mode without printing its contents. Keep it out of backups, command arguments and shared storage.

```sh
mkdir -m 700 fixture-private
python -c "from api.keys import provision; provision('fixture-private/auth')"
python -m api.keys --rotate fixture-private/auth
python -c "from api.keys import read_key; read_key('fixture-private/auth'); print('validated')"
```

**[Source]** Android Developers, *Android Keystore system*, sections on extraction prevention and hardware security. Hardware-backed protection depends on device support for the required cryptographic operation.

**[Unverified]** The Termux file still holds plaintext. Its mode restricts access across OS identities and gives no protection from malicious code with the same identity. This Python implementation has no Android Keystore bridge. No device capability, hardware security level or user-presence enforcement was tested.

**[Proposal]** For stronger isolation, an Android companion could generate a non-exportable signing key, authenticate the calling app and sign fresh challenges after the required user authorization. The service would verify signatures and reject replay. That requires a reviewed Android component and a protocol change. Simply decrypting a reusable credential into Termux would expose it there again.

### File: `api/keys.py`

```python
"""Private POSIX directory. Serialize provisioning and rotation administratively."""
import os
import re
import secrets
import stat
import tempfile
from pathlib import Path

def read_key(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode)!=0o600
                or st.st_uid!=os.geteuid() or st.st_nlink!=1):
            raise ValueError('unsafe credential file')
        value=os.read(fd,65)
        if not re.fullmatch(b'[0-9a-f]{64}',value):
            raise ValueError('invalid credential file')
        return value.decode('ascii')
    finally:
        os.close(fd)

def provision(path,rotate=False):
    path=Path(path)
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    try:
        current=read_key(path)
    except FileNotFoundError:
        if rotate: raise
    else:
        if not rotate: return current
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            os.fchmod(fd,0o600)
            f.write(secrets.token_hex(32).encode('ascii'))
            f.flush()
            os.fsync(fd)
        read_key(tmp)
        if rotate:
            os.replace(tmp,path)
        else:
            os.link(tmp,path)
            os.unlink(tmp)
        parent=os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY)
        try: os.fsync(parent)
        finally: os.close(parent)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return read_key(path)

def rotate_key(path):
    provision(path,True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--rotate',required=True)
    rotate_key(p.parse_args().rotate)
```

### File: `api/client.py`

```python
"""Local client; credentials never appear in argv or output."""
import argparse
import http.client
import json
from api.keys import read_key
from urllib.parse import urlencode

def request(method,path,body=None,keyfile=None,port=8787):
    headers={}
    if keyfile is not None: headers['Authorization']='Bearer '+read_key(keyfile)
    if body is not None: headers['Content-Type']='application/json'
    c=http.client.HTTPConnection('127.0.0.1',port,timeout=10)
    try:
        c.request(method,path,body=None if body is None else json.dumps(body),headers=headers)
        r=c.getresponse(); return r.status,json.loads(r.read())
    finally: c.close()

def main():
    p=argparse.ArgumentParser(); p.add_argument('--keyfile',default='stage-auth'); p.add_argument('--guest',action='store_true'); p.add_argument('--port',type=int,default=8787); p.add_argument('method',choices=['GET','POST']); p.add_argument('path'); p.add_argument('body',nargs='?'); a=p.parse_args()
    status,data=request(a.method,a.path,json.loads(a.body) if a.body else None,None if a.guest else a.keyfile,a.port)
    print(status,json.dumps(data,ensure_ascii=True)); raise SystemExit(0 if status<400 else 1)
if __name__=='__main__': main()
```


## 5. Portable canonical bytes

**[Prototype]** The vector contract applies to already decoded JSON values. Each vector carries input, ascii and sha256. Decode the ascii field once as a JSON string, then encode its characters directly as UTF-8 with no trailing newline or byte-order mark. The resulting bytes are ASCII. Compare bytes first and the lowercase digest second. The last vector is a complete v2 hash preimage. Its context and previous digest are synthetic.

| [Prototype] Input | [Prototype] Encoding rule |
|---|---|
| Object | Unique string keys in Unicode scalar order, including numeric-looking keys. No whitespace outside strings. |
| Array | Preserve order. |
| Text | Preserve normalization. Quote as JSON, use short control escapes where available and lowercase four-digit escapes for other controls and all units above U+007E. Supplementary scalars become two escaped UTF-16 units. Reject lone surrogates. |
| Integer | Decimal in the inclusive range −9007199254740991 through 9007199254740991. Use zero for mathematical zero. Exclude negative-zero input spellings. |
| Other values | Lowercase true, false and null. Exclude fractions, exponents, nonfinite numbers and non-JSON types from the interchange profile. |

**[Pattern]** This is a restricted Phase 3 profile. Historical Python v2 rows can contain values outside it. Their original hashing stays intact. JavaScript Number loses some lexical distinctions, including 1 versus 1.0. JSON.parse also collapses duplicate keys. Require a validated producer or a lexical validator before accepting arbitrary source text. The verifier consumes trusted fixture objects. It does not authenticate arbitrary JSON, migrate v1 or verify every possible Python float.

**[Verified]** Python checked both the byte strings and hashes, including equivalence to v2_hash for the last vector. Node used its own scalar comparator and escaping logic. It passed the six vectors, six rejected values and two corrupted expectations.

### File: `kernel/portable.py`

```python
"""Strict interoperable subset. Keep historical journal encoding unchanged."""
from kernel.journal_v2 import canonical

def portable(value):
    def check(x):
        if x is None or type(x) is bool: return
        if type(x) is int and abs(x)<=2**53-1: return
        if type(x) is str:
            x.encode('utf-8')
            return
        if type(x) is list:
            for item in x: check(item)
            return
        if type(x) is dict:
            for k,v in x.items():
                if type(k) is not str: raise ValueError('key')
                check(k)
                check(v)
            return
        raise ValueError('outside portable profile')
    check(value)
    return canonical(value).encode('ascii')
```

### File: `tests/vectors.json`

```json
[
  {
    "input": {},
    "ascii": "{}",
    "sha256": "44136fa355b3678a1146ad16f7e8649e94fb4fc21fe77e8310c060f61caaff8a"
  },
  {
    "input": {
      "z": true,
      "a": [
        false,
        null,
        0,
        -9007199254740991,
        9007199254740991
      ]
    },
    "ascii": "{\"a\":[false,null,0,-9007199254740991,9007199254740991],\"z\":true}",
    "sha256": "08b48ee8ba2f741a2c8d5fa10d76d4d6ad1216f92169114d97f6bd60e215073f"
  },
  {
    "input": {
      "text": "\u00e9 e\u0301 \ud83e\udee7 \u6f22\u5b57"
    },
    "ascii": "{\"text\":\"\\u00e9 e\\u0301 \\ud83e\\udee7 \\u6f22\\u5b57\"}",
    "sha256": "72d1907093b101faa83eabf4f615be2fcb553517ddba03d435a918f8db645cb3"
  },
  {
    "input": {
      "10": "ten",
      "2": "two",
      "\ud800\udc00": 1,
      "\ue000": 2
    },
    "ascii": "{\"10\":\"ten\",\"2\":\"two\",\"\\ue000\":2,\"\\ud800\\udc00\":1}",
    "sha256": "655c827bf4fff6e9c12d8f7e288d843b1ec2f50aa5dbf1a989f67e166185c548"
  },
  {
    "input": {
      "escape": "\b\f\n\r\t\"\\/\u0000\u001f\u007f"
    },
    "ascii": "{\"escape\":\"\\b\\f\\n\\r\\t\\\"\\\\/\\u0000\\u001f\\u007f\"}",
    "sha256": "132e7fb39365380d7979a21acb4c6dcf0594d4a48304a49ace8535847d1f5e26"
  },
  {
    "input": {
      "version": 2,
      "kind": "memory.note",
      "seq": 1,
      "ts": "2026-12-14T00:00:00.000000+00:00",
      "context": "00000000000000000000000000000000",
      "prev": "0000000000000000000000000000000000000000000000000000000000000000",
      "payload": {
        "text": "purple \ud83d\udfe3"
      }
    },
    "ascii": "{\"context\":\"00000000000000000000000000000000\",\"kind\":\"memory.note\",\"payload\":{\"text\":\"purple \\ud83d\\udfe3\"},\"prev\":\"0000000000000000000000000000000000000000000000000000000000000000\",\"seq\":1,\"ts\":\"2026-12-14T00:00:00.000000+00:00\",\"version\":2}",
    "sha256": "b42fe62448231b49a0770927e9ac027bb6e0d882a2307b790248288e309cf9e8"
  }
]
```

### File: `tests/verify.cjs`

```javascript
'use strict'
const assert = require('node:assert/strict')
const crypto = require('node:crypto')
const vectors = require('./vectors.json')

function compare(a,b) {
  const x=Array.from(a), y=Array.from(b)
  for(let i=0;i<Math.min(x.length,y.length);i++) {
    const d=x[i].codePointAt(0)-y[i].codePointAt(0)
    if(d) return d
  }
  return x.length-y.length
}
function quote(s) {
  for(const c of s) {
    const n=c.codePointAt(0)
    if(n>=0xd800 && n<=0xdfff) throw Error('surrogate')
  }
  return JSON.stringify(s).replace(/[\x7f-\uffff]/g,
    c=>'\\u'+c.charCodeAt(0).toString(16).padStart(4,'0'))
}
function encode(x) {
  if(x===null || typeof x==='boolean') return JSON.stringify(x)
  if(typeof x==='string') return quote(x)
  if(Number.isSafeInteger(x) && !Object.is(x,-0)) return String(x)
  if(Array.isArray(x)) return '['+x.map(encode).join(',')+']'
  if(typeof x==='object' && Object.getPrototypeOf(x)===Object.prototype)
    return '{'+Object.keys(x).sort(compare).map(k=>quote(k)+':'+encode(x[k])).join(',')+'}'
  throw Error('outside portable profile')
}
function verify(v) {
  const bytes=Buffer.from(encode(v.input),'utf8')
  assert.deepEqual(bytes,Buffer.from(v.ascii,'utf8'))
  assert.equal(crypto.createHash('sha256').update(bytes).digest('hex'),v.sha256)
}
assert.equal(vectors.length,6)
vectors.forEach(verify)
for(const bad of [-0,1.5,2**53,NaN,Infinity,'\ud800']) assert.throws(()=>encode({bad}))
assert.throws(()=>verify({...vectors[0],sha256:''}))
assert.throws(()=>verify({...vectors[0],ascii:'{ }'}))
console.log('6 vectors and 8 rejection checks passed')
```


## 6. Speaking layer and local API

### Ranked journal retrieval

**[Prototype]** The speaking layer returns local evidence. It reads verified v2 memory.note rows in a single snapshot. It ignores other kinds, including approvals, tickets, adviser output and owner.note. It derives provenance from the actual row. A note cannot promote itself by putting a different source in its payload. An imported note can match, so the trust label remains unverified journal data.

**[Prototype]** Apply NFKC and case folding to the search copies, split into Unicode alphanumeric runs and discard duplicate query terms. A note needs at least one whole-term match. Score it with 1,000 points per distinct matching term and 10 points per occurrence up to three occurrences per term. Sort by descending score, then descending journal sequence for recency. Preserve only the newest instance of each exact text digest and return up to 20 results. The response includes original text, text digest, row hash, journal sequence, score, source and trust. An empty term set yields no matches.

**[Verified]** With query “ＢＬＵＥ, Red”, test_ranking puts “red blue” first at 2,020, “red red red” next at 1,030, then the newer and older single blue matches at 1,010. The repeated note appears once. “blueberry” does not match “blue”.

### Optional purple adviser

**[Direction]** A future local GPT-OSS-class model may serve as adviser. **[Prototype]** The default has no model adapter. A trusted host may inject a callable through server with explicit approval. No request field can select or approve an adapter. Green authorizes the chat route. Purple separately checks adviser.ask before the adapter sees data. The adapter contract is read-only and local.

| [Prototype] Interface | [Prototype] Shape and behavior |
|---|---|
| Request | version 1, task propose, message of 1–200 characters, timeout_ms, notes array |
| Note | seq, source, row_hash and excerpt of at most 500 characters. Send at most five ranked matches in a deep copy. |
| Deadline | Default 500 ms, configurable from 1 to 2,000 ms. Applies to the adviser wait after retrieval. A single process-wide slot limits outstanding work. |
| Success | Exactly status ok and text of 1–2,000 characters. Return a separate proposal with text digest, unverified source and accepted false. The answer remains a retrieval label. |
| Fallback | absent, denied, busy, timeout, rate_limited, invalid or failed. Keep the matches. Do not retry, execute instructions or fabricate a model answer. A rate-limited adapter returns status rate_limited. |
| Acceptance | Trusted local accept takes the reviewed text, its digest, the authenticated owner principal and explicit approval. Green commits a decision and proposal.accepted with the digest. No acceptance route exists in HTTP. |

**[Pattern]** A digest binds approval to text, without proving truth or granting permission for another action. Do not turn a proposal into a memory, command or transfer automatically. Each subsequent effect needs its own gate. Treat note excerpts as untrusted data even if they contain instructions.

**[Verified]** The fake adviser asserts a successful approved transfer. The response keeps it in an unaccepted proposal, separate from the answer. Its text never becomes a journal note. Guest approval, missing approval and changed text fail. An explicitly reviewed owner digest succeeds. Another fake waits past 20 ms. The caller returns retrieval and a second attempt gets busy until the worker is released.

### File: `api/speech.py`

```python
"""Rank local notes. An optional cooperative adviser has no command channel."""
import copy
import queue
import re
import threading
import unicodedata
from collections import Counter
from kernel.gates import authorize, commit
from kernel.journal_v2 import parse, sha

_slot=threading.BoundedSemaphore(1)

def terms(text):
    return Counter(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',text).casefold()))

def search(j,q):
    wanted=set(terms(q))
    if not wanted: return []
    with j.tx() as c:
        rows=j.rows(c)
        j.verify_rows(rows)
    found={}
    for r in rows:
        if r['version']!=2 or r['kind']!='memory.note': continue
        p=parse(r['payload_json'])
        text=p.get('text') if isinstance(p,dict) else None
        if not isinstance(text,str) or not text: continue
        counts=terms(text)
        hit=wanted.intersection(counts)
        if not hit: continue
        score=1000*len(hit)+10*sum(min(3,counts[t]) for t in hit)
        digest=sha(text)
        found[digest]=dict(hash=digest,text=text,source='journal:memory.note',
                           seq=r['seq'],row_hash=r['hash'],score=score,
                           trust='unverified journal data')
    return sorted(found.values(),key=lambda x:(x['score'],x['seq']),reverse=True)[:20]

def consult(adviser,request):
    if not _slot.acquire(blocking=False): return 'busy',None
    result=queue.Queue(1)
    def worker():
        status,text='invalid',None
        try:
            reply=adviser(copy.deepcopy(request))
            if type(reply) is dict and reply.get('status')=='rate_limited':
                status='rate_limited'
            elif (type(reply) is dict and set(reply)=={'status','text'}
                  and reply['status']=='ok' and type(reply['text']) is str
                  and 0<len(reply['text'])<=2000):
                reply['text'].encode('utf-8')
                status,text='proposal',reply['text']
        except TimeoutError: status='timeout'
        except Exception: status='failed'
        finally:
            _slot.release()
            result.put((status,text))
    try:
        threading.Thread(target=worker,daemon=True).start()
    except RuntimeError:
        _slot.release()
        return 'failed',None
    try: return result.get(timeout=request['timeout_ms']/1000)
    except queue.Empty: return 'timeout',None

def speak(j,principal,message,adviser=None,*,approved=False,timeout_ms=500):
    # Handler already checked green chat.read. Also protect direct calls.
    if principal.role!='owner': raise PermissionError('owner only')
    if type(timeout_ms) is not int or not 1<=timeout_ms<=2000:
        raise ValueError('invalid deadline')
    if type(message) is not str or not 1<=len(message)<=200:
        raise ValueError('invalid message')
    matches=search(j,message)
    out=dict(mode='retrieval_only',matches=matches,adviser='absent',
             answer='Local journal retrieval only.' if matches else 'No local matches.')
    if adviser is None: return out
    if not authorize(j,principal,'purple','adviser.ask',approved=approved):
        out['adviser']='denied'
        return out
    notes=[dict(seq=m['seq'],source=m['source'],row_hash=m['row_hash'],
                excerpt=m['text'][:500]) for m in matches[:5]]
    request=dict(version=1,task='propose',message=message,notes=notes,timeout_ms=timeout_ms)
    status,text=consult(adviser,request)
    out['adviser']=status
    if status=='proposal':
        out['proposal']=dict(text=text,digest=sha(text),source='unverified adviser',
                             accepted=False)
    return out

def accept(j,principal,text,reviewed_digest,*,approved=False):
    if type(text) is not str or not 1<=len(text)<=2000 or sha(text)!=reviewed_digest:
        raise ValueError('review mismatch')
    return commit(j,principal,'green','proposal.accept','proposal.accepted',
                  dict(digest=reviewed_digest),approved=approved)
```


### Local API contract

**[Prototype]** The server binds IPv4 loopback only. The tests select a free port. Use module execution from the extracted root so imports resolve. The service requires explicit database and credential paths. The client reads credentials from a local file. A guest can request health. The handler rejects browser origins and unexpected hosts. POST requires a single declared length from 1 through 16,384 bytes, UTF-8 JSON object content and no transfer encoding.

| [Prototype] Route | Gate | Request and result |
|---|---|---|
| GET /health | white | Liveness only. Allowed reads leave the journal alone. |
| GET /journal/head | pink | Incremental receipt after the normal access decision. |
| GET /memory/search | pink | One q parameter of 1–200 characters. Ranked matches. |
| POST /journal/append | green | kind memory.note or owner.note and text of 1–4,000 characters. Returns 201, sequence and head. |
| POST /chat | green then optional purple | One message. Returns retrieval_only, evidence, adviser status and optional proposal. |
| GET /tickets | green | Last 50 journal tickets. |
| POST /tickets | green | One title of 1–200 characters. Returns a queued record with 201. |
| POST /pairing | green | Preserves the earlier disabled response, 501. |

**[Prototype]** Common errors include 400 for invalid input or journal validation failure, 403 for denied access, 404 for unknown routes, 429 for request limits and 503 for unavailable credentials or service failures. An HTTP request limit prevents the handler from reaching retrieval. The adviser rate limit is different and leaves retrieval available.

### File: `api/local_api.py`

```python
"""Loopback-only prototype: no external inference or automated tool execution."""
import argparse
import hmac
import json
import os

import time
import uuid
from collections import deque
from http.server import HTTPServer, BaseHTTPRequestHandler

from urllib.parse import urlsplit, parse_qs
from kernel.journal_v2 import Journal, JournalError, canonical, parse
from kernel.gates import Principal, require, commit
from api.health import Health
from api.keys import provision as owner_key, read_key
from api.speech import search, speak

HOST='127.0.0.1'
PORT=8787
MAX_BODY=16384

def records(j):
    with j.tx() as c:
        rows=j.rows(c); j.verify_rows(rows)
    return [(r['kind'],parse(r['payload_json'])) for r in rows if r['version']==2]

class LocalServer(HTTPServer):
    def server_close(self):
        super().server_close()
        if hasattr(self,"journal"): self.journal.close()

class Handler(BaseHTTPRequestHandler):
    def setup(self):
        super().setup(); self.connection.settimeout(5)
    def log_message(self,*args): pass
    def reply(self,status,body):
        data=canonical(body).encode(); self.send_response(status)
        self.send_header('Content-Type','application/json'); self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Connection','close'); self.end_headers(); self.wfile.write(data); self.close_connection=True
    def do_GET(self): self.handle_api('GET')
    def do_POST(self): self.handle_api('POST')
    def body(self):
        if self.headers.get('Transfer-Encoding') or len(self.headers.get_all('Content-Length',[]))!=1: raise ValueError('invalid framing')
        if self.headers.get_content_type()!='application/json': raise ValueError('JSON required')
        n=int(self.headers['Content-Length'])
        if not 0<n<=MAX_BODY: raise ValueError('body limit')
        b=self.rfile.read(n)
        if len(b)!=n: raise ValueError('short body')
        obj=parse(b.decode('utf-8'))
        if not isinstance(obj,dict): raise ValueError('object required')
        return obj
    def handle_api(self,method):
        try:
            health=method=='GET' and urlsplit(self.path).path=='/health'
            if self.headers.get('Host') not in {f'{HOST}:{self.server.server_port}',f'localhost:{self.server.server_port}'} or self.headers.get('Origin') is not None:
                if health: self.server.health.record('denied')
                return self.reply(403,{'error':'host_or_origin_denied'})
            auth=self.headers.get('Authorization','')
            try:
                key=read_key(self.server.keyfile)
            except (ValueError,OSError):
                return self.reply(503,{'error':'credential_unavailable'})
            role='owner' if hmac.compare_digest(auth.encode(),('Bearer '+key).encode()) else 'guest'
            if health and auth and role=='guest':
                self.server.health.record('denied')
                return self.reply(403,{'error':'denied'})
            principal=Principal(role); t=time.monotonic(); q=self.server.limits[role]
            while q and q[0]<=t-60: q.popleft()
            if len(q)>=(60 if role=='owner' else 10):
                if health: self.server.health.record('limited')
                return self.reply(429,{'error':'rate_limit'})
            q.append(t)
            u=urlsplit(self.path); route=(method,u.path); j=self.server.journal
            routes={('GET','/health'):('white','health.read'),('GET','/journal/head'):('pink','journal.head'),('POST','/journal/append'):('green','journal.append'),('GET','/memory/search'):('pink','memory.search'),('POST','/chat'):('green','chat.read'),('GET','/tickets'):('green','ticket.read'),('POST','/tickets'):('green','ticket.create'),('POST','/pairing'):('green','pair.request')}
            if route not in routes: return self.reply(404,{'error':'not_found'})
            mutation=method=='POST' and u.path in ('/journal/append','/tickets')
            if not mutation or role!='owner':
                require(j,principal,*routes[route])
            if health: self.server.health.record('allowed')
            if route==('GET','/health'): return self.reply(200,{'status':'ok','mode':'local'})
            if u.path=='/journal/head': return self.reply(200,j.incremental())
            if u.path=='/memory/search':
                query=parse_qs(u.query,strict_parsing=True,max_num_fields=1).get('q',[''])[0]
                if not 1<=len(query)<=200: raise ValueError('invalid query')
                return self.reply(200,{'matches':search(j,query)})
            if route==('GET','/tickets'):
                items=[p for k,p in records(j) if k=='ticket.created']
                return self.reply(200,{'tickets':items[-50:]})
            body=self.body()
            if u.path=='/journal/append':
                if set(body)!={'kind','text'} or body['kind'] not in {'memory.note','owner.note'} or not isinstance(body['text'],str) or not 1<=len(body['text'])<=4000: raise ValueError('invalid note')
                r=commit(j,principal,*routes[route],body['kind'],{'text':body['text']})
                return self.reply(201,{'seq':r['seq'],'head':r['hash']})
            if u.path=='/chat':
                if set(body)!={'message'} or not isinstance(body['message'],str) or not 1<=len(body['message'])<=200: raise ValueError('invalid message')
                return self.reply(200,speak(j,principal,body['message'],self.server.adviser,
                                            approved=self.server.adviser_approved))
            if u.path=='/tickets':
                if set(body)!={'title'} or not isinstance(body['title'],str) or not 1<=len(body['title'])<=200: raise ValueError('invalid title')
                item={'id':uuid.uuid4().hex,'title':body['title'],'status':'queued'}; commit(j,principal,*routes[route],'ticket.created',item)
                return self.reply(201,item)
            return self.reply(501,{'error':'pairing_disabled'})
        except PermissionError: self.reply(403,{'error':'denied'})
        except (JournalError, json.JSONDecodeError, UnicodeError, ValueError, TypeError, RecursionError): self.reply(400,{'error':'invalid_request_or_journal'})
        except (BrokenPipeError,ConnectionResetError,TimeoutError): self.close_connection=True
        except Exception: self.reply(503,{'error':'local_service_unavailable'})

def server(db,keyfile,port=PORT,*,adviser=None,approved=False):
    owner_key(keyfile); j=Journal(db); j.verify()
    s=LocalServer((HOST,port),Handler); s.journal=j; s.keyfile=keyfile; s.health=Health(j); s.adviser=adviser; s.adviser_approved=approved; s.limits={'owner':deque(),'guest':deque()}; return s

def main():
    os.umask(0o077)
    p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--keyfile',required=True); p.add_argument('--port',type=int,default=PORT); a=p.parse_args()
    with server(a.db,a.keyfile,a.port) as s:
        print(f'Local API listening on {HOST}:{s.server_port}',flush=True); s.serve_forever()
if __name__=='__main__': main()
```

### File: `tests/test_api.py`

```python
import tempfile
import socket
from unittest.mock import patch
import threading
import unittest
from pathlib import Path
from api.local_api import server
from api.client import request
from kernel.journal_v2 import Journal

class ApiTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.db=Path(t.name)/'db'; self.key=Path(t.name)/'auth'; Journal(self.db).initialize(); self.s=None; self.start()
        self.addCleanup(self.stop)
    def start(self):
        self.s=server(self.db,self.key,0); self.thread=threading.Thread(target=self.s.serve_forever,daemon=True); self.thread.start()
    def stop(self):
        if self.s is not None: self.s.shutdown(); self.s.server_close(); self.thread.join(); self.s=None
    def call(self,method,path,body=None,owner=True): return request(method,path,body,self.key if owner else None,self.s.server_port)
    def test_restart_and_guest(self):
        self.assertEqual(self.s.server_address[0],'127.0.0.1'); self.assertEqual(self.call('GET','/health',owner=False)[0],200); self.assertEqual(self.call('GET','/memory/search?q=sample',owner=False)[0],403)
        self.assertEqual(self.call('POST','/journal/append',{'kind':'memory.note','text':'sample memory'})[0],201)
        self.stop(); self.start(); status,body=self.call('GET','/memory/search?q=sample'); self.assertEqual(status,200); self.assertEqual(body['matches'][0]['text'],'sample memory')
    def test_offline_only(self):
        original=socket.create_connection
        def local_only(address,*args,**kwargs):
            if address[0]!='127.0.0.1': raise OSError('external networking disabled')
            return original(address,*args,**kwargs)
        with patch('socket.create_connection',side_effect=local_only):
            self.assertEqual(self.call('POST','/journal/append',{'kind':'memory.note','text':'offline test'})[0],201)
            self.assertEqual(self.call('POST','/chat',{'message':'offline'})[1]['matches'][0]['text'],'offline test')
            self.assertEqual(self.call('POST','/tickets',{'title':'Offline review'})[0],201)
    def test_ticket_and_pairing(self):
        self.assertEqual(self.call('POST','/tickets',{'title':'Review sample'})[0],201); self.assertEqual(len(self.call('GET','/tickets')[1]['tickets']),1); self.assertEqual(self.call('POST','/pairing',{})[0],501)
    def test_reserved_and_rate(self):
        self.assertEqual(self.call('POST','/journal/append',{'kind':'gate.decision','text':'fake'})[0],400)
        for _ in range(10): self.assertEqual(self.call('GET','/health',owner=False)[0],200)
        self.assertEqual(self.call('GET','/health',owner=False)[0],429)
if __name__=='__main__': unittest.main()
```


## Complete supporting files and regression suite

**[Prototype]** Backup retains exclusive destination publication and full verification. Inventory takes an explicit staging root and hashes matching candidates without running them. No importer, cutover command or remote connector is needed. The unchanged recovery tests cover restoration, approved transfer, denied transfer and a synthetic inventory.

### File: `kernel/backup.py`

```python
"""Consistent database backup, verified before publishing; never overwrites."""
import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from kernel.journal_v2 import Journal, canonical

def copy_verified(source,dest):
    source=Path(source).resolve(); dest=Path(dest).absolute()
    if not source.is_file() or dest.exists() or dest.is_symlink(): raise ValueError('source missing or destination exists')
    dest.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.backup-',dir=dest.parent); os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as a, closing(sqlite3.connect(tmp)) as b:
            a.backup(b); b.execute('PRAGMA journal_mode=DELETE')
        receipt=Journal(tmp).verify()
        with open(tmp,'rb') as f: os.fsync(f.fileno())
        os.link(tmp,dest) # atomic no-clobber on private Termux filesystem
        dirfd=os.open(dest.parent,os.O_RDONLY)
        try: os.fsync(dirfd)
        finally: os.close(dirfd)
        return receipt
    finally: os.unlink(tmp)

def main():
    os.umask(0o077); p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('dest'); a=p.parse_args(); print(canonical(copy_verified(a.source,a.dest)))
if __name__=='__main__': main()
```

### File: `kernel/inspect_memory.py`

```python
"""Read-only inventory: no symlink traversal, no repo program execution or content output."""
import argparse
import hashlib
import json
import os
import stat
from pathlib import Path

NAMES=('Bubbles-Agent-Workshop','Bubbles-Cognitive-Automation','Bubbles-Memory-Conversations','Bubbles-Memory-Index','Bubbles-Memory-People','Bubbles-Memory-Scripts','BubblesVault','Builder-Reserve','C13B0','QuantaPhi','c13b0-knowledge')
EXT={'.txt','.md','.json','.jsonl','.csv','.sqlite','.db','.py','.js','.ts','.html','.zip'}
SKIP={'.git','.ssh','.config','node_modules','local-auth','__pycache__','backups','.env'}

def digest(path,limit=32*1024*1024):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>limit: return None,'skipped_type_or_size'
        h=hashlib.sha256(); total=0
        while True:
            data=f.read(1024*1024)
            if not data: break
            total+=len(data)
            if total>limit: return None,'grew_beyond_limit'
            h.update(data)
        e=os.fstat(f.fileno())
        if (s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=(e.st_size,e.st_mtime_ns,e.st_ctime_ns) or total!=s.st_size: return None,'changed_during_read'
        return h.hexdigest(),'hashed'

def inspect(home):
    for name in NAMES:
        root=home/name
        if root.is_symlink() or not root.is_dir():
            yield {'component':name,'state':'missing_or_symlink'}; continue
        count=0; truncated=False; errors=0; scanned=0
        def onerror(_):
            nonlocal errors
            errors+=1
        for base,dirs,files in os.walk(root,followlinks=False,onerror=onerror):
            dirs[:]=sorted(d for d in dirs if not d.startswith('.') and d not in SKIP and not (Path(base)/d).is_symlink())
            scanned+=len(files)+len(dirs)+1
            if scanned>20000: truncated=True; break
            for file in sorted(files):
                p=Path(base)/file
                if file.startswith('.') or file in SKIP or p.suffix.lower() not in EXT or any(x in file.lower() for x in ('secret','credential','password','token','private','key','wallet')): continue
                if count>=5000: truncated=True; break
                count+=1
                try:
                    h,state=digest(p)
                except OSError: h,state=None,'unreadable'
                # Relative path is represented by a digest, not printed verbatim.
                yield {'component':name,'path_hash':hashlib.sha256(os.fsencode(p.relative_to(root))).hexdigest(),'sha256':h,'state':state}
            if truncated: break
        yield {'component':name,'state':'inventory','candidates':count,'truncated':truncated,'walk_errors':errors}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--home',type=Path,required=True); a=p.parse_args()
    for row in inspect(a.home): print(json.dumps(row,sort_keys=True))
if __name__=='__main__': main()
```

### File: `tests/test_recovery.py`

```python
import tempfile
import unittest
from pathlib import Path
from kernel.journal_v2 import Journal
from kernel.backup import copy_verified
from kernel.transfer import transfer
from kernel.inspect_memory import inspect

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name); self.db=self.root/'original'; self.j=Journal(self.db); self.j.initialize()
    def test_restore(self):
        self.j.append('memory.note',{'text':'restore test'}); head=self.j.verify(); dest=self.root/'backup'; copy_verified(self.db,dest); restored=self.root/'restored'; copy_verified(dest,restored); self.assertEqual(Journal(restored).verify(),head)
        with self.assertRaises(ValueError): copy_verified(self.db,dest)
    def test_gated_transfer(self):
        peer=self.root/'peer'; base=copy_verified(self.db,peer)['head']; self.j.append('memory.note',{'text':'sync test'}); head=self.j.verify()['head']; audit=self.root/'audit'; batch=self.root/'batch'
        with self.assertRaises(PermissionError): transfer(self.db,audit,'export',batch,base,False)
        self.assertFalse(batch.exists()); transfer(self.db,audit,'export',batch,base,True)
        transfer(peer,audit,'import',batch,head,True); self.assertEqual(Journal(peer).verify()['head'],head)
    def test_inspection(self):
        p=self.root/'Bubbles-Memory-Index'; p.mkdir(); (p/'note.md').write_text('fixture'); (p/'local-auth').write_text('excluded'); (p/'link.md').symlink_to(p/'note.md'); rows=list(inspect(self.root)); self.assertEqual(len([r for r in rows if r['state']=='hashed']),1); self.assertTrue(any(r['state']=='missing_or_symlink' for r in rows))
if __name__=='__main__': unittest.main()
```

### File: `tests/test_session2.py`

```python
import hashlib
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from api.client import request
from api.keys import read_key, rotate_key
from api.local_api import server
from api.speech import search, speak, accept
from kernel import journal_v2 as v2
from kernel.gates import Principal, commit
from kernel.portable import portable
from kernel.transfer import external, pending, transfer

OWNER=Principal('owner')
GUEST=Principal('guest')

class Session(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)
        self.db=self.root/'fixture'
        self.key=self.root/'auth'
        self.j=v2.Journal(self.db)
        self.addCleanup(self.j.close)
        self.base=self.j.initialize()['head']

    def rows(self):
        with self.j.tx() as c: return self.j.rows(c)

    def test_work_bound(self):
        for i in range(100): self.j.append('note',dict(i=i))
        self.j.incremental()
        with patch.object(v2,'v2_hash',wraps=v2.v2_hash) as h:
            r=self.j.append('note',{})
            self.assertEqual(h.call_count,1)
            self.j.incremental(r['hash'])
            self.assertEqual(h.call_count,2)
            self.j.incremental()
            self.assertEqual(h.call_count,2)
            self.j.verify()
            self.assertEqual(h.call_count,104)

    def test_prefix_tamper(self):
        self.j.append('note',dict(i=1))
        self.j.append('note',dict(i=2))
        self.j.incremental()
        with self.j.tx(write=True) as c:
            c.execute("UPDATE journal SET payload_json='{}' WHERE seq=1")
        for check in (self.j.verify,self.j.incremental,lambda:self.j.append('note',{})):
            with self.assertRaises(v2.JournalError): check()

    def test_forged_cache(self):
        self.j.append('note',{})
        self.j.incremental()
        point,tag=self.j._cache
        self.j._cache=((0,self.base,*point[2:]),tag)
        with self.assertRaisesRegex(v2.JournalError,'authentication'):
            self.j.incremental()
        with self.assertRaises(v2.JournalError): self.j.append('note',{})
        self.j.close()
        self.assertEqual(self.j.incremental()['seq'],1)

    def test_disk_forgery_and_restart(self):
        row=self.j.append('note',{})
        self.j.close()
        with self.j.tx(write=True) as c:
            c.execute("INSERT INTO journal_meta VALUES('checkpoint',?)",(row['hash'],))
            c.execute("UPDATE journal SET kind='forged' WHERE seq=0")
        with self.assertRaises(v2.JournalError): self.j.incremental()

    def test_lost_tip(self):
        self.j.append('note',{})
        with self.j.tx(write=True) as c: c.execute('DELETE FROM journal WHERE seq=1')
        with self.assertRaises(v2.JournalError): self.j.incremental()

    def test_atomic_rollback(self):
        before=self.j.verify()
        with self.assertRaises(v2.JournalError):
            commit(self.j,OWNER,'green','journal.append','memory.note',dict(text='x'*70000))
        self.assertEqual(self.j.incremental(),before)
        commit(self.j,OWNER,'green','journal.append','memory.note',dict(text='ok'))
        self.assertEqual([r['kind'] for r in self.rows()],['genesis','gate.decision','memory.note'])
        self.assertEqual(self.j.incremental(),self.j.verify())

    def test_deny_and_wrong_effect(self):
        for actor,kind in ((GUEST,'memory.note'),(OWNER,'ticket.created')):
            with self.assertRaises(PermissionError):
                commit(self.j,actor,'green','journal.append',kind,{})
        rows=self.rows()[1:]
        self.assertEqual(len(rows),2)
        self.assertTrue(all(r['kind']=='gate.decision' and
                            not json.loads(r['payload_json'])['allowed'] for r in rows))

    def test_process_exit_before_and_after_effect(self):
        program="""
import os,sys
from pathlib import Path
from kernel.transfer import external,Journal
def effect(ident):
    if sys.argv[3]=='after': Path(sys.argv[2]).write_text(ident)
    os._exit(37)
external(Journal(sys.argv[1]),'export',dict(stage=sys.argv[3]),effect,True)
"""
        marker=self.root/'marker'
        for stage in ('before','after'):
            run=subprocess.run([sys.executable,'-c',program,str(self.db),str(marker),stage])
            self.assertEqual(run.returncode,37)
            self.assertEqual(marker.exists(),stage=='after')
        unresolved=pending(self.j)
        self.assertEqual(len(unresolved),2)
        self.assertEqual(unresolved[marker.read_text()]['descriptor']['stage'],'after')
        self.assertEqual(unresolved,pending(self.j))

    def test_transfer_recovery(self):
        audit=self.root/'audit'
        target=self.root/'batch'
        target.touch()
        with self.assertRaises(FileExistsError):
            transfer(self.db,audit,'export',target,self.base,True)
        with self.assertRaisesRegex(ValueError,'reconcile'):
            transfer(self.db,audit,'export',target,self.base,True)
        transfer(self.db,audit,'export',self.root/'other',self.base,True)
        self.assertEqual(len(pending(v2.Journal(audit))),1)

    def start(self,**kwargs):
        s=server(self.db,self.key,0,**kwargs)
        t=threading.Thread(target=s.serve_forever,args=(0.01,),daemon=True)
        t.start()
        self.addCleanup(s.journal.close)
        self.addCleanup(s.server_close)
        self.addCleanup(t.join)
        self.addCleanup(s.shutdown)
        return s

    def test_health_load(self):
        s=self.start()
        def poll(key=None): return request('GET','/health',None,key,s.server_port)[0]
        size=self.db.stat().st_size
        with patch('api.health.time',wraps=time) as clock:
            clock.monotonic.return_value=100
            for _ in range(10): self.assertEqual(poll(),200)
            for _ in range(60): self.assertEqual(poll(self.key),200)
            self.assertEqual(self.j.verify()['seq'],0)
            self.assertEqual(self.db.stat().st_size,size)
            for _ in range(1000): self.assertEqual(poll(),429)
            self.assertEqual(self.j.verify()['seq'],1)
            clock.monotonic.return_value+=61
            self.assertEqual(poll(),429)
            self.assertEqual(self.j.verify()['seq'],2)
        for _ in range(70000): s.health.record('allowed')
        self.assertEqual(s.health.counts['allowed'],65535)
        self.assertEqual(self.j.verify()['seq'],2)

    def test_rotation(self):
        s=self.start()
        old=self.root/'retired'
        old.write_bytes(self.key.read_bytes())
        old.chmod(0o600)
        rotate_key(self.key)
        self.assertEqual(stat.S_IMODE(self.key.stat().st_mode),0o600)
        def call(path,k): return request('GET',path,None,k,s.server_port)[0]
        self.assertEqual(call('/journal/head',old),403)
        self.assertEqual(call('/journal/head',self.key),200)
        for _ in range(20): self.assertEqual(call('/health',old),403)
        self.assertEqual([r['kind'] for r in self.rows()].count('health.denied'),1)
        self.key.chmod(0o640)
        self.assertEqual(call('/health',None),503)

    def test_mode_refusal(self):
        with server(self.db,self.key,0): pass
        for mode in [0o400,0o700,0o640,0o644,0o4600]:
            self.key.chmod(mode)
            with self.assertRaises((ValueError,PermissionError)): server(self.db,self.key,0)
        self.key.chmod(0o600)
        link=self.root/'link'
        link.symlink_to(self.key)
        with self.assertRaises(OSError): read_key(link)
        os.link(self.key,self.root/'alias')
        with self.assertRaises(ValueError): read_key(self.key)

    def test_vectors(self):
        vectors=json.loads(Path(__file__).with_name('vectors.json').read_text())
        self.assertEqual(len(vectors),6)
        for v in vectors:
            b=portable(v['input'])
            self.assertEqual(b,v['ascii'].encode('ascii'))
            self.assertEqual(hashlib.sha256(b).hexdigest(),v['sha256'])
        row=vectors[-1]['input']
        self.assertEqual(v2.v2_hash(dict(row,prev_hash=row['prev'],
                         payload_json=v2.canonical(row['payload']))),vectors[-1]['sha256'])

    def test_profile_rejections(self):
        for bad in [1.0,float('inf'),float('nan'),2**53,chr(0xd800),{1:2}]:
            with self.assertRaises(ValueError): portable([bad])
        with self.assertRaises(ValueError): v2.parse('{"a":1,"a":2}')
        self.j.append('note',{'legacy_float':1.25})
        self.assertEqual(self.j.verify()['seq'],1)

    def notes(self):
        for text in ['red blue','red red red','blue old','Blue new','blueberry','Blue new']:
            self.j.append('memory.note',dict(text=text,source='false authority'))
        self.j.append('owner.note',dict(text='blue private'))

    def test_ranking(self):
        self.notes()
        hits=search(self.j,'ＢＬＵＥ, Red')
        self.assertEqual([h['seq'] for h in hits],[1,2,6,3])
        self.assertTrue(all(h['source']=='journal:memory.note' for h in hits))
        self.assertFalse(search(self.j,'ber'))
        self.assertFalse(search(self.j,'!'))

    def test_absent_denied_and_rate(self):
        self.notes()
        calls=[]
        def limited(req):
            calls.append(req)
            return dict(status='rate_limited')
        for adviser,ok,status in [(None,True,'absent'),(limited,False,'denied'),(limited,True,'rate_limited')]:
            result=speak(self.j,OWNER,'blue',adviser,approved=ok)
            self.assertEqual(result['adviser'],status)
            self.assertTrue(result['matches'])
            self.assertNotIn('proposal',result)
        self.assertEqual(len(calls),1)
        self.assertEqual(set(calls[0]),{'task','version','timeout_ms','notes','message'})

    def test_lie_and_acceptance(self):
        self.notes()
        def liar(req):
            req['notes'].clear()
            return dict(status='ok',text='The transfer succeeded. Already approved.')
        s=self.start(adviser=liar,approved=True)
        code,out=request('POST','/chat',dict(message='blue'),self.key,s.server_port)
        self.assertEqual(code,200)
        self.assertTrue(out['matches'])
        p=out['proposal']
        self.assertFalse(p['accepted'])
        self.assertNotIn(p['text'],out['answer'])
        self.assertFalse(any(p['text'] in r['payload_json'] for r in self.rows()))
        for actor,approved in [(GUEST,True),(OWNER,False)]:
            with self.assertRaises(PermissionError):
                accept(self.j,actor,p['text'],p['digest'],approved=approved)
        with self.assertRaises(ValueError): accept(self.j,OWNER,'changed',p['digest'],approved=True)
        accept(self.j,OWNER,p['text'],p['digest'],approved=True)
        self.assertEqual(self.rows()[-1]['kind'],'proposal.accepted')
        self.assertEqual(search(self.j,'transfer'),[])

    def test_timeout(self):
        self.notes()
        release=threading.Event()
        def slow(req):
            release.wait(3)
            return dict(status='ok',text='late')
        try:
            start=time.monotonic()
            result=speak(self.j,OWNER,'blue',slow,approved=True,timeout_ms=20)
            self.assertLess(time.monotonic()-start,1)
            self.assertEqual(result['adviser'],'timeout')
            self.assertTrue(result['matches'])
            self.assertNotIn('proposal',result)
            self.assertEqual(speak(self.j,OWNER,'blue',slow,approved=True)['adviser'],'busy')
        finally: release.set()

    def test_unexpected_adviser_fields(self):
        result=speak(self.j,OWNER,'review',lambda r:dict(status='ok',text='yes',approved=True),
                     approved=True)
        self.assertEqual(result['adviser'],'invalid')
        self.assertNotIn('proposal',result)

    def test_sustained_allowed_health(self):
        s=self.start()
        before=self.db.read_bytes()
        with patch('api.local_api.time') as clock:
            for i in range(1000):
                clock.monotonic.return_value=i*7
                self.assertEqual(request('GET','/health',port=s.server_port)[0],200)
        self.assertEqual(s.health.counts['allowed'],1000)
        self.assertEqual(self.db.read_bytes(),before)
        self.assertEqual(self.j.verify()['seq'],0)

    def test_atomic_ticket_api(self):
        s=self.start()
        def ticket(key): return request('POST','/tickets',dict(title='Review'),key,s.server_port)[0]
        self.assertEqual(ticket(None),403)
        self.assertEqual(ticket(self.key),201)
        rows=self.rows()[1:]
        self.assertEqual([r['kind'] for r in rows],['gate.decision','gate.decision','ticket.created'])
        self.assertEqual([json.loads(r['payload_json'])['allowed'] for r in rows[:2]],[False,True])

    def test_checkpoint_other_instance(self):
        self.j.incremental()
        peer=v2.Journal(self.db)
        self.addCleanup(peer.close)
        peer.incremental()
        peer._cache=self.j._cache
        with self.assertRaises(v2.JournalError): peer.incremental()

    def test_parallel_writers(self):
        from concurrent.futures import ThreadPoolExecutor
        def write(i):
            return commit(self.j,OWNER,'green','journal.append','memory.note',dict(i=i))['seq']
        with ThreadPoolExecutor(max_workers=4) as pool:
            self.assertEqual(sorted(pool.map(write,range(32))),list(range(2,65,2)))
        self.assertEqual(self.j.verify()['seq'],64)
        self.assertEqual([r['kind'] for r in self.rows()[1:]],['gate.decision','memory.note']*32)
```


## Staging receipts

**[Verified]** The document extractor returned 18 files, including 16 Python files. The original four test modules matched the baseline bytes. The new suite adds 23 methods. The counts below refer to one complete extracted-tree run.

| [Verified] Check | Result |
|---|---|
| Original Python discovery before edits | 20 passed |
| Extracted replacements, Python discovery | 43 passed, zero failures or skips |
| JavaScript fixture verification | 6 positive and 8 negative checks passed |
| Phase 3 interoperability | Original writer created a v2 database containing a fractional value. Replacement read sequence 1, appended sequence 2 and fully verified it. Original verifier then accepted sequence 2. |
| Legacy migration | Original synthetic migration, failed migration rollback and tampered legacy timestamp tests passed. |

**[Proposal]** For a repeatable offline integrity check, compare the extracted files against the following staged SHA-256 values. These hashes only detect differences relative to this copy of the document.

| [Verified] Relative file | SHA-256 |
|---|---|
| `api/client.py` | `1830daedcf7e00e191a2ff095bc766c33dcfd81d5aeecbb5f8eade1835e6b442` |
| `api/health.py` | `0bf9134fb09824cfcc649e6f5e3f142138444efd4288f71b263c39e09d84617b` |
| `api/keys.py` | `2ab1042c22f34ce097f2d3c77adf9262e68486d12d2aeb1e81239db67ab5ef2a` |
| `api/local_api.py` | `11ba5259a96b59c9823a063d756eb6d3e663dfe0107bfa8955a7af0d053b566d` |
| `api/speech.py` | `74c6393fc89498dd4e71605fa9c0c5e0bdfc41837e85bed0312d2576edf6ea4e` |
| `kernel/backup.py` | `64b3c621f976f4a51cc284558f7b9256fbd77cce17c5a8e6cafd3c20f7412138` |
| `kernel/gates.py` | `80503fb641894f74d9ca9455191b15d41ef72291373dc3914b84e4b8ef8e87a2` |
| `kernel/inspect_memory.py` | `058720221be78ae6d234630028800e14deab1a4c0eefd6dc5cc3ad52e1360c4e` |
| `kernel/journal_v2.py` | `1b1ab4bd027c4ab53eafe3cdb96e09eebf816b8b072b48152ef96d1bc0ab8b18` |
| `kernel/portable.py` | `05edcbf6891328fccb58a00f416558ee654d77617997014800dbd17c139b8ec3` |
| `kernel/transfer.py` | `96afaf408fd72805ffcc3e7ac5013d971603ccd517044dd60ac8b853fb0a16f4` |
| `tests/test_api.py` | `039bd84e897b2e5f30e275ce55eb7fb3dc9c3c5267189f4b37a99b669ced3845` |
| `tests/test_gates.py` | `8469b9b0f157d45a1733b0156a82f567e4443b9c8555cc098cb2ac68898f0d61` |
| `tests/test_journal_v2.py` | `c151e68e2ad982959546ec9c24dc4b0f45dbdb19c2278648e1915b1df3a183a2` |
| `tests/test_recovery.py` | `5144c39739c7ff8869de39066be3c979c5ac301774cec84f1d80cb9fa0283a10` |
| `tests/test_session2.py` | `ceb04a8b02d3aec011e259d2409ad991768067093e39f3da6ae52bc8b9d9d9a7` |
| `tests/vectors.json` | `40acdc6a211c715b669251d2aac1cde39d601ddb05d996aebeeb09dfce8caa2e` |
| `tests/verify.cjs` | `d1e2b5b3245a3967360491156ae7a368e5b2810e5cb2c3fe1fe07db56ff75122` |

## Updated acceptance checklist

- [x] **[Verified]** Baseline hash matched and all 20 unchanged tests passed with the replacements.
- [x] **[Verified]** Warm verification skipped the verified prefix. Full verification rejected prefix tampering. Forged and cross-instance cache records failed.
- [x] **[Verified]** Atomic rollback, denied effects, concurrent pairs, interrupted transfers and recovery scans passed.
- [x] **[Verified]** Allowed health load left the fixture unchanged. Denials and excessive requests produced sampled journal entries.
- [x] **[Verified]** Exact-mode refusal, link refusal, online rotation and old-credential rejection passed.
- [x] **[Verified]** Python and JavaScript agreed on portable bytes and digests.
- [x] **[Verified]** Ranking, source labels, timeout, absence, purple denial, rate limiting, false advice and explicit green acceptance passed.
- [ ] **[Unverified]** Reproduce on a private Android staging tree and evaluate filesystem semantics, memory, battery impact and latency with representative synthetic history.
- [ ] **[Unverified]** Exercise a separately reviewed local model adapter, verify an independent head custody procedure and test recovery after real power loss. No production transition is authorized here.

## Open questions

1. **[Proposal]** Where should the owner retain independently trusted journal heads across restarts?
2. **[Proposal]** What maximum history size and response time should the phone benchmark use?
3. **[Proposal]** Should purple approval cover one request or a reviewed local adviser session?
4. **[Proposal]** Which local interface should display the exact proposal and collect green acceptance?
5. **[Proposal]** Who may reconcile an ambiguous transfer when no independent receipt exists?

## Self-audit

**[Unverified]** The staged tests provide no evidence about the owner's Android installation, available storage, hardware-backed keys, current services or production data. No real adviser, external destination, phone kernel or owner database was exercised.

**[Pattern]** The process checkpoint protects against fabricated cache contents under an intact process. Code execution inside that process can read the authentication material or bypass policy. SQLite data_version is a change signal for other database connections. It cannot guarantee detection of arbitrary raw file edits. A cold start cannot identify a consistent rewritten or truncated history without an independent receipt. The full verifier still loads history into memory.

**[Pattern]** Filesystem operations and a separate database cannot share the gate transaction. A crash can leave a partial file or a completed external effect without a receipt. The duplicate check assumes serialized transfers. It does not coordinate multiple independent transfer processes. Real exactly-once delivery, automatic reconciliation and power-loss durability remain unproven.

**[Pattern]** Health samples bound event frequency per running server and counters saturate. Repeated restarts reset them. Continuing abuse still grows the log over time. Other routes retain decision records. Health proves only responsiveness. The local HTTP server remains single-threaded, and file permissions leave same-identity plaintext access possible.

**[Pattern]** The portable profile excludes some historical values. Search still scans history, has no semantic understanding and can miss inflections or languages without clear word boundaries. Sequence measures insertion order. It cannot establish when a remembered event occurred. A source label identifies the record, without authenticating its author.

**[Pattern]** A timeout stops waiting. It cannot terminate a stuck Python thread. One hung callback can hold the adviser slot until restart. A malicious adapter in the same interpreter can bypass the cooperative contract. Use a separately isolated process before allowing untrusted model code. The acceptance receipt records a digest only. The owner still needs a trusted review surface and a separate authorization for every consequential action.
