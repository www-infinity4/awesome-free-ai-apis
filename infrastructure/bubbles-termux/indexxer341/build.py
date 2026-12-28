"""Build a reproducible zipapp using the archived phone engine in this checkout."""
import hashlib
from pathlib import Path
import sys
import zipfile

HERE = Path(__file__).resolve().parent
SOURCES = HERE.parent / "phone-source"
PINS = {
    "unified.py": "7c31e07581cb22f7b6dfa6575aa07b126dfe38e68cf5b2f86f41300588d0b1a8",
    "compound_execution.py": "e29ddfa538a18e62577fbe784a701248bfa3ee6a1d2082992344fbaa485650d0",
    "guido/guido_pq_bootstrap.py": "faf29e76875b54ba30018d4390dbd9e896b9959901bd1ad5bb1681a25ce3fb56",
}


def original(path):
    data = (SOURCES / path).read_bytes()
    if hashlib.sha256(data).hexdigest() != PINS[path]:
        raise ValueError(f"Review upstream changes before packaging {path}")
    return data


def build(dest):
    files = {n: (HERE / n).read_bytes() for n in (
        "__main__.py", "dialogue.py", "english_math.py", "parts.py", "recall.py",
        "local_index.py", "checks.py")}
    # Keep the actual phone calculator and five-stage inspector. Import Guido
    # directly so the calculator has no dependency on a writable phone module.
    files["guido_pq_bootstrap.py"] = original("guido/guido_pq_bootstrap.py")
    files["compound_execution.py"] = original("compound_execution.py").replace(
        b"from intent_execution import (", b"from guido_pq_bootstrap import (", 1)
    files["omni_inspect.py"] = original("unified.py").split(
        b'print("=== OMNI UNIFIED INDEXXERS ===")')[0]
    for name, data in files.items():
        compile(data, name, "exec")
    with zipfile.ZipFile(dest, "x") as z:
        for name, data in sorted(files.items()):
            z.writestr(zipfile.ZipInfo(name), data)
    print(hashlib.sha256(dest.read_bytes()).hexdigest(), dest.name)


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "Bubbles341.zip"))
