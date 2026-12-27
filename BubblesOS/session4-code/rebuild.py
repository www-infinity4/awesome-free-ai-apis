"""Run from the extracted directory. Inputs are frozen, trusted local snapshots."""
import argparse, hashlib, json, os, re, shutil, sqlite3
from pathlib import Path

ROOT = Path.home() / 'BubblesOS' / 'session4-stage'
KINDS = {'rogers-consensus':28, 'infinity-ledger':None, 'starquest-ledger':None}

def require(ok, why):
    if not ok:
        raise ValueError(why)

def digest(p):
    with p.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda:f.read(262144), b''):
            h.update(block)
        return h.hexdigest()

def inside(base, name):
    p = base / name
    require(not Path(name).is_absolute() and p.resolve().is_relative_to(base.resolve())
            and p.is_file() and not p.is_symlink(), 'unsafe input')
    return p

def ident(name):
    require(re.fullmatch('[A-Za-z_][A-Za-z_0-9]*',name)
            and not name.lower().startswith(('sqlite_', 's4_')), 'invalid name')
    return '"' + name + '"'

def readonly(p):
    for ext in ('-wal','-journal'):
        require(not Path(str(p)+ext).exists(), 'need closed snapshot')
    db = sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1', uri=True)
    db.execute('pragma trusted_schema=off')
    return db

def check(db):
    require(db.execute('pragma integrity_check').fetchall()==[('ok',)],'integrity failed')
    require(db.execute('pragma foreign_key_check').fetchone() is None,'foreign key error')

def source(p, t):
    cols = t['columns']
    require(cols and len(set(c.lower() for c in cols))==len(cols),'columns')
    for c, typ in cols.items():
        require(c.lower() not in ('rowid','oid','_rowid_'),'reserved row alias')
        ident(c)
        require(typ in ('INTEGER','TEXT','REAL','BLOB','NUMERIC'),'type')
    if p.suffix=='.jsonl':
        with p.open('rb') as f:
            while line:=f.readline(8388609):
                require(len(line)<=8388608, 'row over 8 MiB')
                row=json.loads(line, object_pairs_hook=unique)
                require(row.keys()==cols.keys(),'row shape')
                yield tuple(bytes.fromhex(row[c]['hex']) if isinstance(row[c],dict)
                            and set(row[c])=={'hex'} and cols[c]=='BLOB'
                            else row[c] for c in cols)
    else:
        db=readonly(p)
        try:
            table=ident(t['name'])
            require([r[1] for r in db.execute('pragma table_xinfo('+table+')')]==list(cols),
                    'source schema mismatch')
            require(db.execute('select type from sqlite_master where name=?',(t['name'],)).fetchone()
                    ==('table',),'missing source table')
            yield from db.execute('select * from '+table)
        finally:
            db.close()

def unique(items):
    d=dict(items)
    require(len(d)==len(items),'duplicate key')
    return d

def connect(p):
    db=sqlite3.connect(p,timeout=20)
    db.execute('pragma cache_size=-8192')
    db.execute('pragma temp_store=file')
    db.execute('pragma synchronous=FULL')
    return db

def accumulate(h,row):
    for value in row:
        data=value if isinstance(value,bytes) else repr(value).encode()
        h.update(type(value).__name__.encode()+len(data).to_bytes(8,'big')+data)

def rebuild(manifest, pin, root=ROOT, stop=None):
    manifest=Path(manifest)
    raw=manifest.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==pin,'manifest hash mismatch')
    m=json.loads(raw,object_pairs_hook=unique)
    kind=m['database']
    tables=m['tables']
    require(kind in KINDS and tables and (not KINDS[kind] or len(tables)==KINDS[kind]),'inventory')
    require(len({t['name'].lower() for t in tables})==len(tables),'duplicate table')
    home=root/kind/pin
    home.mkdir(parents=True,exist_ok=True,mode=0o700)
    dest=home/'snapshot.sqlite'
    paths={}
    for t in tables:
        ident(t['name'])
        require(type(t['rows']) is int and t['rows']>=0,'count')
        p=inside(manifest.parent,t['file'])
        if p not in paths:
            paths[p]=digest(p)
        require(paths[p]==t['sha256'],'bad shard hash')
    require(shutil.disk_usage(home).free>sum(p.stat().st_size for p in paths if not dest.exists())
            + 67108864,'low space')
    db=connect(dest)
    try:
        db.execute('create table if not exists s4_done(name text primary key,n integer,seal text)')
        if kind=='rogers-consensus':
            require(any(t.get('search') for t in tables),'no search columns')
            db.execute('create virtual table if not exists s4_search using fts5(src UNINDEXED, rid UNINDEXED, body)')
        for t in tables:
            name=t['name']
            table=ident(name)
            cols=t['columns']
            fields=t.get('search',[])
            require(all(cols[c]=='TEXT' for c in fields) and
                    (not fields or kind=='rogers-consensus'),'search mapping')
            done=db.execute('select n,seal from s4_done where name=?',(name,)).fetchone()
            if not done:
                p=inside(manifest.parent,t['file'])
                with db:
                    db.execute('begin immediate')
                    db.execute('create table '+table+'('+','.join(ident(c)+' '+v for c,v in cols.items())+')')
                    sql='insert into '+table+' values ('+','.join('?' for c in cols)+')'
                    n=0
                    h=hashlib.sha256()
                    for row in source(p,t):
                        accumulate(h,row)
                        rid=db.execute(sql,row).lastrowid
                        if fields:
                            body=' '.join(str(row[list(cols).index(c)] or '') for c in fields)
                            db.execute('insert into s4_search values(?,?,?)',(name,rid,body))
                        n+=1
                    require(n==t['rows'],'parity or input change')
                    if digest(p)!=paths[p]:
                        raise ValueError('input changed during restore')
                    db.execute('insert into s4_done values(?,?,?)',(name,n,h.hexdigest()))
                if stop==name:
                    raise InterruptedError('fixture stop')
            require(db.execute('select count(*) from '+table).fetchone()==(t['rows'],),'row drift')
            actual=hashlib.sha256()
            for row in db.execute('select * from '+table+' order by rowid'):
                accumulate(actual,row)
            require(db.execute('select seal from s4_done where name=?',(name,)).fetchone()
                    ==(actual.hexdigest(),),'content drift or type conversion')
            if fields:
                require(db.execute('select count(*) from s4_search where src=?',(name,)).fetchone()
                        ==(t['rows'],),'index drift')
        if kind=='rogers-consensus':
            with db:
                db.execute("insert into s4_search(s4_search) values('integrity-check')")
        check(db)
        require(all(digest(p)==h for p,h in paths.items()),'input drift')
    finally:
        db.close()
    return dict(database=kind,manifest=pin,tables=len(tables),rows={t['name']:t['rows'] for t in tables},
                snapshot=digest(dest),integrity='ok')

if __name__=='__main__':
    os.umask(0o077)
    a=argparse.ArgumentParser()
    a.add_argument('manifest',type=Path)
    args=a.parse_args()
    print(json.dumps(rebuild(args.manifest,input('Trusted manifest SHA-256: ').strip())))
