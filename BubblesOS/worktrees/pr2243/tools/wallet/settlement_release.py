"""Pinned, owner-approved settlement release; no mint, migration or secret export.

GitHub concurrency serializes participating repository writers. External
Cloudflare/dashboard/CLI writers must separately be paused by the operator.
Cloudflare has no atomic compare-and-swap deployment API. Never force a write.
"""
import json
import os
import subprocess
import sys
from pathlib import Path
import deploy_production as deployment

api=deployment.api
ROOT=deployment.ROOT
BASELINES={
    "unified-wallet":("f14e0f7a-75ff-4135-a299-b7b1f4cef0ae",{"b7898d97-4f94-4cad-8a21-efe1beb5a94f":95,"eb7a038a-daa3-4e1f-94c9-d271c7f51c0e":5}),
    "infinity-brain-clock":("0ced862b-7f99-4b57-80b5-bf847f8e6280",{"cfedca71-b704-429d-8c00-0f0075022454":100}),
    "bubbles-tools":("6bf1d707-2a67-4d22-947e-56962968ee47",{"4e60b74e-c69f-4fb9-9898-623d15adad35":100}),
}
TARGETS={"infinity-brain-clock":"ef2aefce-3068-486c-a300-a61b7133f150","unified-wallet":"64143743-6d5c-4d61-bcb5-6d5d5221d058"}
SOURCE={
    "unified-wallet":"bd18b88d05a0f9ab7996fc9460309c82c7635d0f",
    "infinity-brain-clock":"bd18b88d05a0f9ab7996fc9460309c82c7635d0f",
    "bubbles-tools":"66010653752140ce3aaa6ef769092581756b5310",
}
STAGE_RUN=47471580070
GATEWAY_RUN=47264070510
FLAG={"name":"BUBBLE_BITS_ENABLED","type":"plain_text","text":"1"}
def require(condition,message):
    if not condition:
        raise RuntimeError(message)
def allocation(rows):
    values={r["version_id"]:r["percentage"] for r in rows}
    require(len(values)==len(rows) and sum(values.values())==100 and all(isinstance(x,(int,float)) and not isinstance(x,bool) and 0<x<=100 for x in values.values()),"Invalid or duplicate deployment allocation")
    return values
def read_deployments():
    result={}
    for name in BASELINES:
        did,rows=deployment.active(name)
        result[name]=(did,allocation(rows))
    return result
def check_baseline(name,state):
    require(state==BASELINES[name],"Production drift: "+name)
def check_bindings(before,after,additions):
    require(not set(before)&set(additions),"Unexpected pre-existing additive binding")
    require(after=={**before,**additions},"Binding inventory or identity changed")
def version(name,vid):
    obj=api(deployment.worker_path(name)+"/versions/"+vid)
    require(obj.get("id")==vid,"Version identity mismatch")
    return obj
def binding_map(obj):
    rows=obj["resources"]["bindings"]
    result={b["name"]:b for b in rows}
    require(len(rows)==len(result),"Duplicate binding")
    return result
def check_runtime(old,new):
    a,b=old["resources"],new["resources"]
    require(a.get("script_runtime")==b.get("script_runtime"),"Runtime mismatch")
    for k in ("handlers","named_handlers"):
        require(a["script"].get(k)==b["script"].get(k),"Worker handler mismatch")
def gh(path):
    return json.loads(subprocess.check_output(["gh","api","repos/www-infinity4/QuantaPhi/"+path],cwd=ROOT,text=True))
def check_workflow_run(run,run_id,sha,path):
    require(run.get("id")==run_id and run.get("head_sha")==sha
        and run.get("head_branch")=="main" and run.get("event")=="push"
        and run.get("status")=="completed" and run.get("conclusion")=="success"
        and run.get("path")==path,"Exact successful main workflow receipt missing or mismatched")
def check_stage_receipt(receipt):
    require(receipt.get("stageVersionVerified") is True and receipt.get("productionUnchanged") is True
        and receipt.get("stageUploadAttempted") is True and receipt.get("canaryPromoted") is False
        and receipt.get("githubSha")==SOURCE["infinity-brain-clock"]
        and receipt.get("stagedVersionId")==TARGETS["infinity-brain-clock"]
        and receipt.get("previousActiveVersionId")==next(iter(BASELINES["infinity-brain-clock"][1]))
        and receipt.get("productionDeploymentId")==BASELINES["infinity-brain-clock"][0],
        "Exact verified Brain staging artifact missing or mismatched")
def source_checks():
    for number,head,merge in [
        (2201,"3f0a1bcd8f9205059de94f23a9b70e75d1eca8ff","51abde18596f53137678de7e838c0aea0e2a3a82"),
        (2210,"bafbca987e79a78edca619d56f313992d1ce5844","39f2f2b587024a307955298bb44fd123712cfb1f"),
        (2222,"f2c248f375e60717ff30ad38844339697e985877","79d6865d1f04bd3d7d19578f4c2ea265077429bc"),
        (2233,"136f94a6543077e6c29f8faa76f9d4dd46948a4c",SOURCE["infinity-brain-clock"]),
        (2223,"95e325503a041862c07b5215949585e5f344ab86",SOURCE["bubbles-tools"])
    ]:
        p=gh("pulls/"+str(number))
        require(p.get("merged") is True and p["head"]["sha"]==head and p["merge_commit_sha"]==merge,"Reviewed source mismatch")
        checks=gh("commits/"+head+"/check-runs?per_page=100")
        runs=checks.get("check_runs",[])
        require(runs and checks.get("total_count")==len(runs) and all(r.get("head_sha")==head and r.get("status")=="completed" and r.get("conclusion") in ("success","neutral","skipped") for r in runs),"Reviewed source CI incomplete")
    check_workflow_run(gh("actions/runs/"+str(STAGE_RUN)),STAGE_RUN,SOURCE["infinity-brain-clock"],".github/workflows/brain-clock-stage-verified.yml")
    check_workflow_run(gh("actions/runs/"+str(GATEWAY_RUN)),GATEWAY_RUN,SOURCE["bubbles-tools"],".github/workflows/deploy-bubbles-semantic-tools.yml")
    import tempfile
    with tempfile.TemporaryDirectory(prefix="wallet-stage-receipt-") as tmp:
        subprocess.run(["gh","run","download",str(STAGE_RUN),"--repo","www-infinity4/QuantaPhi","--name","brain-clock-staging-verification","--dir",tmp],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        receipt=Path(tmp)/"brain-clock-staged-version.json"
        require(receipt.is_file() and receipt.stat().st_size<65536,"Exact staging artifact missing")
        check_stage_receipt(json.loads(receipt.read_text()))
    homepage=gh("pulls/2211")
    require(homepage.get("merged") is True,"Merge homepage wallet reader PR #2211 and verify publication before settlement")
    for name,sha in SOURCE.items():
        subprocess.run(["git","diff","--exit-code",sha,"HEAD","--",*deployment.modules(deployment.ENTRIES[name])],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    deployment.require_browser_release()
    # The homepage wallet needs the real authenticated reader, not just a
    # backend switch. Verify the bytes served on the public origin.
    path="wallet-runtime.js"
    source=(ROOT/path).read_bytes()
    require(b"data-control-phi-wallet-gits" in source and b"data-control-phi-wallet-bubble-bits" in source,"Homepage wallet reader not merged")
    deployment.verify_public_asset(path,source,b"data-control-phi-wallet-bubble-bits")

def verify_owner_account(bindings):
    identity=bindings["IDENTITY_DB"]
    dbid=identity.get("database_id",identity.get("id"))
    owner=bindings["PRODUCTION_OWNER_ACCOUNT_ID"].get("text")
    require(bool(dbid) and bool(owner),"Identity database or original owner mapping unavailable")
    try:
        result=api("/accounts/"+deployment.ACCOUNT+"/d1/database/"+dbid+"/query","POST",{"sql":"SELECT id FROM accounts WHERE id=?1","params":[owner]})
    except RuntimeError as error:
        if "Cloudflare HTTP 403" in str(error):
            raise RuntimeError("Release credential needs D1 Read on the existing identity database; owner verification failed and no promotion was attempted") from None
        raise
    rows=result[0].get("results",[]) if result else []
    require(len(rows)==1 and rows[0].get("id")==owner,"Existing owner account unavailable")

def verify_wallet_storage(bindings):
    db=bindings["DB"]
    dbid=db.get("database_id",db.get("id"))
    require(bool(dbid),"Existing wallet database unavailable")
    tables=("bubble_bit_credits","customer_bit_operations","gits_commit_credits","gits_source_blobs","gits_credit_retry")
    triggers=tuple(name+"_no_"+action for name in tables[:4] for action in ("update","delete"))
    # Constant table names, bounded reads; no schema creation or balance import.
    sql="SELECT (SELECT COUNT(*) FROM sqlite_master WHERE type='table' AND name IN ("+",".join("'"+name+"'" for name in tables)+")) AS required_tables,"
    sql+="(SELECT COUNT(*) FROM sqlite_master WHERE type='trigger' AND name IN ("+",".join("'"+name+"'" for name in triggers)+")) AS immutable_triggers,"
    sql+=",".join("EXISTS(SELECT 1 FROM "+name+" LIMIT 1) AS ledger_"+str(i) for i,name in enumerate(tables))
    try:
        result=api("/accounts/"+deployment.ACCOUNT+"/d1/database/"+dbid+"/query","POST",{"sql":sql})
    except RuntimeError as error:
        raise RuntimeError("Wallet settlement storage read failed; no promotion was attempted ("+str(error)+")") from None
    rows=result[0].get("results",[]) if result else []
    require(len(rows)==1 and rows[0].get("required_tables")==5 and rows[0].get("immutable_triggers")==8
        and all(rows[0].get("ledger_"+str(i)) in (0,1) for i in range(5)),"Existing settlement schema or immutability triggers unavailable")

def preflight():
    source_checks()
    before=read_deployments()
    for name,state in before.items():
        check_baseline(name,state)
    w=version("unified-wallet",TARGETS["unified-wallet"])
    brain=version("infinity-brain-clock",TARGETS["infinity-brain-clock"])
    require(SOURCE["unified-wallet"] in w.get("annotations",{}).get("workers/message",""),"Wallet candidate provenance missing")
    require(SOURCE["infinity-brain-clock"] in brain.get("annotations",{}).get("workers/message",""),"Brain candidate provenance missing")
    wb=binding_map(w)
    prior_wallet=version("unified-wallet","9888741d-2c80-47e8-9a75-b800abf2f90e")
    require(binding_map(prior_wallet)==wb,"Wallet candidate binding drift")
    check_runtime(prior_wallet,w)
    for oldid in before["unified-wallet"][1]:
        old=version("unified-wallet",oldid)
        ob=binding_map(old)
        owner=ob.get("RECOVERY_OWNER_ACCOUNT_ID",{}).get("text")
        require(bool(owner),"Owner wallet mapping missing")
        verifier=wb.get("GITS_VERIFIER",{})
        require(verifier.get("type")=="service" and verifier.get("service")=="infinity-brain-clock" and verifier.get("environment","production")=="production" and not verifier.get("entrypoint"),"GIT verifier binding mismatch")
        additions={"BUBBLE_BITS_ENABLED":FLAG,"GITS_ENABLED":{"name":"GITS_ENABLED","type":"plain_text","text":"1"},"PRODUCTION_OWNER_ACCOUNT_ID":{"name":"PRODUCTION_OWNER_ACCOUNT_ID","type":"plain_text","text":owner},"GITS_VERIFIER":verifier,"CUSTOMER_BIT_SECRET":{"name":"CUSTOMER_BIT_SECRET","type":"secret_text"}}
        require(ob.get("DB",{}).get("type")=="d1" and ob.get("IDENTITY_DB",{}).get("type")=="d1" and ob.get("BOT_WORK_SECRET",{}).get("type")=="secret_text" and ob.get("WALLET_MASK_SECRET",{}).get("type")=="secret_text","Wallet required binding missing")
        check_bindings(ob,wb,additions)
        check_runtime(old,w)
    oldbrain=version("infinity-brain-clock",next(iter(before["infinity-brain-clock"][1])))
    check_bindings(binding_map(oldbrain),binding_map(brain),{"BUBBLE_BITS_ENABLED":FLAG})
    check_runtime(oldbrain,brain)
    gateway=version("bubbles-tools",next(iter(before["bubbles-tools"][1])))
    original_gateway=version("bubbles-tools","2503f9f0-bbcc-46e9-bada-70013e48dc15")
    gb=binding_map(gateway)
    reviewed_gateway=version("bubbles-tools",
        "ddec6d3a-22b4-4c97-916b-f8ba0fba22f7")
    require(
        reviewed_gateway["resources"]["script"] ==
        gateway["resources"]["script"],
        "Gateway script changed")
    check_runtime(reviewed_gateway,gateway)
    addition={"WATSON_OWNER_AI_TOKEN":{
        "name":"WATSON_OWNER_AI_TOKEN",
        "type":"secret_text"}}
    check_bindings(binding_map(reviewed_gateway),
                   gb,addition)
    check_bindings(binding_map(original_gateway),
                   gb,addition)
    check_runtime(original_gateway,gateway)
    require(gb.get("BUBBLE_BITS_ENABLED")==FLAG and gb.get("CUSTOMER_BIT_SECRET",{}).get("type")=="secret_text","Customer issuer unavailable")
    verify_owner_account(wb)
    verify_wallet_storage(wb)
    health("bubbles-tools")
    print("PREFLIGHT PASSED: pinned candidates, source, live browser bytes, preserved bindings and owner identity; signing-key equality and authenticated crediting still require live acceptance.")
    return before
def health(name):
    import urllib.request
    # These are fixed public Worker URLs, not caller-supplied hosts.
    url="https://"+name+".marvaseater.workers.dev/health"
    import urllib.error
    if name=="infinity-brain-clock":
        # The actual Brain /health is owner-only. Do not make it public or
        # mistake an anonymous rejection for authenticated health.
        try:
            with urllib.request.build_opener(deployment.NoRedirect).open(urllib.request.Request(
        url,headers={
            "User-Agent":"QuantaPhi-Bubbles-Release-Smoke/1.0",
            "Accept":"application/json"
        }),timeout=20) as r:
                raise RuntimeError("Unexpected anonymous Brain health response")
        except urllib.error.HTTPError as e:
            require(e.code==404,"Brain anonymous boundary mismatch")
        print("Brain anonymous owner boundary confirmed; authenticated health still pending.")
        return
    with urllib.request.build_opener(deployment.NoRedirect).open(urllib.request.Request(
        url,headers={
            "User-Agent":"QuantaPhi-Bubbles-Release-Smoke/1.0",
            "Accept":"application/json"
        }),timeout=20) as r:
        require(r.status==200,"Health request failed: "+name)
        result=json.loads(r.read(100000))
    require(isinstance(result,dict) and result.get("ok") is True and result.get("service")==name,"Public Worker health mismatch: "+name)
def promote(before):
    expected=dict(before)
    for name,vid in TARGETS.items():
        require(read_deployments()==expected,"Production drift before write: "+name)
        print("DEPLOYING",name,vid,flush=True)
        try:
            result=api(deployment.worker_path(name)+"/deployments","POST",{"strategy":"percentage","versions":[{"version_id":vid,"percentage":100}],"annotations":{"workers/message":"Owner-approved coordinated GITs and Bubble Bits release #1296"}})
        except Exception:
            print("Write outcome uncertain. Inspect active versions before retrying; no automatic rollback.",flush=True)
            raise
        did=result.get("id")
        require(bool(did),"Deployment receipt missing")
        expected[name]=(did,{vid:100})
        require(read_deployments()==expected,"Deployment readback mismatch: "+name)
        print("VERIFIED DEPLOYMENT",name,did,flush=True)
        health(name)
    print("TRAFFIC VERIFIED: wallet and Brain. Authenticated credits, chat counters and historical replay are not verified by this release.")
def main(action):
    require(action in ("PREFLIGHT","ACTIVATE"),"Unsupported settlement action")
    if action=="ACTIVATE":
        require(os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("GITHUB_REF")=="refs/heads/main" and os.environ.get("GITHUB_EVENT_NAME")=="workflow_dispatch" and os.environ.get("SETTLEMENT_EXCLUSIVITY")=="EXCLUSIVE","Release requires exclusive operator confirmation in a manually dispatched main workflow")
    before=preflight()
    if action=="ACTIVATE":
        promote(before)
if __name__=="__main__":
    main(os.environ["SETTLEMENT_ACTION"])
