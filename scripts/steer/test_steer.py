import unittest
import steer as s
import json
class Routing(unittest.TestCase):
    def test_roles(self):
        for task,role in [('my preferences','avatar'),('finish','complete'),('layout','pretty'),('fix blurry preview image','looks'),('consent','good'),('python','tech'),('verify','doctor')]:
            self.assertEqual(s.route(task)['lead'],role)
    def test_unknown(self):
        self.assertEqual(s.route('P.y C 98')['status'],'clarify')
    def test_tie(self):
        r=s.route('finish layout')
        self.assertIsNone(r['lead'])
        self.assertEqual(r['status'],'tie')
    def test_repeat(self):
        self.assertEqual(s.route('finish finish finish'),s.route('finish'))
    def test_boundary(self):
        self.assertEqual(s.route('incomplete goodness contest')['ranking'],[])
    def test_phrase(self):
        self.assertEqual(s.route('complete me')['ranking'][0]['score'],5)
    def test_override(self):
        self.assertEqual(s.route('old chats finish',{'complete':1.5})['lead'],'complete')
    def test_skip(self):
        self.assertEqual(s.route('old chats finish',skip=['avatar'])['lead'],'complete')
    def test_sequence(self):
        r=s.route('verify consent finish unfinished layout old chats')
        self.assertEqual(r['lead'],'complete')
        self.assertEqual([i['cart'] for i in r['plan']],['good','avatar','complete','pretty','doctor'])
        self.assertFalse(r['automatic_execution'])
    def test_invalid(self):
        for v in [0,-1,4,float('nan'),float('inf')]:
            with self.assertRaises(ValueError): s.route('finish',{'complete':v})
    def test_examples(self):
        d=json.loads((s.ROOT/'models.example.json').read_text())
        self.assertEqual(s.models('avatar',d)[0]['model'],'fictional-A')
        self.assertEqual(s.models('complete',d)[0]['model'],'fictional-B')
        self.assertEqual(s.models('good',d),[])
    def test_cap(self):
        self.assertEqual(s.route('avatar remember history old chats')['ranking'][0]['score'],12)

class PasteTests(unittest.TestCase):
    def read(self,*lines):
        from unittest.mock import patch
        with patch('builtins.input',side_effect=lines):
            return s.read_task()
    def test_split_command(self):
        request='Recover my old chats and finish the unfinished layout then verify'
        task=self.read('python scripts/steer/steer.py \\','"'+request+'"')
        self.assertEqual(task,request)
        result=s.route(task)
        self.assertEqual(result['lead'],'complete')
        self.assertEqual([x['cart'] for x in result['plan']],['avatar','complete','pretty','doctor'])
    def test_single(self):
        self.assertEqual(self.read('python3 scripts/steer/steer.py "finish"'),'finish')
    def test_literal(self):
        self.assertEqual(self.read('python scripts need tests'), 'python scripts need tests')
    def test_bare(self):
        self.assertEqual(self.read('python steer.py','finish'), 'finish')
