import unittest
import work
from unittest.mock import patch

class LocalWork(unittest.TestCase):
    def test_only_installed(self):
        models=[dict(type="chat",name=n,id=n,provider="local-ollama") for n in ["coder","normal"]]
        with patch.object(work,"load",return_value=models):
            self.assertEqual(work.choose("repair",{"normal:latest"})["model"],"normal")
            self.assertEqual(work.choose("repair",{"normal","coder"})["model"],"coder")
            with self.assertRaises(ValueError):
                work.choose("repair",set())

    def test_local_draft(self):
        def fake(path, body=None):
            if path=="/api/tags":
                return {"models":[{"name":"demo"}]}
            self.assertEqual(body["model"],"demo")
            return {"done":True,"response":"proposal"}
        with patch.object(work,"pieces",return_value=[{"path":"a.py"}]), \
             patch.object(work,"load",return_value={"routes":{"repair":[]}}), \
             patch.object(work,"choose",return_value={"model":"demo"}):
            self.assertEqual(work.work("repair","a",True,fake)["draft"],"proposal")
            self.assertNotIn("draft",work.work("repair","a",False,None))

if __name__=="__main__":
    unittest.main()
