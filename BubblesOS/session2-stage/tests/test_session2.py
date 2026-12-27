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
        if hasattr(os,'link'):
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
