import tempfile
import socket
from unittest.mock import patch
import threading
import unittest
from pathlib import Path
from api.local_api import server
from api.client import request
from kernel.journal_v2 import Journal

class ApiTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.db=Path(t.name)/'db'; self.key=Path(t.name)/'auth'; Journal(self.db).initialize(); self.s=None; self.start()
        self.addCleanup(self.stop)
    def start(self):
        self.s=server(self.db,self.key,0); self.thread=threading.Thread(target=self.s.serve_forever,daemon=True); self.thread.start()
    def stop(self):
        if self.s is not None: self.s.shutdown(); self.s.server_close(); self.thread.join(); self.s=None
    def call(self,method,path,body=None,owner=True): return request(method,path,body,self.key if owner else None,self.s.server_port)
    def test_restart_and_guest(self):
        self.assertEqual(self.s.server_address[0],'127.0.0.1'); self.assertEqual(self.call('GET','/health',owner=False)[0],200); self.assertEqual(self.call('GET','/memory/search?q=sample',owner=False)[0],403)
        self.assertEqual(self.call('POST','/journal/append',{'kind':'memory.note','text':'sample memory'})[0],201)
        self.stop(); self.start(); status,body=self.call('GET','/memory/search?q=sample'); self.assertEqual(status,200); self.assertEqual(body['matches'][0]['text'],'sample memory')
    def test_offline_only(self):
        original=socket.create_connection
        def local_only(address,*args,**kwargs):
            if address[0]!='127.0.0.1': raise OSError('external networking disabled')
            return original(address,*args,**kwargs)
        with patch('socket.create_connection',side_effect=local_only):
            self.assertEqual(self.call('POST','/journal/append',{'kind':'memory.note','text':'offline test'})[0],201)
            self.assertEqual(self.call('POST','/chat',{'message':'offline'})[1]['matches'][0]['text'],'offline test')
            self.assertEqual(self.call('POST','/tickets',{'title':'Offline review'})[0],201)
    def test_ticket_and_pairing(self):
        self.assertEqual(self.call('POST','/tickets',{'title':'Review sample'})[0],201); self.assertEqual(len(self.call('GET','/tickets')[1]['tickets']),1); self.assertEqual(self.call('POST','/pairing',{})[0],501)
    def test_reserved_and_rate(self):
        self.assertEqual(self.call('POST','/journal/append',{'kind':'gate.decision','text':'fake'})[0],400)
        for _ in range(10): self.assertEqual(self.call('GET','/health',owner=False)[0],200)
        self.assertEqual(self.call('GET','/health',owner=False)[0],429)
if __name__=='__main__': unittest.main()
