import unittest,tempfile,wave
from pathlib import Path
import carts as c
class Checks(unittest.TestCase):
    def test_symbols(self):
        self.assertEqual(c.symbols('¢¢π|π¢|x')['shared'],['¢','π'])
        with self.assertRaises(ValueError): c.symbols('a||b')
    def test_decay(self):
        m=c.model('a')
        self.assertGreater(m['reflective'][5],m['soft'][5])
        self.assertEqual(m['soft'][0],1)
    def test_rings(self):
        m=c.model('<script>')
        self.assertEqual(len(m['layers']),15)
        self.assertEqual(c.page(m).count('r="1.65"'),676)
        self.assertNotIn('<script>',c.page(m))
    def test_wav(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'x.wav'
            with wave.open(str(p),'wb') as w:
                w.setparams((1,2,8000,0,'NONE','NONE'))
                w.writeframes(bytes([0,64])*400)
            self.assertEqual(c.envelope(p),[.5]+[0.]*39)
