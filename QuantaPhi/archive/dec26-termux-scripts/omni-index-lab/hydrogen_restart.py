import subprocess
import tempfile
import pathlib
import sys

with tempfile.TemporaryDirectory() as lab:

    checkpoint = str(
        pathlib.Path(lab)/"hydrogen.bin"
    )

    writer = """
import sys
from incremental_hydrogen import HydrogenTree,sha
from hydrogen_checkpoint import save

tree = HydrogenTree([
    sha(i.to_bytes(8,"big"))
    for i in range(100000)
])

save(tree,sys.argv[1])
print(tree.root())
"""

    reader = """
import sys
from incremental_hydrogen import sha
from hydrogen_checkpoint import load,save

tree = load(sys.argv[1],sys.argv[2])

assert tree.root()==sys.argv[2]

for i in range(10000):
    tree.update(
        i,
        sha(f"Persistent update {i}".encode())
    )

save(tree,sys.argv[1])
print(tree.root())
"""

    verifier = """
import sys
from hydrogen_checkpoint import load
from incremental_hydrogen import sha
from master_hydrogen_tree import root

tree = load(sys.argv[1],sys.argv[2])

expected = [
    sha(f"Persistent update {i}".encode())
    if i<10000
    else sha(i.to_bytes(8,"big"))
    for i in range(100000)
]

assert tree.root()==root(expected)

print("PASS: INDEPENDENT ROOT RECONSTRUCTION")
print("PASS: ALL PERSISTENT UPDATES VERIFIED")
"""

    original = subprocess.check_output(
        [sys.executable,"-c",writer,checkpoint],
        text=True
    ).strip()

    print("PASS: FIRST PROCESS COMPLETED")
    print("ORIGINAL ROOT:",original)

    updated = subprocess.check_output(
        [
            sys.executable,"-c",reader,
            checkpoint,original
        ],
        text=True
    ).strip()

    assert updated!=original

    print("PASS: SECOND PROCESS RECOVERED")
    print("UPDATED ROOT:",updated)

    subprocess.run(
        [
            sys.executable,"-c",verifier,
            checkpoint,updated
        ],
        check=True
    )

    print("PROCESSES: 3")
    print("PERSISTENT LEAVES: 100000")
    print("PERSISTENT UPDATES: 10000")
    print("VERDICT: PASS")
