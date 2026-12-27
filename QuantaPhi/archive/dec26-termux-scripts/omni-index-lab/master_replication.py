import sqlite3
import pathlib
import master_red_neon as m
import master_hydrogen_tree as h

def fingerprint_file(path):
    previous = m.DATABASE
    try:
        m.DATABASE = str(path)
        return h.fingerprint()
    finally:
        m.DATABASE = previous

def replicate(source,destination):

    source = pathlib.Path(source).resolve()
    destination = pathlib.Path(destination).resolve()

    if source == destination:
        raise ValueError("Identical paths")

    if destination.exists():
        raise FileExistsError(destination)

    original = fingerprint_file(source)

    src = sqlite3.connect(
        source.as_uri()+"?mode=ro",uri=True
    )

    try:
        dst = sqlite3.connect(destination)
        try:
            src.backup(dst)
        finally:
            dst.close()
    finally:
        src.close()

    copied = fingerprint_file(destination)

    if copied != original:
        raise ValueError("Replication mismatch")

    return copied

def recover(backup,destination,trusted):

    if fingerprint_file(backup)!=trusted:
        raise ValueError("Untrusted backup")

    result = replicate(backup,destination)

    if result != trusted:
        raise ValueError("Recovery mismatch")

    return result
