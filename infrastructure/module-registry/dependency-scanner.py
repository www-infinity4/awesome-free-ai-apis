"""Read-only candidate dependency inventory. No execution or network."""
import json
from pathlib import Path

def scan(root):
    modules = {}
    errors = []
    for path in sorted(Path(root).rglob("module.manifest.json")):
        try:
            m = json.loads(path.read_text(encoding="utf-8"))
            mid = m["module_id"]
            if not isinstance(mid, str) or not mid or mid in modules:
                raise ValueError("invalid or duplicate module ID")
            for key in ("dependencies", "optional_interfaces"):
                if not isinstance(m[key], list) or not all(isinstance(x, str) for x in m[key]):
                    raise ValueError("invalid " + key)
            modules[mid] = m
        except (ValueError, KeyError, TypeError, OSError) as e:
            errors.append({"path": str(path), "error": str(e)})
    return {"modules": sorted(modules), "candidate_edges": [
        {"from": mid, "to": target, "kind": kind, "verified": False,
         "module_present": target in modules}
        for mid, m in sorted(modules.items())
        for kind in ("dependencies", "optional_interfaces")
        for target in m[kind]], "errors": errors}

if __name__ == "__main__":
    import sys
    print(json.dumps(scan(sys.argv[1] if len(sys.argv)>1 else Path(__file__).parents[1]), indent=2))
