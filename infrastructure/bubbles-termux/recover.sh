#!/data/data/com.termux/files/usr/bin/bash
set -euo pipefail
umask 077
ROOT="$HOME/omni-index-lab"
REPO="www-infinity4/awesome-free-ai-apis"
REF="ffc000fe7be7d71cb25929fa18276f3d994a8741"
PREFIX_PATH="infrastructure/bubbles-termux"
mkdir -p "$ROOT"
cd "$ROOT"
BACKUP="$HOME/.bubbles-recovery/$(date +%Y%m%d-%H%M%S)-$$"
mkdir -p "$BACKUP/source" "$BACKUP/download"
# Keep local source only; never upload it or copy memory databases.
python - "$BACKUP/source" <<'PY'
import pathlib, shutil, sys
root=pathlib.Path.cwd()
dest=pathlib.Path(sys.argv[1])
for p in root.iterdir():
    if p.is_file() and not p.is_symlink() and p.suffix in {".py",".sh",".mjs",".java"}:
        shutil.copy2(p,dest/p.name)
print("Local source backup:",dest)
PY
files=(synthesis_engine.py synthesis_router.py component_runtime.py runtime_router.py compound_execution.py)
for name in "${files[@]}"; do
    if [ -s "$ROOT/$name" ]; then
        echo "PRESERVED $name"
        continue
    fi
    if [ -e "$ROOT/$name" ] || [ -L "$ROOT/$name" ]; then
        echo "BLOCKED existing empty file or symlink: $name"
        exit 1
    fi
    curl -fLsS --retry 2 --max-time 60 "https://raw.githubusercontent.com/$REPO/$REF/$PREFIX_PATH/$name" -o "$BACKUP/download/$name"
    python -m py_compile "$BACKUP/download/$name"
    cp -n "$BACKUP/download/$name" "$ROOT/$name"
    echo "RESTORED $name"
done
python - "$BACKUP" <<'PY'
import ast, hashlib, json, pathlib, sys
root=pathlib.Path.cwd()
names=["synthesis_engine.py","synthesis_router.py","component_runtime.py","runtime_router.py","compound_execution.py","intent_execution.py","bubbles_execution.py","answer_constructor.py","guido/guido_pq_bootstrap.py"]
receipt={}
for name in names:
    p=root/name
    if not p.is_file():
        receipt[name]={"status":"missing"}
        continue
    raw=p.read_bytes()
    try:
        ast.parse(raw,filename=name)
        status="syntax_pass"
    except SyntaxError:
        status="syntax_fail"
    receipt[name]={"status":status,"sha256":hashlib.sha256(raw).hexdigest()}
    print(status.upper(),name)
path=pathlib.Path(sys.argv[1])/"receipt.json"
path.write_text(json.dumps(receipt,indent=2)+"\n")
print("Receipt:",path)
if any(x["status"]!="syntax_pass" for x in receipt.values()):
    sys.exit("INCOMPLETE: missing or invalid dependency; existing files preserved")
PY
python -u component_runtime.py
python -u intent_execution.py
echo "RECOVERY CHECKS PASSED"
echo "Start with: cd ~/omni-index-lab && python -u bubbles_execution.py"
