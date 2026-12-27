import unittest
from unittest.mock import patch
import subprocess
import canary_release as release

OLD = release.OLD
NEW = release.NEW

BASE = {OLD: 100}
SPLIT = {OLD: 95, NEW: 5}

class ExecutionTests(unittest.TestCase):

    def execute(self, action, states, verify_error=None):
        with patch.dict(
            release.os.environ,
            {"RELEASE_ACTION": action}
        ), patch.object(
            release, "active", side_effect=states
        ), patch.object(
            release, "api",
            return_value={"id": "deployment-new"}
        ) as api, patch.object(
            release.subprocess, "run",
            side_effect=verify_error
        ):
            try:
                release.main()
                error = None
            except Exception as exc:
                error = exc

            return error, api.call_args_list

    def test_deployment_id_drift_blocks_write(self):
        error, calls = self.execute(
            "CANARY",
            [("first", BASE), ("changed", BASE)]
        )
        self.assertIsInstance(error, RuntimeError)
        self.assertEqual(calls, [])

    def test_allocation_drift_blocks_write(self):
        error, calls = self.execute(
            "CANARY",
            [("first", BASE), ("first", SPLIT)]
        )
        self.assertIsInstance(error, RuntimeError)
        self.assertEqual(calls, [])

    def test_verifier_failure_blocks_write(self):
        error, calls = self.execute(
            "CANARY",
            [("first", BASE)],
            subprocess.CalledProcessError(1, "verify")
        )
        self.assertIsNotNone(error)
        self.assertEqual(calls, [])

    def test_canary_write_and_readback(self):
        error, calls = self.execute(
            "CANARY",
            [
                ("first", BASE),
                ("first", BASE),
                ("deployment-new", SPLIT)
            ]
        )
        self.assertIsNone(error)
        self.assertEqual(len(calls), 1)

        path, payload = calls[0].args

        self.assertEqual(path, "/deployments")
        self.assertEqual(payload["strategy"], "percentage")
        self.assertEqual(
            {
                v["version_id"]: v["percentage"]
                for v in payload["versions"]
            },
            SPLIT
        )

    def test_readback_mismatch_fails(self):
        error, calls = self.execute(
            "CANARY",
            [
                ("first", BASE),
                ("first", BASE),
                ("deployment-new", BASE)
            ]
        )
        self.assertIsInstance(error, RuntimeError)
        self.assertEqual(len(calls), 1)

    def test_rollback_write_and_readback(self):
        error, calls = self.execute(
            "ROLLBACK",
            [
                ("first", SPLIT),
                ("first", SPLIT),
                ("deployment-new", BASE)
            ]
        )
        self.assertIsNone(error)
        self.assertEqual(len(calls), 1)

        self.assertEqual(
            calls[0].args[1]["versions"],
            [{"version_id": OLD, "percentage": 100}]
        )

    def test_repeat_canary_does_not_write(self):
        error, calls = self.execute(
            "CANARY", [("first", SPLIT)]
        )
        self.assertIsNone(error)
        self.assertEqual(calls, [])

if __name__ == "__main__":
    unittest.main()
