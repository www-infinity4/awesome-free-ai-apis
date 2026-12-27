#!/usr/bin/env python3
"""BubblesOS phase 2: preserve and verify existing Bubbles memory.

Audited/improved version of the proposed preservation script.
Safe: reads existing repos (git status/rev-parse/bundle only), writes
only inside ~/BubblesOS/backups/<timestamp>/. Executes no repo scripts,
contacts no network, changes no external service, deletes nothing.

Known limit carried from bootstrap: journal timestamps are stored but
not yet inside the hash. Journal v2 will hash ts too; existing entries
stay verifiable under v1 rules.
"""
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
from datetime import datetime
from pathlib import Path

HOME = Path(os.environ.get("HOME", str(Path.home())))
ROOT = Path(os.environ.get("BUBBLES_HOME", str(HOME / "BubblesOS")))
MAX_BUNDLE_BYTES = 512 * 1024 * 1024

KNOWN = [
    "Bubbles-Agent-Workshop", "Bubbles-Cognitive-Automation",
    "Bubbles-Memory-Conversations", "Bubbles-Memory-Index",
    "Bubbles-Memory-People", "Bubbles-Memory-Scripts", "BubblesVault",
    "Builder-Reserve", "C13B0", "QuantaPhi", "c13b0-knowledge",
]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1048576), b""):
            digest.update(chunk)
    return digest.hexdigest()


def git(path: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(path), *args],
        capture_output=True, text=True,
        env={**os.environ, "GIT_OPTIONAL_LOCKS": "0"})


def dir_size(path: Path) -> int:
    total = 0
    for dirpath, _dirs, files in os.walk(path):
        for name in files:
            try:
                total += (Path(dirpath) / name).stat().st_size
            except OSError:
                pass
    return total


def main() -> None:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = ROOT / "backups" / stamp
    (backup / "bundles").mkdir(parents=True, exist_ok=False)
    print("===== BUBBLES PRESERVATION =====")
    usage = shutil.disk_usage(HOME)
    print(f"free space: {usage.free // (1024 * 1024)} MiB")

    # --- consistent SQLite backup + journal verification (v1 rules)
    source = ROOT / "memory" / "bubbles.db"
    target = backup / "bubbles.db"
    with sqlite3.connect(source.as_uri() + "?mode=ro", uri=True) as src:
        with sqlite3.connect(target) as dst:
            src.backup(dst)
    db = sqlite3.connect(target)
    assert db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
    print("PASS: SQLite integrity")
    previous, count = "0" * 64, 0
    for seq, kind, payload, prev, digest in db.execute(
            "SELECT seq,kind,payload_json,prev_hash,hash "
            "FROM journal ORDER BY seq"):
        body = {"seq": seq, "kind": kind,
                "payload": json.loads(payload), "prev": prev}
        expected = hashlib.sha256(
            json.dumps(body, sort_keys=True).encode()).hexdigest()
        if seq != count or prev != previous or digest != expected:
            raise RuntimeError(f"Journal mismatch at {seq}")
        previous, count = digest, count + 1
    db.close()
    if count == 0:
        raise RuntimeError("Journal is empty")
    print("PASS: Journal chain (v1; timestamps not yet hashed)")
    print("Entries:", count)
    print("HEAD:", previous)

    # --- existing components: known names + discovered top-level repos
    candidates = {name: HOME / name for name in KNOWN}
    for child in sorted(HOME.iterdir()):
        if child.is_dir() and (child / ".git").exists():
            candidates.setdefault(child.name, child)
    candidates["BubblesOS"] = ROOT

    inventory = []
    print("===== EXISTING COMPONENTS =====")
    for name, path in sorted(candidates.items()):
        if not path.is_dir():
            continue
        record = {"name": name, "present": True,
                  "size_bytes": dir_size(path)}
        top = git(path, "rev-parse", "--show-toplevel")
        is_repo = (top.returncode == 0
                   and Path(top.stdout.strip()).resolve() == path.resolve())
        if is_repo:
            head = git(path, "rev-parse", "HEAD")
            branch = git(path, "branch", "--show-current")
            status = git(path, "status", "--porcelain")
            remotes = git(path, "remote")
            record.update({
                "type": "git",
                "commit": head.stdout.strip() if head.returncode == 0 else None,
                "branch": branch.stdout.strip() or None,
                "changed_items": (len(status.stdout.splitlines())
                                  if status.returncode == 0 else None),
                # Count only: remote URLs can embed credentials.
                "remote_count": len(remotes.stdout.splitlines()),
            })
            if status.returncode == 0 and status.stdout:
                (backup / f"{name}.status.txt").write_text(status.stdout)
            if record["commit"] and record["size_bytes"] <= MAX_BUNDLE_BYTES:
                bundle = backup / "bundles" / f"{name}.bundle"
                made = git(path, "bundle", "create", str(bundle), "--all")
                if made.returncode == 0 and bundle.exists():
                    record["bundle"] = bundle.name
                    record["bundle_sha256"] = sha256_file(bundle)
                else:
                    record["bundle_error"] = made.stderr.strip()[-200:]
            elif record["commit"]:
                record["bundle_skipped"] = "over 512 MiB; needs its own plan"
            print(f"FOUND: {name} git {record['commit']} "
                  f"changed={record['changed_items']} "
                  f"size={record['size_bytes'] // 1024} KiB "
                  f"bundle={'yes' if 'bundle' in record else 'no'}")
        else:
            record["type"] = "directory"
            print(f"FOUND: {name} (directory) "
                  f"size={record['size_bytes'] // 1024} KiB")
        inventory.append(record)

    (backup / "inventory.json").write_text(json.dumps(inventory, indent=2))
    print("===== RECOVERY RECEIPT =====")
    print("Database SHA256:", sha256_file(target))
    print("Components found:", len(inventory))
    print("Git bundles created:",
          sum(1 for r in inventory if "bundle" in r))
    print("Backup directory:", backup)
    print("External services changed: NONE")
    print("===== PRESERVATION COMPLETE =====")


if __name__ == "__main__":
    main()
