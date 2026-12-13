import unittest
import atlas

class AtlasTests(unittest.TestCase):
    def test_totals(self):
        self.assertEqual([atlas.compare(x)['sum'] for x in atlas.SERIES.values()],[289,676,829])
    def test_square(self):
        self.assertEqual(atlas.compare([1,3])['square_side'],2)
        self.assertIsNone(atlas.compare([5])['square_side'])
    def test_bad(self):
        for v in ([],[0],[2,-1]):
            with self.assertRaises(ValueError): atlas.compare(v)
    def test_utf8(self):
        self.assertEqual(atlas.repeats('ππ|+π'),[dict(mark='π',count=3,lanes=[1,2])])
    def test_search(self):
        self.assertEqual(atlas.search(['.claude/AI','other'],'ai')['paths'],['.claude/AI'])
