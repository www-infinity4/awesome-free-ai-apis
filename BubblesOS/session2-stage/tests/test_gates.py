import tempfile
import unittest
from pathlib import Path
from kernel.journal_v2 import Journal, parse
from kernel.gates import Principal, authorize, require

class GateTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.j=Journal(Path(t.name)/'db'); self.j.initialize()
    def test_black_denied(self):
        for gate,action in [('purple','import.memory'),('orange','export.memory'),('black','import.memory')]:
            self.assertFalse(authorize(self.j,Principal('black'),gate,action,approved=True))
        with self.j.tx() as c: self.assertEqual(len([r for r in self.j.rows(c) if r['kind']=='gate.decision' and not parse(r['payload_json'])['allowed']]),3)
    def test_pink_cannot_mutate(self):
        for role in ('owner','auditor'):
            self.assertFalse(authorize(self.j,Principal(role),'pink','journal.append'))
        self.assertFalse(authorize(self.j,Principal('auditor'),'green','journal.append'))
        self.assertTrue(authorize(self.j,Principal('auditor'),'pink','audit.read'))
    def test_approval_and_default(self):
        self.assertFalse(authorize(self.j,Principal('owner'),'purple','import.memory'))
        self.assertTrue(authorize(self.j,Principal('owner'),'purple','import.memory',approved=True))
        self.assertFalse(authorize(self.j,Principal('owner'),'green','unlisted'))
        with self.assertRaises(PermissionError): require(self.j,Principal('guest'),'pink','memory.search')
if __name__=='__main__': unittest.main()
