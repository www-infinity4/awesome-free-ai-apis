import unittest, tempfile, sqlite3
from pathlib import Path
from unittest.mock import patch
from stage_tools import Stage, OWNER

class Gate(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'lab'
        self.s=Stage.create(self.path)
        self.base=self.s.head()
    def submit(self,op='append_status',actor='muse'):
        return self.s.submit(actor,op)
    def test_auto(self):
        r=self.submit()
        self.assertEqual(r['status'],'credited')
        self.assertEqual(self.s.git('rev-parse','HEAD^'),self.base)
        self.assertIn(r['job'],self.s.git('show','HEAD:status.txt'))
    def test_read(self):
        r=self.submit('read_status')
        self.assertEqual(r['result'],'Staging ready')
        self.assertEqual(self.s.head(),self.base)
        self.assertEqual(self.s.wallet(),[])
        self.assertEqual(r['reason'],'read_only')
    def test_park(self):
        for op in ['secret','payment','credential','rotate_token','pay_invoice','append_status; payment','unknown','APPEND_STATUS']:
            r=self.submit(op)
            self.assertEqual(r['status'],'parked')
            self.assertEqual(self.s.run(r['job'])['status'],'parked')
        self.assertEqual(self.s.head(),self.base)
        self.assertFalse(self.s.wallet())
    def test_actor(self):
        self.assertEqual(self.submit(actor='visitor')['reason'],'unauthorized_actor')
        self.assertEqual(self.s.head(),self.base)
    def test_owner_also_parked(self):
        self.assertEqual(self.submit('payment',OWNER)['reason'],'owner_review')
    def test_owner_credits(self):
        self.submit()
        self.assertEqual(self.s.wallet(),[('BIT','muse',1),('GIT',OWNER,1)])
    def test_kris_actor(self):
        self.submit(actor=OWNER)
        self.assertEqual(self.s.wallet(),[('BIT',OWNER,1),('GIT',OWNER,1)])
    def test_replay(self):
        r=self.submit()
        self.assertEqual(self.s.run(r['job'])['reason'],'replay')
        self.assertEqual(self.s.head(),r['sha'])
        self.assertEqual(len(self.s.wallet()),2)
    def test_prior(self):
        self.assertEqual(self.s.issue('fake',self.base),'prior_baseline')
        self.assertFalse(self.s.wallet())
    def test_forged(self):
        self.assertEqual(self.s.issue('fake','1'*40),'unverified_commit')
        self.assertFalse(self.s.wallet())
    def test_stale(self):
        job=self.s.ticket('muse','append_status')
        self.submit()
        self.assertEqual(self.s.run(job)['reason'],'source_changed')
        self.assertEqual(len(self.s.wallet()),2)
    def test_pink(self):
        with patch.object(self.s,'check',return_value=False):
            self.assertEqual(self.submit()['reason'],'pink_failed')
        self.assertEqual(self.s.head(),self.base)
        self.assertFalse(self.s.wallet())
    def test_purple(self):
        with patch.object(self.s,'review',return_value=False):
            self.assertEqual(self.submit()['reason'],'purple_failed')
        self.assertEqual(self.s.head(),self.base)
        self.assertFalse(self.s.wallet())
    def test_restart(self):
        r=self.submit()
        reopened=Stage(self.path)
        self.assertEqual(reopened.run(r['job'])['reason'],'replay')
        self.assertEqual(reopened.wallet(),self.s.wallet())
    def test_atomic(self):
        with sqlite3.connect(self.s.db) as db:
            db.execute("CREATE TRIGGER refuse BEFORE INSERT ON credits WHEN NEW.kind='GIT' BEGIN SELECT RAISE(ABORT,'hold'); END")
        r=self.submit()
        self.assertEqual(r['reason'],'wallet_write_failed')
        self.assertFalse(self.s.wallet())
        with sqlite3.connect(self.s.db) as db: db.execute('DROP TRIGGER refuse')
        self.assertEqual(Stage(self.path).run(r['job'])['status'],'credited')
        self.assertEqual(self.s.head(),r['sha'])
        self.assertEqual(len(self.s.wallet()),2)
    def test_redaction(self):
        r=self.submit('credential private-sample')
        self.assertNotIn('private-sample',str(r))
        self.assertNotIn(b'private-sample',self.s.db.read_bytes())
    def test_existing(self):
        with self.assertRaises(FileExistsError): Stage.create(self.path)
    def test_multiple(self):
        self.submit()
        self.submit()
        self.assertEqual(self.s.wallet(),[('BIT','muse',2),('GIT',OWNER,2)])
    def test_crash_after_ref(self):
        job=self.s.ticket('muse','append_status')
        old=self.s.set_state
        def crash(db,key,status,*args,**kwargs):
            if status=='pending': raise InterruptedError
            return old(db,key,status,*args,**kwargs)
        with patch.object(self.s,'set_state',side_effect=crash):
            with self.assertRaises(InterruptedError): self.s.run(job)
        self.assertFalse(self.s.wallet())
        newhead=self.s.head()
        self.assertNotEqual(self.base,newhead)
        self.assertEqual(Stage(self.path).run(job)['status'],'credited')
        self.assertEqual(self.s.head(),newhead)
    def test_concurrent_run(self):
        from concurrent.futures import ThreadPoolExecutor
        job=self.s.ticket('muse','append_status')
        with ThreadPoolExecutor(2) as pool:
            results=list(pool.map(self.s.run,[job,job]))
        self.assertEqual(sorted(r['reason'] for r in results),['','replay'])
        self.assertEqual(self.s.git('rev-list','--count','HEAD'),'2')
        self.assertEqual(self.s.wallet(),[('BIT','muse',1),('GIT',OWNER,1)])
    def test_lost_commit(self):
        with patch.object(self.s,'issue',return_value='paused'):
            r=self.submit()
        self.s.git('update-ref','refs/heads/staging',self.base,r['sha'])
        self.assertEqual(self.s.run(r['job'])['reason'],'verification_failed')
        self.assertFalse(self.s.wallet())
    def test_wrong_ticket(self):
        r=self.submit()
        other=self.s.ticket('muse','append_status')
        self.assertEqual(self.s.issue(other,r['sha']),'unverified_commit')
    def test_offline(self):
        self.assertEqual(self.s.git('remote'),'')
        self.assertEqual(self.s.git('symbolic-ref','HEAD'),'refs/heads/staging')
    def test_gate_order(self):
        job=self.submit()['job']
        with self.s.tx() as db:
            events=[r[0] for r in db.execute('SELECT event FROM events WHERE job=? ORDER BY seq',(job,))]
        self.assertEqual(events,['queued','blue_source_read','green_candidate','pink_pass',
            'purple_pass','prepared','pending','black_commit_verified','credited'])
    def test_no_text_route(self):
        for op in ['append_status secret','read_status credential','read_status\n','payment','']:
            self.assertEqual(self.submit(op)['reason'],'owner_review')
    def test_silent_drop(self):
        with sqlite3.connect(self.s.db) as db:
            db.execute("CREATE TRIGGER skip BEFORE INSERT ON credits WHEN NEW.kind='GIT' BEGIN SELECT RAISE(IGNORE); END")
        self.assertEqual(self.submit()['reason'],'wallet_write_failed')
        self.assertFalse(self.s.wallet())
    def test_wrong_recipient(self):
        with sqlite3.connect(self.s.db) as db:
            db.execute("CREATE TRIGGER wrong AFTER INSERT ON credits WHEN NEW.kind='GIT' BEGIN UPDATE credits SET recipient='muse' WHERE kind='GIT'; END")
        self.assertEqual(self.submit()['reason'],'wallet_write_failed')
        self.assertFalse(self.s.wallet())
