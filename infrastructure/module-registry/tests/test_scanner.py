import importlib.util
import json
import tempfile
import unittest
from pathlib import Path
spec = importlib.util.spec_from_file_location("scanner", Path(__file__).parents[1]/"dependency-scanner.py")
scanner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scanner)
class ScannerTests(unittest.TestCase):
    def test_candidate(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"module.manifest.json"
            p.write_text(json.dumps({"module_id":"infinity.game","dependencies":[],"optional_interfaces":["infinity.ledger"]}))
            result = scanner.scan(d)
            self.assertEqual(result["modules"], ["infinity.game"])
            self.assertFalse(result["candidate_edges"][0]["verified"])
    def test_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/"module.manifest.json").write_text("{")
            self.assertEqual(len(scanner.scan(d)["errors"]),1)
if __name__ == "__main__":
    unittest.main()
