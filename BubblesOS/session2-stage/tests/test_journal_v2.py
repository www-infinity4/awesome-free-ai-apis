import json
from contextlib import closing
import sqlite3
import tempfile
import unittest
from pathlib import Path
from kernel.journal_v2 import Journal, JournalError, ZERO, legacy_hash

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.path=Path(self.tmp.name)/'db'; self.j=Journal(self.path)
    def legacy(self):
        row=dict(seq=0,ts='2026-12-14T00:00:00',kind='genesis',payload_json=json.dumps({'format':1}),prev_hash=ZERO)
        with closing(sqlite3.connect(self.path)) as c, c:
            c.execute('CREATE TABLE journal(seq INTEGER PRIMARY KEY,ts TEXT,kind TEXT,payload_json TEXT,prev_hash TEXT,hash TEXT)')
            c.execute('INSERT INTO journal VALUES(?,?,?,?,?,?)',(*row.values(),legacy_hash(row)))
            c.execute('CREATE TABLE kv(key TEXT PRIMARY KEY,value TEXT)'); c.execute("INSERT INTO kv VALUES('existing','retained')")
        return legacy_hash(row)
    def test_genesis(self):
        result=self.j.initialize(); self.assertEqual(result['seq'],0); self.assertEqual(result,self.j.initialize()); self.assertEqual(result,self.j.verify())
    def test_migration(self):
        old=self.legacy(); r=self.j.initialize(); self.assertEqual(r['seq'],1); self.assertEqual(r['legacy_count'],1)
        with self.j.tx() as c:
            self.assertEqual(c.execute('SELECT hash FROM journal WHERE seq=0').fetchone()[0],old)
            self.assertEqual(c.execute('SELECT value FROM kv').fetchone()[0],'retained')
        self.assertEqual(r,self.j.initialize())
    def test_bad_legacy_rolls_back(self):
        self.legacy()
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE journal SET payload_json='{}'")
        with self.assertRaises(JournalError): self.j.initialize()
        with closing(sqlite3.connect(self.path)) as c, c: self.assertEqual(len(c.execute('PRAGMA table_info(journal)').fetchall()),6)
    def test_payload(self):
        self.j.initialize(); self.j.append('note',{'text':'original'})
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE journal SET payload_json='{}' WHERE seq=1")
        with self.assertRaises(JournalError): self.j.verify()
    def test_timestamp(self):
        self.j.initialize()
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE journal SET ts='2000-01-01T00:00:00.000000+00:00'")
        with self.assertRaises(JournalError): self.j.verify()
    def test_legacy_timestamp_sealed(self):
        self.legacy(); self.j.initialize()
        with closing(sqlite3.connect(self.path)) as c, c: c.execute("UPDATE journal SET ts='changed' WHERE seq=0")
        with self.assertRaises(JournalError): self.j.verify()
    def clone(self):
        target=Path(self.tmp.name)/'copy'
        with closing(sqlite3.connect(self.path)) as src, closing(sqlite3.connect(target)) as dst: src.backup(dst)
        return Journal(target)
    def test_sync_after_head(self):
        base=self.j.initialize()['head']; peer=self.clone(); self.j.append('note',{'x':1}); self.j.append('note',{'x':2})
        batch=self.j.export_after(base,1); self.assertTrue(batch['more']); peer.import_after(batch,batch['head']); final=self.j.export_after(batch['head']); peer.import_after(final,self.j.verify()['head']); self.assertEqual(peer.verify(),self.j.verify())
    def test_fork(self):
        base=self.j.initialize()['head']; peer=self.clone(); peer.append('note',{'side':'peer'}); self.j.append('note',{'side':'source'}); batch=self.j.export_after(base)
        before=peer.verify()
        with self.assertRaises(JournalError): peer.import_after(batch,batch['head'])
        self.assertEqual(before,peer.verify())
    def test_truncated_tail(self):
        self.j.initialize(); self.j.append('note',{}); head=self.j.verify()['head']
        with closing(sqlite3.connect(self.path)) as c, c: c.execute('DELETE FROM journal WHERE seq=1')
        with self.assertRaises(JournalError): self.j.verify(head)
    def test_bad_sync_atomic(self):
        base=self.j.initialize()['head']; peer=self.clone(); self.j.append('note',{}); self.j.append('note',{'x':2}); batch=self.j.export_after(base); batch['entries'][1]['payload_json']='{}'
        with self.assertRaises(JournalError): peer.import_after(batch,batch['head'])
        self.assertEqual(peer.verify()['head'],base)
if __name__=='__main__': unittest.main()
