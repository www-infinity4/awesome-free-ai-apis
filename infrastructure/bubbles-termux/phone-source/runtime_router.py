import re
import json
from component_runtime import execute

def route_runtime(question):
    match = re.fullmatch(
        r"run\s+([a-z_ >-]+)\s+on\s+(\[.*\])",
        question.strip(),
        flags=re.I
    )

    if not match:
        return None

    operations = re.split(
        r"\s*->\s*|\s+",
        match.group(1).strip().lower()
    )

    values = json.loads(match.group(2))

    return execute(operations,values)
