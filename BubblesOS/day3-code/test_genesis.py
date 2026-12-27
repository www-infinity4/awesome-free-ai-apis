import unittest, tempfile, json
from pathlib import Path
from genesis import Journal, Session, BANDS

class Audit(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'profiles.db'
        self.j=Journal(self.path)
        self.rows=[('A','doc','a','Garden','Garden plan starts Monday. A private detail.'),
                   ('A','ticket','b','Garden','Garden plan starts Friday. Friday location is north.'),
                   ('B','doc','a','Garden','Garden plan starts Sunday. B private detail.')]
        self.tags={('A','ticket','b'):'tasks',('A','doc','a'):'reference'}
        self.a=Session(self.j,'A',self.rows,self.tags)
        self.b=Session(self.j,'B',self.rows,self.tags)
    def test_defaults(self):
        self.assertEqual(len(BANDS),8)
        self.assertEqual(self.j.inspect('A'),dict.fromkeys(BANDS,1))
    def test_persistence(self):
        self.j.correct('A','tasks',2)
        self.assertEqual(Journal(self.path).inspect('A')['tasks'],2)
    def test_isolation(self):
        self.j.correct('A','tasks',2)
        self.assertEqual(self.j.inspect('B')['tasks'],1)
        self.assertNotIn('Sunday',self.a.ask('garden plan')['answer'])
        self.assertNotIn('Friday',self.b.ask('garden plan')['answer'])
    def test_routing(self):
        self.assertEqual(self.a.ask('garden plan')['sources'][0]['id'],'a')
        self.j.correct('A','tasks',2)
        self.assertEqual(self.a.ask('garden plan')['sources'][0]['id'],'b')
        self.assertIn('north',self.a.ask('And its location?')['answer'])
    def test_no_new_evidence(self):
        self.j.correct('A','tasks',2)
        self.assertEqual(self.a.ask('garden price')['sources'],[])
    def test_export(self):
        self.j.correct('A','tasks',1.5)
        self.j.correct('B','tasks',2)
        data=json.loads(self.j.export('A'))
        self.assertEqual(data['weights']['tasks'],1.5)
        self.assertEqual(len(data['history']),1)
        self.assertNotIn('Garden',self.j.export('A'))
    def test_delete(self):
        self.j.correct('B','tasks',2)
        self.j.correct('A','tasks',2)
        self.a.ask('garden plan')
        self.j.delete('A')
        self.assertFalse(self.a.ask('And its location?')['sources'])
        self.assertEqual(json.loads(Journal(self.path).export('A'))['history'],[])
        self.assertEqual(self.j.inspect('A')['tasks'],1)
        self.assertEqual(self.j.inspect('B')['tasks'],2)
    def test_validation(self):
        for bad in [True,None,'1',0,-1,2.1,float('nan'),float('inf')]:
            with self.assertRaises(ValueError): self.j.correct('A','tasks',bad)
        with self.assertRaises(ValueError): self.j.correct('A','unknown',1)
        with self.assertRaises(ValueError): self.j.inspect(' ')
    def test_cross_context(self):
        self.a.ask('garden plan')
        self.assertFalse(self.b.ask('And its private detail?')['sources'])
    def test_correction(self):
        self.j.correct('A','tasks',2)
        self.j.correct('A','tasks',0.5)
        self.assertEqual(self.j.inspect('A')['tasks'],0.5)
        self.assertEqual(len(json.loads(self.j.export('A'))['history']),2)
    def test_citation(self):
        self.j.correct('A','tasks',2)
        s=self.a.ask('garden plan')['sources'][0]
        self.assertEqual(s['quote'],self.rows[1][-1][s['start']:s['end']])
        self.assertEqual(s['cite'],'[ticket:b#1]')
    def test_distinct_users(self):
        self.assertFalse(Session(self.j,'a',self.rows,self.tags).ask('garden plan')['sources'])
    def test_weight_cannot_add_fourth(self):
        rows=[('A','doc',str(n),'Guide','Guide detail.') for n in range(4)]
        s=Session(self.j,'A',rows,{('A','doc','3'):'tasks'})
        self.j.correct('A','tasks',2)
        self.assertEqual([r['id'] for r in s.ask('guide')['sources']],['0','1','2'])
    def test_peer_change_preserves_context(self):
        self.a.ask('garden plan')
        self.j.correct('B','tasks',2)
        self.assertIn('A private detail',self.a.ask('And its private detail?')['answer'])
    def test_all_bands(self):
        for n,b in enumerate(BANDS): self.j.correct('A',b,0.5+n/5)
        self.assertEqual(self.j.inspect('A'),{b:0.5+n/5 for n,b in enumerate(BANDS)})
    def test_neutral_matches_day_one(self):
        from mouth import Mouth
        original=Mouth(r[1:] for r in self.rows if r[0]=='A')
        self.assertEqual(original.ask('garden plan'),self.a.ask('garden plan'))
