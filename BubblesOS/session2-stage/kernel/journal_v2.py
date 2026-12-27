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
