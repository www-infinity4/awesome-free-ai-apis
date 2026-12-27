import os, json, shutil, subprocess, tempfile, hashlib, time
from pathlib import Path
from rebuild import ROOT, require, digest, inside, connect, check, unique

def job(name,home=ROOT):
    if name in ('secret','payment','credential'):
        return 'owner_approval_required'
    if name not in ('build','repair','toolbox'):
        return 'unsupported'
    home.mkdir(parents=True,exist_ok=True)
    db=connect(home/'jobs.sqlite')
    try:
        db.execute('create table if not exists jobs(id integer primary key,name,state,notice)')
        with db:
            i=db.execute("insert into jobs(name,state) values(?,'running')",(name,)).lastrowid
        try:
            if name=='build':
                for p in Path(__file__).parent.glob('*.py'):
                    compile(p.read_bytes(),p.name,'exec')
            elif name=='repair':
                with db:
                    db.execute('reindex')
                    db.execute('pragma optimize')
                check(db)
            else:
                check(db)
                print('Free bytes',shutil.disk_usage(home).free)
        except Exception:
            with db:
                db.execute("update jobs set state='failed' where id=?",(i,))
            raise
        with db:
            db.execute("update jobs set state='complete',notice='queued' where id=?",(i,))
        return 'complete'
    finally:
        db.close()

def termux(event):
    tool=shutil.which('termux-notification')
    if not tool:
        return False
    try:
        return subprocess.run([tool,'--id',str(int(hashlib.sha256(event.encode()).hexdigest()[:7],16)),
            '--title','Bubbles','--content','A task finished. Open Bubbles for details.'],
            timeout=12,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
    except (OSError,subprocess.TimeoutExpired):
        return False

def drain(path,push=None,local=termux,wallet=False):
    require(path.is_file(),'missing queue')
    table,key,state=('notices','event','state') if wallet else ('jobs','id','notice')
    db=connect(path)
    try:
        with db:
            db.execute('begin immediate')
            row=db.execute(f"select {key} from {table} where {state}='queued' order by rowid limit 1").fetchone()
            if not row:
                return 'empty'
            event=path.stem+'.'+str(row[0])
            for method,fn in [('push_accepted',push),('local_accepted',local)]:
                try:
                    if fn and fn(event) is True:
                        break
                except Exception:
                    continue
            else:
                method='queued'
            db.execute(f'update {table} set {state}=? where {key}=?',(method,row[0]))
            return method
    finally:
        db.close()

def mirror(inventory,pin,root=ROOT):
    raw=inventory.read_bytes()
    require(hashlib.sha256(raw).hexdigest()==pin,'inventory hash')
    data=json.loads(raw,object_pairs_hook=unique)
    workers=data['workers']
    require(len(workers)==85 and data['site'] and data['reviewed'] is True,'inventory incomplete')
    import re
    require(len({w['name'].lower() for w in workers})==85,'duplicate worker')
    out=root/'mirror'
    out.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out) as d:
        tmp=Path(d)/'tree'
        groups=[('site',data['site'])]
        for w in workers:
            require(re.fullmatch('[a-zA-Z0-9_-]+',w['name']) and w['files'],'worker entry')
            groups.append(('workers/'+w['name'],w['files']))
        for group,files in groups:
            for rel,h in files.items():
                require(all(re.fullmatch('[A-Za-z0-9_-][A-Za-z0-9_.-]*',s)
                            for s in rel.split('/')),'unsafe path')
                require(Path(rel).suffix.lower() in
                    {'.html','.js','.mjs','.css','.ts','.svg','.png','.webp','.woff2','.jpg','.wasm'},
                    'unreviewed file type')
                src=inside(inventory.parent,group+'/'+rel)
                dst=tmp/group/rel
                dst.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(src,dst)
                require(digest(dst)==h,'mirror drift')
        (tmp/'inventory.json').write_bytes(raw)
        require(not (out/pin).exists(),'already staged')
        tmp.rename(out/pin)
    return out/pin

if __name__=='__main__':
    os.umask(0o077)
    mode=input('build / repair / toolbox / mirror / notify: ').strip()
    if mode=='mirror':
        print(mirror(Path(input('Inventory path: ')),input('Trusted inventory SHA-256: ').strip()))
    elif mode=='notify':
        print(drain(ROOT/'jobs.sqlite'))
    else:
        print(job(mode))

def webpush(subscription,authorize,post):
    """Injected private adapters. One subscription per recipient. Empty wake-up."""
    from urllib.parse import urlsplit
    endpoint=subscription['endpoint']
    u=urlsplit(endpoint)
    require(u.scheme=='https' and u.hostname and not u.username and not u.password
            and not u.fragment,'invalid subscription')
    def send(event):
        headers={'TTL':'300','Content-Length':'0',
                 'Authorization':authorize('https://'+u.netloc)}
        return post(endpoint,headers,b'') in (201,202)
    return send
