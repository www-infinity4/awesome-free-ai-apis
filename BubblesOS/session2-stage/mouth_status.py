import sys
from predictive_status import intelligence

def answer(question):
    q = question.strip().lower().rstrip("?")

    supported = {
        "status",
        "what is unfinished",
        "predictions",
        "verification"
    }

    if q not in supported:
        return "Unsupported software-status question."

    data = intelligence()

    if q == "what is unfinished":
        return "\n".join(
            t["component"] + ": " + t["action"]
            for t in data["unfinished_work"]
        ) or "No pending tasks in the report."

    if q == "predictions":
        lines = []
        for row in data["predictive_memory"]:
            lines.append(
                f"{row['kind']}: "
                f"{row['estimate']:.2%} estimate, "
                f"{row['observations']} observations."
            )
        return "\n".join(lines) + (
            "\nLimited historical evidence."
        )

    if q == "verification":
        return (
            f"Readiness: {data['passed']}/"
            f"{data['total']}.\n"
            f"Staged tests: {data['functional_tests']}.\n"
            "Live Brain verification: pending."
        )

    return (
        "Bubbles Predictive Phi\n"
        "Avatar: available\n"
        "Decision Maker: available\n"
        "Complete Me: available\n"
        "Predictive memory: available\n"
        f"Staged tests: {data['functional_tests']}/63\n"
        "Live integration: pending\n"
        "Mode: stored software evidence"
    )

if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "status"
    print(answer(question))
