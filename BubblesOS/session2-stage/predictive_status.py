import json
import subprocess
import sys
from pathlib import Path

ENGINE = (
    Path.home() /
    "BombSquadAI/predictive_phi/staging/brain_status.py"
)

def intelligence():
    result = subprocess.run(
        [sys.executable, str(ENGINE)],
        capture_output=True,
        text=True,
        timeout=15
    )

    if result.returncode != 0:
        raise RuntimeError(
            "Predictive report unavailable"
        )

    data = json.loads(result.stdout)

    if not (
        data.get("staging_ready") is True
        and data.get("passed") == 6
        and data.get("total") == 6
        and data.get("functional_tests") == 63
    ):
        raise RuntimeError(
            "Verification incomplete"
        )

    return data

def main():
    data = intelligence()

    print("===== BUBBLES PREDICTIVE INTELLIGENCE =====")
    print("PASS: Staged BubblesOS consumer connected")
    print("Predictive Phi:", data["version"])
    print("Readiness: 6/6")
    print("Staged functional tests: 63/63")
    print("Preferred kernel:", data["preferred_kernel"])
    print("Evidence:", data["evidence_generated"])
    print("Live integration: pending")

    print("\n===== COMPLETE ME =====")
    for task in data["unfinished_work"]:
        print(
            task["component"] + ": " +
            task["action"]
        )

    print("\n===== PREDICTIVE MEMORY =====")
    print(json.dumps(
        data["predictive_memory"], indent=2
    ))

if __name__ == "__main__":
    main()
