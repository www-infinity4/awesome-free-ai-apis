"""Run the trusted on-phone Script 140 modules in a short-lived Python child."""
from contextlib import redirect_stdout, redirect_stderr
import importlib
import json
import os
from pathlib import Path
import sqlite3
import sys

from recall import respond, result, BadInput


def read_only(lab):
    # Guard rails for the known Python modules. This is not an OS-level sandbox.
    original = sqlite3.connect

    def connect(database, *args, **kw):
        name = os.fsdecode(database)
        if name.startswith("file:"):
            from urllib.parse import unquote
            name = unquote(name[5:].split("?", 1)[0])
        path = Path(name).resolve(strict=True)
        if not path.is_relative_to(lab) or not path.is_file():
            raise PermissionError
        kw.update(uri=True)
        db = original(path.as_uri() + "?mode=ro", *args, **kw)
        db.execute("PRAGMA query_only=ON")
        db.set_authorizer(lambda code, *_: sqlite3.SQLITE_DENY if code in (
            sqlite3.SQLITE_ATTACH, sqlite3.SQLITE_DETACH) else sqlite3.SQLITE_OK)
        return db

    sqlite3.dbapi2.connect = sqlite3.connect = connect

    def deny(event, args):
        if (event.startswith(("socket.", "subprocess.", "ctypes.", "os.exec", "os.spawn",
                              "os.posix_spawn", "os.fork", "os.system", "os.startfile"))
                or event in {"os.remove", "os.mkdir", "os.rmdir", "os.link", "os.symlink",
                             "os.truncate", "os.rename", "os.chmod", "os.chown", "os.utime",
                             "sqlite3.enable_load_extension", "sqlite3.load_extension"}):
            raise PermissionError
        if event == "open":
            _, _, flags = args
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_TRUNC):
                raise PermissionError

    sys.addaudithook(deny)


def worker():
    req = json.loads(sys.stdin.buffer.read(16385))
    lab = Path.home().resolve() / "omni-index-lab"
    if lab.is_symlink() or not (lab / "bubbles_unified.py").is_file():
        raise FileNotFoundError
    os.chdir(lab)
    sys.dont_write_bytecode = True
    # Silence import banners, diagnostics and accidental prints from existing modules.
    with open(os.devnull, "w") as quiet, redirect_stdout(quiet), redirect_stderr(quiet):
        read_only(lab)
        sys.path.insert(0, str(lab))
        modules = []
        for name in ("natural_recall", "document_recall", "purpose_indexxer", "answer_constructor"):
            if (lab / (name + ".py")).resolve().parent != lab:
                raise PermissionError
            m = importlib.import_module(name)
            if Path(m.__file__).resolve() != lab / (name + ".py"):
                raise ImportError
            modules.append(m)
        try:
            response = respond(req["question"], req.get("prior", ""), *modules)
        except BadInput:
            response = result("invalid_input", "Use a short, single-line question without commands or secrets.")
    print(json.dumps(response, ensure_ascii=True))
