import unittest
from unittest.mock import patch
import json
import sqlite3
from pathlib import Path
import settlement_release as release

class SettlementReleaseTests(unittest.TestCase):
    def test_exact_plan_and_order(self):
        self.assertEqual(list(release.TARGETS), ["infinity-brain-clock", "unified-wallet"])
        self.assertEqual(release.TARGETS["unified-wallet"], "64143743-6d5c-4d61-bcb5-6d5d5221d058")
        self.assertEqual(release.TARGETS["infinity-brain-clock"], "ef2aefce-3068-486c-a300-a61b7133f150")

    def test_workflow_evidence_requires_exact_successful_main_push(self):
        good={"id":47253910935,"head_sha":"79d6865d1f04bd3d7d19578f4c2ea265077429bc",
              "head_branch":"main","event":"push","status":"completed","conclusion":"success",
              "path":".github/workflows/deploy-bubbles-semantic-tools.yml"}
        args=(47253910935,good["head_sha"],good["path"])
        release.check_workflow_run(good,*args)
        for field,value in [("id",1),("head_sha","old"),("head_branch","feature"),("event","pull_request"),
                            ("status","in_progress"),("conclusion","failure"),("path","another.yml")]:
            with self.subTest(field=field),self.assertRaises(RuntimeError):
                release.check_workflow_run({**good,field:value},*args)

    def test_source_checks_accept_reviewed_current_pair_and_stage_artifact(self):
        current="bd18b88d05a0f9ab7996fc9460309c82c7635d0f"
        gateway="66010653752140ce3aaa6ef769092581756b5310"
        pulls={2201:("3f0a1bcd8f9205059de94f23a9b70e75d1eca8ff","51abde18596f53137678de7e838c0aea0e2a3a82"),
               2210:("bafbca987e79a78edca619d56f313992d1ce5844","39f2f2b587024a307955298bb44fd123712cfb1f"),
               2222:("f2c248f375e60717ff30ad38844339697e985877","79d6865d1f04bd3d7d19578f4c2ea265077429bc"),
               2233:("136f94a6543077e6c29f8faa76f9d4dd46948a4c",current),
               2223:("95e325503a041862c07b5215949585e5f344ab86",gateway)}
        paths={47471580070:".github/workflows/brain-clock-stage-verified.yml",
               47264070510:".github/workflows/deploy-bubbles-semantic-tools.yml"}
        seen=[]
        def github(path):
            seen.append(path)
            if path=="pulls/2211":return {"merged":True}
            if path.startswith("pulls/"):
                head,merge=pulls[int(path.split("/")[1])]
                return {"merged":True,"head":{"sha":head},"merge_commit_sha":merge}
            if path.startswith("commits/"):
                head=path.split("/")[1]
                return {"total_count":1,"check_runs":[{"head_sha":head,"status":"completed","conclusion":"success"}]}
            run=int(path.split("/")[-1])
            return {"id":run,"head_sha":current if run==47471580070 else gateway,"head_branch":"main","event":"push",
                    "status":"completed","conclusion":"success","path":paths[run]}
        def command(args,**kwargs):
            if args[:3]==["gh","run","download"]:
                self.assertEqual(args[3],"47471580070")
                directory=Path(args[args.index("--dir")+1])
                receipt={"stageVersionVerified":True,"productionUnchanged":True,"stageUploadAttempted":True,
                         "githubSha":current,"stagedVersionId":"ef2aefce-3068-486c-a300-a61b7133f150",
                         "previousActiveVersionId":"cfedca71-b704-429d-8c00-0f0075022454",
                         "productionDeploymentId":"0ced862b-7f99-4b57-80b5-bf847f8e6280","canaryPromoted":False}
                (directory/"brain-clock-staged-version.json").write_text(json.dumps(receipt))
        with patch.object(release,"gh",side_effect=github),patch.object(release.subprocess,"run",side_effect=command),\
             patch.object(release.deployment,"require_browser_release"),patch.object(release.deployment,"verify_public_asset"):
            release.source_checks()
        self.assertIn("pulls/2222",seen)
        self.assertIn("pulls/2233",seen)
        self.assertIn("pulls/2223",seen)
        self.assertIn("actions/runs/47264070510",seen)

    def test_old_stage_candidate_cannot_replace_the_current_reviewed_brain(self):
        stale={"stageVersionVerified":True,"productionUnchanged":True,"stageUploadAttempted":True,
               "githubSha":"39f2f2b587024a307955298bb44fd123712cfb1f",
               "stagedVersionId":"39f66f61-3972-4f3b-9b38-f173ae995a36",
               "previousActiveVersionId":"cfedca71-b704-429d-8c00-0f0075022454",
               "productionDeploymentId":"0ced862b-7f99-4b57-80b5-bf847f8e6280","canaryPromoted":False}
        with self.assertRaises(RuntimeError):release.check_stage_receipt(stale)

    def test_owner_identity_read_denial_and_missing_row_still_block_release(self):
        bindings={"IDENTITY_DB":{"id":"existing-db"},"PRODUCTION_OWNER_ACCOUNT_ID":{"text":"existing-owner"}}
        with patch.object(release,"api",side_effect=RuntimeError("Cloudflare HTTP 403")) as api:
            with self.assertRaisesRegex(RuntimeError,"D1 Read"):
                release.verify_owner_account(bindings)
            self.assertEqual(api.call_count,1)
        for result in ([],[{"results":[]}],[{"results":[{"id":"other-owner"}]}]):
            with self.subTest(result=result),patch.object(release,"api",return_value=result):
                with self.assertRaises(RuntimeError):release.verify_owner_account(bindings)
        with patch.object(release,"api",return_value=[{"results":[{"id":"existing-owner"}]}]) as api:
            release.verify_owner_account(bindings)
            self.assertEqual(api.call_args.args[2],{"sql":"SELECT id FROM accounts WHERE id=?1","params":["existing-owner"]})

    def test_wallet_quota_or_unreadable_storage_prevents_activation(self):
        env={"GITHUB_ACTIONS":"true","GITHUB_REF":"refs/heads/main",
             "GITHUB_EVENT_NAME":"workflow_dispatch","SETTLEMENT_EXCLUSIVITY":"EXCLUSIVE"}
        bindings={"DB":{"id":"existing-wallet-db"}}
        def storage_gate():release.verify_wallet_storage(bindings)
        with patch.dict(release.os.environ,env,clear=True),patch.object(release,"preflight",side_effect=storage_gate),\
             patch.object(release,"api",side_effect=RuntimeError("Cloudflare HTTP 400")),patch.object(release,"promote") as promote:
            with self.assertRaisesRegex(RuntimeError,"storage read failed"):
                release.main("ACTIVATE")
            promote.assert_not_called()

    def test_wallet_storage_probe_requires_existing_schema_without_writes(self):
        good={"required_tables":5,"immutable_triggers":8,**{"ledger_"+str(i):0 for i in range(5)}}
        bindings={"DB":{"id":"existing-wallet-db"}}
        with patch.object(release,"api",return_value=[{"results":[good]}]) as api:
            release.verify_wallet_storage(bindings)
            path,method,body=api.call_args.args
            self.assertTrue(path.endswith("/d1/database/existing-wallet-db/query"))
            self.assertEqual(method,"POST")
            self.assertTrue(body["sql"].startswith("SELECT "))
            self.assertNotIn("CREATE",body["sql"])
            self.assertEqual(body["sql"].count("LIMIT 1"),5)
        for result in ([],[{"results":[]}],[{"results":[{**good,"required_tables":4}]}],
                       [{"results":[{**good,"immutable_triggers":7}]}]):
            with self.subTest(result=result),patch.object(release,"api",return_value=result):
                with self.assertRaises(RuntimeError):release.verify_wallet_storage(bindings)

    def test_wallet_storage_probe_executes_as_read_only_sqlite(self):
        connection=sqlite3.connect(":memory:")
        connection.row_factory=sqlite3.Row
        self.addCleanup(connection.close)
        tables=("bubble_bit_credits","customer_bit_operations","gits_commit_credits","gits_source_blobs","gits_credit_retry")
        for name in tables:
            connection.execute("CREATE TABLE "+name+" (id INTEGER)")
        for name in tables[:4]:
            for action in ("UPDATE","DELETE"):
                connection.execute("CREATE TRIGGER "+name+"_no_"+action.lower()+" BEFORE "+action+" ON "+name+" BEGIN SELECT RAISE(ABORT,'immutable'); END")
        connection.set_authorizer(lambda action,*args:sqlite3.SQLITE_OK if action in (sqlite3.SQLITE_SELECT,sqlite3.SQLITE_READ,sqlite3.SQLITE_FUNCTION) else sqlite3.SQLITE_DENY)
        def query(path,method,body):
            self.assertEqual(method,"POST")
            return [{"results":[dict(row) for row in connection.execute(body["sql"])]}]
        with patch.object(release,"api",side_effect=query):
            release.verify_wallet_storage({"DB":{"id":"existing-wallet-db"}})

    def test_no_unapproved_writer_or_source(self):
        with patch.dict(release.os.environ, {}, clear=True), patch.object(release, "preflight") as preflight:
            with self.assertRaisesRegex(RuntimeError, "exclusive"):
                release.main("ACTIVATE")
            preflight.assert_not_called()

    def test_push_cannot_activate_even_with_exclusive_environment(self):
        env={"GITHUB_ACTIONS":"true","GITHUB_REF":"refs/heads/main",
             "GITHUB_EVENT_NAME":"push","SETTLEMENT_EXCLUSIVITY":"EXCLUSIVE"}
        with patch.dict(release.os.environ,env,clear=True),patch.object(release,"preflight") as preflight,\
             patch.object(release,"promote") as promote:
            with self.assertRaisesRegex(RuntimeError,"workflow"):
                release.main("ACTIVATE")
            preflight.assert_not_called()
            promote.assert_not_called()

    def test_full_allocation_rejects_duplicate_or_drift(self):
        with self.assertRaises(RuntimeError):
            release.allocation([{"version_id":"a","percentage":50},{"version_id":"a","percentage":50}])
        with self.assertRaises(RuntimeError):
            release.allocation([{"version_id":"a","percentage":95}])
        with self.assertRaises(RuntimeError):
            release.check_baseline("unified-wallet",("changed",release.BASELINES["unified-wallet"][1]))

    def test_binding_changes_fail_closed(self):
        baseline={"DB":{"name":"DB","type":"d1","id":"original"}}
        release.check_bindings(baseline, {**baseline,"BUBBLE_BITS_ENABLED":{"name":"BUBBLE_BITS_ENABLED","type":"plain_text","text":"1"}}, {"BUBBLE_BITS_ENABLED":{"name":"BUBBLE_BITS_ENABLED","type":"plain_text","text":"1"}})
        with self.assertRaises(RuntimeError):
            release.check_bindings(baseline, {"DB":{"name":"DB","type":"d1","id":"different"}}, {})
        with self.assertRaises(RuntimeError):
            release.check_bindings(baseline, {**baseline,"UNAPPROVED":{"name":"UNAPPROVED","type":"plain_text","text":"1"}}, {})

    def test_read_only_preflight_never_writes(self):
        with patch.object(release,"preflight") as preflight, patch.object(release,"promote") as promote:
            release.main("PREFLIGHT")
            preflight.assert_called_once()
            promote.assert_not_called()

    def test_preflight_failure_never_promotes(self):
        with patch.dict(release.os.environ,{"GITHUB_ACTIONS":"true","GITHUB_REF":"refs/heads/main","GITHUB_EVENT_NAME":"workflow_dispatch","SETTLEMENT_EXCLUSIVITY":"EXCLUSIVE"}), patch.object(release,"preflight",side_effect=RuntimeError("drift")), patch.object(release,"promote") as promote:
            with self.assertRaisesRegex(RuntimeError,"drift"):
                release.main("ACTIVATE")
            promote.assert_not_called()

    def test_rechecks_all_services_before_write(self):
        before=release.BASELINES.copy()
        drift={**before,"bubbles-tools":("changed",before["bubbles-tools"][1])}
        with patch.object(release,"read_deployments",return_value=drift), patch.object(release,"api") as api:
            with self.assertRaisesRegex(RuntimeError,"drift"):
                release.promote(before)
            api.assert_not_called()

    def test_readback_failure_prevents_brain_promotion(self):
        before=release.BASELINES.copy()
        with patch.object(release,"read_deployments",return_value=before), patch.object(release,"api",return_value={"id":"new"} ) as api, patch.object(release,"health") as health:
            with self.assertRaisesRegex(RuntimeError,"readback"):
                release.promote(before)
            self.assertEqual(api.call_count,1)
            health.assert_not_called()

    def test_repository_release_writers_share_one_production_group(self):
        for name in ("wallet-canary-release.yml","wallet-version-upload.yml","wallet-mask-activation.yml","brain-clock-stage-verified.yml","deploy-bubbles-semantic-tools.yml"):
            source=(release.ROOT/".github/workflows"/name).read_text()
            self.assertIn("unified-wallet-production",source,name)
            self.assertIn("cancel-in-progress: false",source,name)
        workflow=(release.ROOT/".github/workflows/wallet-canary-release.yml").read_text()
        self.assertIn("SETTLEMENT_ACTIVATE",workflow)
        self.assertIn("external_writers_paused",workflow)
        self.assertIn("github.event_name == 'workflow_dispatch'",workflow)

    def test_exact_stage_receipt_required(self):
        good={"stageVersionVerified":True,"productionUnchanged":True,"stageUploadAttempted":True,
              "githubSha":release.SOURCE["infinity-brain-clock"],"stagedVersionId":release.TARGETS["infinity-brain-clock"],
              "previousActiveVersionId":next(iter(release.BASELINES["infinity-brain-clock"][1])),
              "productionDeploymentId":release.BASELINES["infinity-brain-clock"][0],"canaryPromoted":False}
        release.check_stage_receipt(good)
        for field,value in [("stageVersionVerified",False),("productionUnchanged",False),("stageUploadAttempted",False),
                            ("githubSha","wrong"),("stagedVersionId","wrong"),("previousActiveVersionId","wrong"),
                            ("productionDeploymentId","wrong"),("canaryPromoted",True)]:
            with self.subTest(field=field),self.assertRaises(RuntimeError):
                release.check_stage_receipt({**good,field:value})
        with self.assertRaises(RuntimeError):
            release.check_stage_receipt({})

    def test_coordination_merge_does_not_trigger_gateway_deploy(self):
        workflow=(release.ROOT/".github/workflows/deploy-bubbles-semantic-tools.yml").read_text()
        before,after=workflow.split("  push:",1)
        push=after.split("  workflow_dispatch:",1)[0]
        self.assertIn(".github/workflows/deploy-bubbles-semantic-tools.yml",before)
        self.assertNotIn(".github/workflows/deploy-bubbles-semantic-tools.yml",push)
        self.assertIn("workers/bubbles-tools/**",push)

    def test_merge_triggers_only_read_only_settlement_preflight(self):
        workflow=(release.ROOT/".github/workflows/wallet-canary-release.yml").read_text()
        push=workflow.split("  push:\n",1)[1].split("  workflow_dispatch:",1)[0]
        self.assertIn("branches: [main]",push)
        self.assertIn("'tools/wallet/**'",push)
        self.assertIn("SETTLEMENT_ACTION: ${{ github.event_name == 'workflow_dispatch' && inputs.action == 'SETTLEMENT_ACTIVATE' && 'ACTIVATE' || 'PREFLIGHT' }}",workflow)
        self.assertIn("github.event_name == 'push' ||",workflow)


    def test_health_identifies_release_client(self):
        from unittest.mock import MagicMock
        response=MagicMock()
        response.status=200
        response.read.return_value=b'{"ok":true,"service":"bubbles-tools"}'
        with patch("urllib.request.build_opener") as opener:
            opened=opener.return_value.open
            opened.return_value.__enter__.return_value=response
            release.health("bubbles-tools")
            request=opened.call_args.args[0]
            self.assertEqual(
                request.get_header("User-agent"),
                "QuantaPhi-Bubbles-Release-Smoke/1.0"
            )

if __name__=="__main__":
    unittest.main()
