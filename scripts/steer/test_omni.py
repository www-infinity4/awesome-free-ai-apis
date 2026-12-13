import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import threading
import omni

class Builder(unittest.TestCase):
    def test_syntax(self):
        r=omni.inspect_file('bad.py',b'x = (',set())
        self.assertIn('line 1',r['issues'][0])
        self.assertTrue(omni.inspect_file('x.json',b'{',set())['issues'])

    def test_binary(self):
        self.assertEqual(omni.inspect_file('x',b'\0',set())['check'],'binary')

    def test_safe_html(self):
        row=omni.inspect_file('<script>alert(1)</script>',b'- [ ] task',set())
        row['git']='abc'
        with patch.object(omni,'index',return_value=[row]):
            c=omni.context('head',omni.DEFAULT,'finish PRIVATE_MARKER')
        jobs=omni.queue(c)
        page=omni.board(c,jobs)
        self.assertNotIn(b'<script>alert',page)
        self.assertNotIn(b'PRIVATE_MARKER',omni.encode(c))
        self.assertEqual(c['note_lines'],[1])
        self.assertEqual(omni.doctor(c,jobs,page)['jobs'],5)
        with self.assertRaises(ValueError): omni.doctor(c,jobs,page+b'x')

    def test_resume(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(omni,'HOME',Path(folder)), patch.object(omni,'git',return_value=b'head'):
            row=omni.inspect_file('x.py',b'pass',set())
            row['git']='abc'
            with patch.object(omni,'index',return_value=[row]) as scan:
                def run(task=omni.DEFAULT): omni.build(task,'',False,{},threading.Event())
                run()
                page=Path(folder)/'index.html'
                saved=page.read_bytes()
                page.write_bytes(b'corrupt')
                run()
                self.assertEqual(page.read_bytes(),saved)
                self.assertEqual(scan.call_count,1)
                run('finish layout')
                self.assertEqual(scan.call_count,2)

    def test_switch(self):
        with patch.object(omni,'index',return_value=[]):
            page=omni.board(omni.context('head',omni.DEFAULT,''),[]).decode()
        for key in ['sMode','eMode','tMode','fileFilter','query','rail']:
            self.assertEqual(page.count('id="'+key+'"'),1)
