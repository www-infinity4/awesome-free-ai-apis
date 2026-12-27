import os
import json
import urllib.request
import subprocess
import sys

OLD = "b7898d97-4f94-4cad-8a21-efe1beb5a94f"
NEW = "eb7a038a-daa3-4e1f-94c9-d271c7f51c0e"

BASELINE = {OLD: 100}
CANARY = {OLD: 95, NEW: 5}

def plan(action, current):
    if current not in (BASELINE, CANARY):
        raise RuntimeError("Deployment drift detected")

    if action == "CANARY":
        return dict(CANARY)

    if action == "ROLLBACK":
        return dict(BASELINE)

    raise RuntimeError("Unsupported release action")

def api(path, payload=None):
    base = (
        "https://api.cloudflare.com/client/v4/accounts/"
        + os.environ["CF_ACCOUNT"]
        + "/workers/scripts/unified-wallet"
    )

    req = urllib.request.Request(
        base + path,
        data=None if payload is None else
            json.dumps(payload).encode(),
        headers={
            "Authorization":
                "Bearer " + os.environ["CF_TOKEN"],
            "Content-Type": "application/json"
        },
        method="GET" if payload is None else "POST"
    )

    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)

    if not data.get("success"):
        raise RuntimeError("Cloudflare request failed")

    return data["result"]

def active():
    deployments = api("/deployments")

    if isinstance(deployments, dict):
        deployments = deployments["deployments"]

    latest = deployments[0]
    versions = latest["versions"]

    result = {
        v["version_id"]: v["percentage"]
        for v in versions
    }

    if len(result) != len(versions):
        raise RuntimeError("Duplicate version allocation")

    if sum(result.values()) != 100:
        raise RuntimeError("Invalid traffic allocation")

    return latest["id"], result

def main():
    action = os.environ["RELEASE_ACTION"]

    deployment_id, current = active()
    target = plan(action, current)

    if current == target:
        print("REQUESTED ALLOCATION ALREADY ACTIVE")
        print(json.dumps(current))
        return

    if action == "CANARY":
        subprocess.run(
            [sys.executable,
             "tools/wallet/verify-candidate.py"],
            check=True
        )

    checked_id, checked_current = active()

    if (checked_id, checked_current) != (
        deployment_id, current
    ):
        raise RuntimeError("Deployment changed during checks")

    print("PREVIOUS DEPLOYMENT:", deployment_id)
    print("REQUESTED ALLOCATION:", json.dumps(target))

    payload = {
        "strategy": "percentage",
        "versions": [
            {"version_id": version,
             "percentage": percentage}
            for version, percentage in target.items()
        ]
    }

    try:
        result = api("/deployments", payload)
    except Exception:
        print("WRITE RESULT UNCERTAIN")
        print("Inspect active deployment before retrying")
        raise

    print("NEW DEPLOYMENT:", result.get("id"))

    actual_id, actual = active()

    if actual != target:
        raise RuntimeError(
            "Traffic readback mismatch; inspect immediately"
        )

    print("VERIFIED DEPLOYMENT:", actual_id)
    print("VERIFIED ALLOCATION:", json.dumps(actual))
    print("RELEASE ACTION COMPLETE:", action)

if __name__ == "__main__":
    main()
