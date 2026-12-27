import unittest, tempfile, json, sqlite3, hashlib, secrets, contextlib
from pathlib import Path
from unittest.mock import patch
from rebuild import rebuild, digest
from credits import setup, submit, tag
from operations import job, drain, mirror, webpush, termux

def write(path,obj):
    path.write_text(json.dumps(obj))
    return digest(path)

class Stage(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home=Path(tmp.name)
        self.man=self.home/'manifest.json'
        self.stage=self.home/'stage'
        self.tables=[]
        for i in range(28):
            f=self.home/f't{i}.jsonl'
            write(f,dict(id=i,body='hello',data={'hex':'00ff'}))
            self.tables.append(dict(name=f't{i}',columns=dict(id='INTEGER',body='TEXT',data='BLOB'),
                file=f.name,rows=1,sha256=digest(f),search=['body'] if i==0 else []))
        self.m=dict(database='rogers-consensus',tables=self.tables)
        self.pin=write(self.man,self.m)
        self.dest=self.stage/self.m['database']/self.pin/'snapshot.sqlite'
        self.key=secrets.token_bytes(32)
        self.path=self.home/'a.sqlite'
        setup(self.path,self.key,'a','K',5,['legacy'])
        self.p=dict(event='commit1',seq=6,operation='a',owner='K',actor='U',beneficiary='K',
                    kind='GIT',action='github.commit',amount=1,request='proof1',completed=True)
    def load(self,**kw):
        return rebuild(self.man,self.pin,self.stage,**kw)
    def query(self,sql,path=None):
        with contextlib.closing(sqlite3.connect(path or self.path)) as db:
            with db:
                return db.execute(sql).fetchall()
    def issue(self,**kw):
        p=self.p|kw
        return submit(self.path,self.key,json.dumps(dict(payload=p,signature=tag(self.key,p))))
    def test_brain(self):
        self.assertEqual(self.load()['tables'],28)
        self.load()
        self.assertEqual(self.query("select src,rid from s4_search where s4_search match 'hello'",self.dest),[('t0',1)])
        self.assertEqual(self.query('select hex(data) from t1',self.dest),[('00FF',)])
    def test_resume(self):
        with self.assertRaises(InterruptedError):
            self.load(stop='t10')
        self.assertEqual(self.query('select count(*) from s4_done',self.dest),[(11,)])
        self.load()
    def test_content_drift(self):
        self.load()
        self.query("update t2 set body='changed'",self.dest)
        self.assertRaisesRegex(ValueError,'content drift',self.load)
    def test_manifest(self):
        self.man.write_bytes(b'{}')
        self.assertRaisesRegex(ValueError,'manifest hash',self.load)
    def test_shard(self):
        (self.home/'t20.jsonl').write_text('')
        self.assertRaisesRegex(ValueError,'shard hash',self.load)
    def test_27(self):
        self.tables.pop()
        self.pin=write(self.man,self.m)
        self.assertRaisesRegex(ValueError,'inventory',self.load)
    def test_count(self):
        self.tables[1]['rows']=3
        self.pin=write(self.man,self.m)
        self.assertRaisesRegex(ValueError,'parity',self.load)
        self.assertEqual(self.query('select name from s4_done',self.dest.parent.parent/self.pin/self.dest.name),[('t0',)])
    def test_ledgers(self):
        f=self.home/'source.sqlite'
        self.query('create table bubble_bit_credits(id INTEGER)',f)
        self.query('insert into bubble_bit_credits values(17)',f)
        for kind in ('infinity-ledger','starquest-ledger'):
            t=dict(file=f.name,sha256=digest(f),name='bubble_bit_credits',rows=1,columns=dict(id='INTEGER'))
            self.pin=write(self.man,dict(database=kind,tables=[t]))
            self.load()
            self.assertEqual(self.query('select id from bubble_bit_credits',self.stage/kind/self.pin/'snapshot.sqlite'),[(17,)])
        self.assertEqual(self.query('select * from credits'),[])
    def test_git(self):
        self.assertEqual(self.issue(),'accepted')
        self.assertEqual(self.query('select beneficiary,amount from credits'),[('K',1)])
    def test_wrong_owner(self):
        self.assertEqual(self.issue(beneficiary='U'),'owner_required')
        self.assertEqual(self.query('select reason from audit'),[('owner_required',)])
    def test_bit(self):
        self.assertEqual(self.issue(kind='BIT',action='turn.accepted',beneficiary='U'),'accepted')
    def test_other_operation(self):
        self.assertEqual(self.issue(operation='b'),'foreign_operation')
        self.path=self.home/'b.sqlite'
        setup(self.path,self.key,'b','U',0,[])
        self.assertEqual(self.issue(operation='b',owner='U',beneficiary='U'),'accepted')
        self.assertEqual(self.query('select * from credits',self.home/'a.sqlite'),[])
    def test_replay(self):
        self.issue()
        self.assertEqual(self.issue(),'event_replay')
        self.assertEqual(self.issue(event='other',seq=7),'proof_replay')
        self.assertEqual(self.issue(event='other',request='other'),'proof_replay')
    def test_legacy(self):
        self.assertEqual(self.issue(event='legacy'),'event_replay')
        self.assertEqual(self.issue(seq=5),'outside_epoch')
    def test_proof(self):
        sig=tag(self.key,self.p)
        self.assertEqual(submit(self.path,self.key,json.dumps(dict(payload=self.p|dict(amount=100),signature=sig))),'invalid_proof')
        self.assertEqual(submit(self.path,self.key,b'{'),'malformed')
        self.assertEqual(self.issue(completed=False),'invalid_award')
        self.assertEqual(self.issue(amount=True),'invalid_award')
        self.assertEqual(self.query('select * from credits'),[])
    def test_rollback(self):
        self.query("create trigger fail before insert on notices begin select raise(abort,'full'); end")
        with self.assertRaises(sqlite3.Error):
            self.issue()
        self.assertEqual(self.query('select * from credits'),[])
        self.query('drop trigger fail')
        self.assertEqual(self.issue(),'accepted')
    def test_auto(self):
        for n in ('build','repair','toolbox'):
            self.assertEqual(job(n,self.stage),'complete')
        self.assertEqual(self.query('select count(*) from jobs where notice="queued"',self.stage/'jobs.sqlite'),[(3,)])
    def test_gate(self):
        for n in ('secret','payment','credential'):
            self.assertEqual(job(n,self.stage),'owner_approval_required')
        self.assertEqual(job('build anything',self.stage),'unsupported')
        self.assertFalse(self.stage.exists())
    def test_fallback(self):
        self.issue()
        self.assertEqual(drain(self.path,lambda e:1/0,lambda e:False,True),'queued')
        self.assertEqual(drain(self.path,None,lambda e:True,True),'local_accepted')
        self.assertEqual(drain(self.path,wallet=True),'empty')
    def test_push(self):
        posted=[]
        def post(url,headers,data):
            posted.append((headers['TTL'],data))
            return 201
        send=webpush({'endpoint':'https://example.invalid/'},lambda audience:None,post)
        job('build',self.stage)
        self.assertEqual(drain(self.stage/'jobs.sqlite',send),'push_accepted')
        self.assertEqual(posted,[('300',b'')])
    def test_local_missing(self):
        with patch('operations.shutil.which',return_value=None):
            self.assertFalse(termux('evt'))
    def inventory(self):
        def group(name):
            d=self.home/name
            d.mkdir(parents=True)
            f=d/'index.js'
            f.write_text('/* staging */')
            return {f.name:digest(f)}
        return dict(reviewed=True,site=group('site'),
                    workers=[dict(name=str(i),files=group('workers/'+str(i))) for i in range(85)])
    def test_copy(self):
        m=self.inventory()
        out=mirror(self.man,write(self.man,m),self.stage)
        self.assertEqual(len(list(out.rglob('*.js'))),86)
    def test_worker_missing(self):
        m=self.inventory()
        m['workers'].pop()
        self.assertRaises(ValueError,mirror,self.man,write(self.man,m),self.stage)
    def test_worker_hash(self):
        m=self.inventory()
        (self.home/'workers/84/index.js').write_text('drift')
        self.assertRaises(ValueError,mirror,self.man,write(self.man,m),self.stage)
        self.assertEqual(list((self.stage/'mirror').iterdir()),[])
    def test_history(self):
        from baseline import reconcile
        sources={}
        for kind in ('infinity-ledger','starquest-ledger'):
            f=self.home/'history.jsonl'
            h=write(f,{'event':kind})
            t=dict(file=f.name,sha256=h,name='history',rows=1,columns=dict(event='TEXT'))
            self.pin=write(self.man,dict(database=kind,tables=[t]))
            sources[kind]=dict(manifest=self.pin,snapshot=self.load()['snapshot'],history=dict(history='event'))
        plan=dict(sources=sources,reviewed=True,operation='c',owner='K',floor=5)
        base=reconcile(plan,self.stage)
        self.path=self.home/'c.sqlite'
        setup(self.path,self.key,'c','K',5,base['prior'])
        for k in sources:
            self.assertEqual(self.issue(operation='c',event=k),'event_replay')
        sources.pop('starquest-ledger')
        self.assertRaises(ValueError,reconcile,plan,self.stage)
