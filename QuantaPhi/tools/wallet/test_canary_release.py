import unittest
from canary_release import OLD, NEW, plan

class CanaryTests(unittest.TestCase):

    def test_canary(self):
        self.assertEqual(
            plan("CANARY", {OLD: 100}),
            {OLD: 95, NEW: 5}
        )

    def test_rollback(self):
        self.assertEqual(
            plan("ROLLBACK", {OLD: 95, NEW: 5}),
            {OLD: 100}
        )

    def test_drift(self):
        with self.assertRaises(RuntimeError):
            plan("CANARY", {"unknown": 100})

    def test_no_full_promotion(self):
        with self.assertRaises(RuntimeError):
            plan("PROMOTE", {OLD: 95, NEW: 5})

    def test_no_unrelated_rollback(self):
        with self.assertRaises(RuntimeError):
            plan("ROLLBACK", {"unknown": 100})

    def test_repeat_canary(self):
        self.assertEqual(
            plan("CANARY", {OLD: 95, NEW: 5}),
            {OLD: 95, NEW: 5}
        )

    def test_repeat_rollback(self):
        self.assertEqual(
            plan("ROLLBACK", {OLD: 100}),
            {OLD: 100}
        )

if __name__ == "__main__":
    unittest.main()
