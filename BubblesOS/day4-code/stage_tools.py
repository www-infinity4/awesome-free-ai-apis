"""Private disposable lab. Never point this at a production repository or wallet."""
from contextlib import closing, contextmanager
from pathlib import Path
import os, subprocess, sqlite3, uuid, json, tempfile

OWNER='www-infinity4'
ACTORS=(OWNER,'muse')
ALLOWED=('read_status','append_status')
REF='refs/heads/staging'

class Stage:
    def __init__(self,path):
        self.root=Path(path).resolve()
        self.repo=self.root/'sandbox.git'
        self.db=self.root/'staging.sqlite'
        if not self.db.is_file() or not self.repo.is_dir():
            raise ValueError('missing staging lab')

    @classmethod
    def create(cls,path):
        root=Path(path)
        root.mkdir(mode=0o700)
        (root/'sandbox.git').mkdir()
        (root/'staging.sqlite').touch(mode=0o600)
        s=cls(root)
        s.git('init','--bare','--template=','-q')
        s.git('symbolic-ref','HEAD',REF)
        base=s.candidate('Staging ready',None,'baseline')
        s.git('update-ref',REF,base,'0'*len(base))
        with s.tx() as db:
            db.execute('CREATE TABLE config(base TEXT NOT NULL)')
            db.execute('INSERT INTO config VALUES(?)',(base,))
            db.execute("""CREATE TABLE jobs(job TEXT PRIMARY KEY,actor TEXT,op TEXT,
                parent TEXT,status TEXT,reason TEXT,sha TEXT,result TEXT)""")
            db.execute("""CREATE TABLE credits(job TEXT,sha TEXT,kind TEXT,recipient TEXT,
                units INTEGER CHECK(units=1), PRIMARY KEY(sha,kind), UNIQUE(job,kind))""")
            db.execute("""CREATE TABLE events(seq INTEGER PRIMARY KEY,job TEXT,
                event TEXT,stamp TEXT DEFAULT CURRENT_TIMESTAMP)""")
        return s

    @contextmanager
    def tx(self):
        with closing(sqlite3.connect(self.db,timeout=10)) as db, db:
            db.row_factory=sqlite3.Row
            db.execute('BEGIN IMMEDIATE')
            yield db

    def git(self,*args,data=None):
        env={k:v for k,v in os.environ.items() if not k.startswith('GIT_')}
        env.update(GIT_CONFIG_NOSYSTEM='1',GIT_CONFIG_GLOBAL=os.devnull,
                   GIT_TERMINAL_PROMPT='0',GIT_NO_REPLACE_OBJECTS='1')
        return subprocess.run(['git','-c','user.name=Bubbles Lab',
            '-c','user.email=lab@example.invalid','-c','core.hooksPath=/dev/null',*args],
            cwd=self.repo,env=env,text=True,input=data,capture_output=True,
            timeout=15,check=True).stdout.rstrip('\n')

    def head(self):
        return self.git('rev-parse',REF)

    def candidate(self,text,parent,job):
        blob=self.git('hash-object','-w','--stdin',data=text+'\n')
        tree=self.git('mktree',data=f'100644 blob {blob}\tstatus.txt\n')
        args=['-p',parent] if parent else []
        return self.git('commit-tree',tree,*args,'-m','Stage '+job)

    def event(self,db,job,name):
        db.execute('INSERT INTO events(job,event) VALUES(?,?)',(job,name))

    def ticket(self,actor,op):
        job=uuid.uuid4().hex
        reason=('unauthorized_actor' if actor not in ACTORS else
                'owner_review' if op not in ALLOWED else '')
        with self.tx() as db:
            db.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?)',
                (job,actor if actor in ACTORS else 'unknown',op if op in ALLOWED else 'restricted',
                 self.head(),'parked' if reason else 'queued',reason,'',''))
            self.event(db,job,reason or 'queued')
        return job

    def submit(self,actor,op):
        return self.run(self.ticket(actor,op))

    def row(self,db,job):
        row=db.execute('SELECT * FROM jobs WHERE job=?',(job,)).fetchone()
        if not row: raise KeyError('unknown job')
        return dict(row)

    def set_state(self,db,job,status,reason='',sha='',result=''):
        db.execute('UPDATE jobs SET status=?,reason=?,sha=?,result=? WHERE job=?',
                   (status,reason,sha,result,job))
        self.event(db,job,reason or status)
        return self.row(db,job)

    def check(self,r,sha):
        parent=r['parent']
        before=self.git('show',parent+':status.txt')
        return (self.git('rev-parse',sha+'^')==parent and
                self.git('ls-tree','--name-only',sha)=='status.txt' and
                self.git('show',sha+':status.txt')==before+'\nVerified job '+r['job'])

    def review(self,r,sha):
        return (r['actor'] in ACTORS and r['op']=='append_status' and
                self.git('log','-1','--format=%s',sha)=='Stage '+r['job'] and
                self.git('diff','--name-only',r['parent'],sha)=='status.txt')

    def run(self,job):
        with self.tx() as db:
            r=self.row(db,job)
            if r['status']=='credited':
                self.event(db,job,'replay')
                return dict(r,reason='replay')
            if r['status'] not in ('queued','prepared','pending'): return r
            if r['actor'] not in ACTORS or r['op'] not in ALLOWED:
                return self.set_state(db,job,'parked','owner_review')
            if r['status']=='queued':
                if self.head()!=r['parent']:
                    return self.set_state(db,job,'blocked','source_changed')
                text=self.git('show',r['parent']+':status.txt')
                self.event(db,job,'blue_source_read')
                if r['op']=='read_status':
                    return self.set_state(db,job,'read','read_only',result=text)
                sha=self.candidate(text+'\nVerified job '+job,r['parent'],job)
                self.event(db,job,'green_candidate')
                if not self.check(r,sha):
                    return self.set_state(db,job,'blocked','pink_failed')
                self.event(db,job,'pink_pass')
                if not self.review(r,sha):
                    return self.set_state(db,job,'blocked','purple_failed')
                self.event(db,job,'purple_pass')
                self.set_state(db,job,'prepared',sha=sha)
        # Persist the exact candidate before moving the branch, for crash recovery.
        with self.tx() as db:
            r=self.row(db,job)
            sha=r['sha']
            if r['status']=='prepared':
                if self.head()==r['parent']:
                    self.git('update-ref',REF,sha,r['parent'])
                if self.head()!=sha:
                    return self.set_state(db,job,'blocked','source_changed',sha)
                self.set_state(db,job,'pending',sha=sha)
        reason=self.issue(job,sha)
        with self.tx() as db:
            return dict(self.row(db,job),reason=reason)

    def issue(self,job,sha):
        with self.tx() as db:
            base=db.execute('SELECT base FROM config').fetchone()[0]
            if sha==base: return 'prior_baseline'
            try: r=self.row(db,job)
            except KeyError: return 'unverified_commit'
            if not sha or r['sha']!=sha: return 'unverified_commit'
            if r['status']=='credited': return 'replay'
            if r['status']!='pending': return 'not_ready'
            history=self.git('rev-list','--first-parent',REF).splitlines()
            if (base not in history or sha not in history[:history.index(base)]
                    or not self.check(r,sha) or not self.review(r,sha)):
                self.set_state(db,job,'blocked','verification_failed',sha)
                return 'verification_failed'
            self.event(db,job,'black_commit_verified')
            db.execute('SAVEPOINT pair')
            try:
                for kind,target in [('BIT',r['actor']),('GIT',OWNER)]:
                    db.execute('INSERT INTO credits VALUES(?,?,?,?,1)',(job,sha,kind,target))
                landed=[tuple(x) for x in db.execute(
                    'SELECT sha,kind,recipient,units FROM credits WHERE job=? ORDER BY kind',(job,))]
                if landed!=[(sha,'BIT',r['actor'],1),(sha,'GIT',OWNER,1)]:
                    raise sqlite3.IntegrityError('incomplete pair')
            except sqlite3.DatabaseError:
                db.execute('ROLLBACK TO pair')
                self.set_state(db,job,'pending','wallet_write_failed',sha)
                return 'wallet_write_failed'
            self.set_state(db,job,'credited',sha=sha)
            return ''

    def wallet(self):
        with self.tx() as db:
            return [tuple(x) for x in db.execute(
                'SELECT kind,recipient,sum(units) FROM credits GROUP BY kind,recipient ORDER BY 1,2')]

if __name__=='__main__':
    lab=Path(tempfile.mkdtemp(prefix='pilot-',dir='.'))/'lab'
    s=Stage.create(lab)
    print('STAGING ONLY',lab)
    print('Read',s.submit('muse','read_status')['result'])
    print('Park',s.submit('muse','payment')['reason'])
    r=s.submit('muse','append_status')
    print(json.dumps(r))
    print('Replay',s.run(r['job'])['reason'])
    print('Wallet',s.wallet())
    with s.tx() as db:
        print('Events',[x[0] for x in db.execute(
            'SELECT event FROM events WHERE job=? ORDER BY seq',(r['job'],))])
