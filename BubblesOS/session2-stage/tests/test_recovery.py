import tempfile
import unittest
from pathlib import Path
from kernel.journal_v2 import Journal
from kernel.backup import copy_verified
from kernel.transfer import transfer
from kernel.inspect_memory import inspect

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.root=Path(t.name); self.db=self.root/'original'; self.j=Journal(self.db); self.j.initialize()
    def test_restore(self):
        self.j.append('memory.note',{'text':'restore test'}); head=self.j.verify(); dest=self.root/'backup'; copy_verified(self.db,dest); restored=self.root/'restored'; copy_verified(dest,restored); self.assertEqual(Journal(restored).verify(),head)
        with self.assertRaises(ValueError): copy_verified(self.db,dest)
    def test_gated_transfer(self):
        peer=self.root/'peer'; base=copy_verified(self.db,peer)['head']; self.j.append('memory.note',{'text':'sync test'}); head=self.j.verify()['head']; audit=self.root/'audit'; batch=self.root/'batch'
        with self.assertRaises(PermissionError): transfer(self.db,audit,'export',batch,base,False)
        self.assertFalse(batch.exists()); transfer(self.db,audit,'export',batch,base,True)
        transfer(peer,audit,'import',batch,head,True); self.assertEqual(Journal(peer).verify()['head'],head)
    def test_inspection(self):
        p=self.root/'Bubbles-Memory-Index'; p.mkdir(); (p/'note.md').write_text('fixture'); (p/'local-auth').write_text('excluded'); (p/'link.md').symlink_to(p/'note.md'); rows=list(inspect(self.root)); self.assertEqual(len([r for r in rows if r['state']=='hashed']),1); self.assertTrue(any(r['state']=='missing_or_symlink' for r in rows))
if __name__=='__main__': unittest.main()
