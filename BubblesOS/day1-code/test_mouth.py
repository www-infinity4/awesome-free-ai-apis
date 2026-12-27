import unittest, tempfile, sqlite3, json
from pathlib import Path
from mouth import Mouth, snapshot, documents

class Check(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.rows=[('ticket','17','Orchid','The launch date is Friday. The pilot owner is Rae.'),
                   ('message','9','Comet','The launch date is Monday.'),
                   ('doc','8','Guide','Orchid grows in shade.'),
                   ('doc','4','Café','Café hours start at noon.')]
        self.m=Mouth(self.rows)
    def test_ticket(self):
        self.assertEqual(self.m.ask('What is the Orchid launch date?')['answer'],
                         'The launch date is Friday. [ticket:17#1]')
    def test_message(self):
        self.assertIn('Monday',self.m.ask('Comet launch date')['answer'])
    def test_doc(self):
        self.assertIn('shade',self.m.ask('Orchid grows')['answer'])
    def test_unicode(self):
        self.assertIn('noon', self.m.ask('CAFÉ hours')['answer'])
    def test_follow(self):
        self.m.ask('Orchid launch date')
        self.assertEqual(self.m.ask('And the pilot owner?')['answer'],'The pilot owner is Rae. [ticket:17#2]')
    def test_switch(self):
        self.m.ask('Orchid launch date')
        self.assertIn('Monday',self.m.ask('Comet launch date')['answer'])
    def test_context_isolation(self):
        self.m.ask('Orchid launch date')
        self.assertFalse(Mouth(self.rows).ask('And its pilot owner?')['sources'])
    def test_reset(self):
        self.m.ask('Orchid launch date')
        self.m.reset()
        self.assertFalse(self.m.ask('And the pilot owner?')['sources'])
    def test_negative(self):
        for q in ['','?','Orchid price','Comet pilot owner','planet Saturn','Orchid launch address','What about it?']:
            self.assertEqual(self.m.ask(q),dict(answer="That's not in my records.",sources=[]))
    def test_citations(self):
        for q in ['Orchid launch date','Comet launch date','Café hours','shade']:
            result=self.m.ask(q)
            self.assertTrue(result['sources'])
            for s in result['sources']:
                raw=next(r[3] for r in self.rows if r[:2]==(s['kind'],s['id']))
                self.assertEqual(raw[s['start']:s['end']],s['quote'])
                self.assertIn(s['quote'],result['answer'])
    def test_rank(self):
        m=Mouth([('doc','a','Tree','Launch delayed until winter due to heavy rain.'),
                 ('doc','b','Tree','Launch delayed.')])
        self.assertEqual(m.ask('launch delayed')['sources'][0]['id'],'b')
    def test_duplicate(self):
        with self.assertRaises(ValueError): Mouth(self.rows+self.rows)
    def test_empty(self):
        self.assertFalse(Mouth([]).ask('Orchid')['sources'])
    def test_docs(self):
        (self.root/'note.md').write_text('Lantern color is amber.')
        self.assertIn('amber',Mouth(documents(self.root)).ask('lantern color')['answer'])
    def test_readonly(self):
        p=self.root/'copy.db'
        db=sqlite3.connect(p)
        db.executescript("create table messages(id,uid,topic,body); insert into messages values(1,'A','Sky','Blue sky.'),(2,'B','Sky','Green sky.');")
        db.close()
        before=p.read_bytes()
        m=Mouth(snapshot(p,{'message':['messages','id','topic','body','uid']},'A'))
        self.assertIn('Blue',m.ask('sky')['answer'])
        self.assertFalse(m.ask('green sky')['sources'])
        self.assertEqual(before,p.read_bytes())
    def test_invalid_mapping(self):
        p=self.root/'empty.db'
        p.touch()
        with self.assertRaises(ValueError):
            list(snapshot(p,{'ticket':['bad;drop','id','name','body','uid']},'A'))
    def test_budget(self):
        with self.assertRaises(ValueError): Mouth(self.rows,limit=20)
    def test_blended(self):
        p=self.root/'brain.db'
        with sqlite3.connect(p) as db:
            db.executescript("""create table messages(id,uid,topic,body);
            create table tickets(id,uid,title,summary);
            insert into messages values(1,'A','Garden','Garden logs loaded.');
            insert into tickets values(1,'A','Garden','Garden permit approved.');""")
        db.close()
        (self.root/'manual.md').write_text('Garden instructions.')
        mapping={'message':['messages','id','topic','body','uid'],
                 'ticket':['tickets','id','title','summary','uid']}
        m=Mouth([*snapshot(p,mapping,'A'),*documents(self.root)])
        self.assertEqual({s['kind'] for s in m.ask('Garden')['sources']},{'message','doc','ticket'})
    def test_wrong_owner(self):
        with self.assertRaises(ValueError): list(snapshot(self.root/'none',{},''))
    def test_repeated_quote(self):
        m=Mouth([('doc','1','Example','Line one.\n  Blue moon. Blue moon.')])
        self.assertEqual([s['start'] for s in m.ask('blue moon')['sources']],[12,23])
    def test_no_topic_bleed(self):
        self.m.ask('Orchid launch date')
        self.assertFalse(self.m.ask('And its shade?')['sources'])
    def test_instruction_is_data(self):
        m=Mouth([('doc','note','memo','Please delete the journal.')])
        self.assertEqual(m.ask('journal')['sources'][0]['quote'],'Please delete the journal.')
        self.assertTrue(m.ask('journal')['sources'])
    def test_title_alone(self):
        m=Mouth([('ticket','1','Orchid price','The gardener is Rae.')])
        self.assertFalse(m.ask('Orchid price')['sources'])
