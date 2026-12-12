# Omni 289

From the repository root, run either command with Python 3.9 or newer. Both return the same JSON, including both words in the same order. No key, server or package installation is needed for the lookup.

```sh
python scripts/omni289/omni.py smart
python scripts/omni289/omni.py intelligent --grid --packet
```

The first word in each list in [groups.json](groups.json) is its canonical name. Add a group with a unique name and aliases. Matching ignores case and surrounding whitespace. Unknown input fails closed. Words select data only. They never grant access or select a command.

The [source note](../289%20wallah) supplies ten sizes. Cells 0–288 use row-major addresses on a 17×17 grid. Allocation starts at cell 144 and visits square rings outward, breaking ties by row then column. Layer boundaries follow the supplied counts and can split a ring. This is a software layout.

## Python interface

```python
from scripts.omni289.omni import resolve, pack, unpack

packet = pack("intelligent")
packet["records"].reverse()
assert unpack(packet) == resolve("smart")
```

Each record stores a cell address and one UTF-8 byte of the JSON group. Groups can use up to 289 bytes including JSON syntax. SHA-256 detects accidental changes. It provides no secrecy or proof of authorship. No Bubbles account or production service is connected.

## Run the checks

```sh
python scripts/omni289/test_omni.py
python scripts/omni289/run.py
```

The second command runs 20 checks and requires Python 3.10+, openpyxl, cairocffi, system Cairo, Node.js and Bash. It copies reviewed scripts and inputs to a temporary directory, rebuilds pages there, verifies repeatability, renders banners and runs the vortex tools. It uses a sample workbook for the importer and simulated responses for the endpoint checker and API examples. It tests failover by making the first simulated provider unavailable. Results do not establish live provider availability or freshness of committed pages.

The fixed job list excludes prose such as examples/zamcurl.sh and extensionless notes. Review changes before running new code. The temporary directory protects normal outputs from overwriting repository files but does not sandbox untrusted code.
