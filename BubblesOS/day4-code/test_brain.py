import unittest,tempfile
from pathlib import Path
from genesis import Journal
from brain import Brain,DEMO
from companion import Companion,Clip

class Check(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.p=Path(t.name)/'test.db'
        self.b=Brain(Journal(self.p),'A',DEMO)
        self.c=Companion(self.p)
    def ask(self,q):return self.b.ask(q)['answer']
    def test_paraphrase(self):self.assertIn('Friday',self.ask('When does Orchid ship?'))
    def test_comparison(self):
        a=self.ask('Compare Orchid and Comet launch dates')
        for x in ('Friday','Monday','Tuesday','[ticket:1#1]'):self.assertIn(x,a)
    def test_ambiguous(self):
        self.ask('Compare Orchid and Comet')
        self.assertIn('Which',self.ask('Who owns it?'))
    def test_follow(self):
        self.ask('Orchid launch')
        self.assertIn('Rae',self.ask('Who owns it?'))
    def test_correction(self):
        self.ask('Orchid launch')
        self.assertIn('Tuesday',self.ask('Actually I meant Comet'))
    def test_miss_recovery(self):
        self.ask('Orchid launch')
        self.assertFalse(self.b.ask('What is its price?')['sources'])
        self.assertIn('Rae',self.ask('Who owns it?'))
    def test_conflict(self):self.assertIn('differ',self.ask('Orchid launch'))
    def test_isolation(self):self.assertNotIn('PRIVATE',self.ask('Orchid launch'))
    def test_reset(self):
        self.ask('Orchid launch')
        self.ask('/reset')
        self.assertIn('Which',self.ask('Who owns it?'))
    def test_no_action(self):self.assertFalse(self.b.ask('delete Orchid now')['sources'])
    def test_model(self):
        self.b.model=lambda x:'A draft'
        self.assertEqual(self.b.ask('Explain gravity')['draft'],'A draft')
    def test_model_down(self):
        def down(x):raise TimeoutError()
        self.b.model=down
        self.assertIn('Friday',self.ask('Orchid launch'))
    def test_history(self):
        seen=[]
        self.b.model=lambda x:seen.append(x) or 'Draft'
        self.ask('Orchid launch')
        self.ask('What else?')
        self.assertIn('Orchid launch',str(seen[-1]))
    def test_notification(self):
        seen=[]
        r=dict(job='1',status='credited',result='private')
        self.assertEqual(self.c.notify(r,lambda x:seen.append(x) or True),'accepted')
        self.assertNotIn('private',str(seen))
        self.assertEqual(Companion(self.p).notify(r,None),'duplicate')
    def test_fallback(self):
        self.assertEqual(self.c.notify(dict(job='2',status='pending'),lambda x:False,lambda x:True),'termux')
    def test_console(self):
        self.assertEqual(self.c.notify(dict(job='3',status='parked'),None,lambda x:False),'console')
    def test_replay(self):
        self.assertEqual(self.c.notify(dict(job='4',status='credited',reason='replay'),None),'ignored')
    def test_change(self):
        for s in ('pending','credited'):
            self.assertEqual(self.c.notify(dict(job='5',status=s),lambda x:True),'accepted')
    def test_record(self):
        c=Clip()
        self.assertFalse(c.start(False,True))
        self.assertFalse(c.start(True,False))
        self.assertTrue(c.start(True,True))
        self.assertTrue(c.indicator)
        self.assertEqual(c.stop(),'discard')
        self.assertFalse(c.indicator)
    def test_keep(self):
        c=Clip()
        c.start(True,True)
        self.assertEqual(c.stop(True),'save')
    def test_loopback(self):
        import http.server,threading,json
        from brain import local_model
        class Fake(http.server.BaseHTTPRequestHandler):
            def do_POST(self):
                self.server.received=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
                self.send_response(200)
                self.end_headers()
                self.wfile.write(b'{"choices":[{"message":{"content":"fixture reply"}}]}')
            def log_message(self,*args):pass
        with http.server.HTTPServer(('127.0.0.1',0),Fake) as srv:
            srv.timeout=4
            t=threading.Thread(target=srv.handle_request)
            t.start()
            self.b.model=local_model(srv.server_port,'fixture')
            self.assertEqual(self.b.ask('Orchid launch')['draft'],'fixture reply')
            t.join()
            self.assertNotIn('PRIVATE',str(srv.received))
    def test_day_three_bridge(self):
        from stage_tools import Stage
        s=Stage.create(self.p.parent/'stage')
        r=s.submit('muse','append_status')
        sent=[]
        self.assertEqual(self.c.notify(r,lambda x:sent.append(x) or True),'accepted')
        self.assertEqual(self.c.notify(s.run(r['job']),lambda x:sent.append(x) or True),'ignored')
        self.assertEqual(len(sent),1)
    def test_offline_failure(self):
        def fail(x):raise OSError()
        self.assertEqual(self.c.notify(dict(job='8',status='read'),fail,lambda x:True),'termux')
    def test_clip_denied(self):
        c=Clip()
        self.assertEqual(c.stop(True),'discard')
        self.assertFalse(c.indicator)
    def test_ask_again(self):
        self.ask('Who owns Comet?')
        self.assertIn('Rae',self.ask('What about Orchid?'))
    def test_unknown_entity(self):
        self.ask('Orchid launch')
        self.assertFalse(self.b.ask('What about Pluto?')['sources'])
    def test_import(self):
        from brain import load_records
        import json
        path=self.p.parent/'records.jsonl'
        path.write_text('\n'.join(json.dumps(r) for r in DEMO))
        self.assertEqual(load_records(path,'A'),DEMO[:-1])
    def test_bad_import(self):
        from brain import load_records
        path=self.p.parent/'records.jsonl'
        path.write_text('["A","wrong"]')
        with self.assertRaises(ValueError):load_records(path,'A')
