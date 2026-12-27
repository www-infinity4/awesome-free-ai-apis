import ast
import sqlite3
import subprocess
import hashlib
import time
from pathlib import Path

db = sqlite3.connect("build_registry.db")

roots = [
    Path.home() / "QuantaPhi",
    Path.home() / "BubblesOS",
    Path.home() / "omni-index-lab"
]

def examine(node):

    body = list(node.body)

    if body and isinstance(body[0],ast.Expr):
        value = body[0].value
        if isinstance(value,ast.Constant):
            if isinstance(value.value,str):
                body = body[1:]

    if not body:
        return "Empty implementation"

    if len(body)==1:

        statement = body[0]

        if isinstance(statement,ast.Pass):
            return "Pass-only implementation"

        if isinstance(statement,ast.Expr):
            if isinstance(statement.value,ast.Constant):
                if statement.value.value is Ellipsis:
                    return "Placeholder implementation"

        if isinstance(statement,ast.Raise):

            target = statement.exc

            if isinstance(target,ast.Call):
                target = target.func

            if isinstance(target,ast.Name):
                if target.id=="NotImplementedError":
                    return "Explicitly unimplemented"

    return None

start = time.monotonic()
scanned = 0
functions = 0
discovered = 0

for root in roots:

    if not root.is_dir():
        continue

    if root.name=="omni-index-lab":
        files = list(root.glob("*.py"))
    else:
        result = subprocess.run(
            ["git","ls-files","-z","--","*.py"],
            cwd=root,
            capture_output=True,
            timeout=30
        )

        files = [
            root / name
            for name in result.stdout.decode(
                errors="replace"
            ).split("\0") if name
        ]

    print("\nREPOSITORY:",root.name)

    for path in files:

        try:
            if path.is_symlink():
                continue

            if not path.resolve().is_relative_to(
                root.resolve()
            ):
                continue

            if any(word in str(path).lower()
                for word in [
                    "secret","credential","token",
                    "password","private",".env"
                ]):
                continue

            if path.stat().st_size>500000:
                continue

            tree = ast.parse(
                path.read_text(errors="replace")
            )

        except (OSError,SyntaxError,ValueError):
            continue

        scanned += 1

        for node in ast.walk(tree):

            if not isinstance(node,(
                ast.FunctionDef,
                ast.AsyncFunctionDef
            )):
                continue

            functions += 1

            issue = examine(node)

            if not issue:
                continue

            name = str(path.relative_to(root))

            observation = (
                node.name+": "+issue
            )

            ident = hashlib.sha256(
                (str(root)+name+
                 str(node.lineno)+observation).encode()
            ).hexdigest()

            priority = (
                10 if "avatar" in name.lower()
                else 5
            )

            cursor = db.execute("""
                INSERT OR IGNORE
                INTO engineering_tasks
                VALUES(?,?,?,?,?,?,?)
            """,(
                ident,str(root),name,
                node.lineno,observation,
                priority,"investigate"
            ))

            if cursor.rowcount:
                discovered += 1
                print("CANDIDATE:",name,
                      node.lineno,observation)

    db.commit()

print("\n=== STRUCTURAL INVESTIGATION ===")
print("FILES EXAMINED:",scanned)
print("FUNCTIONS EXAMINED:",functions)
print("NEW CANDIDATES:",discovered)
print("SECONDS:",round(time.monotonic()-start,2))
print("INTEGRITY:",db.execute(
    "PRAGMA quick_check"
).fetchone()[0])
print("SOURCE FILES MODIFIED: 0")

db.close()
