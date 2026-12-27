"""Consistent database backup, verified before publishing; never overwrites."""
import argparse
import os
import sqlite3
import tempfile
from contextlib import closing
from pathlib import Path
from kernel.journal_v2 import Journal, canonical

def copy_verified(source,dest):
    source=Path(source).resolve(); dest=Path(dest).absolute()
    if not source.is_file() or dest.exists() or dest.is_symlink(): raise ValueError('source missing or destination exists')
    dest.parent.mkdir(parents=True,mode=0o700,exist_ok=True)
    fd,tmp=tempfile.mkstemp(prefix='.backup-',dir=dest.parent); os.close(fd)
    try:
        with closing(sqlite3.connect(source.as_uri()+'?mode=ro',uri=True)) as a, closing(sqlite3.connect(tmp)) as b:
            a.backup(b); b.execute('PRAGMA journal_mode=DELETE')
        receipt=Journal(tmp).verify()
        with open(tmp,'rb') as f: os.fsync(f.fileno())
        os.link(tmp,dest) # atomic no-clobber on private Termux filesystem
        dirfd=os.open(dest.parent,os.O_RDONLY)
        try: os.fsync(dirfd)
        finally: os.close(dirfd)
        return receipt
    finally: os.unlink(tmp)

def main():
    os.umask(0o077); p=argparse.ArgumentParser(); p.add_argument('source'); p.add_argument('dest'); a=p.parse_args(); print(canonical(copy_verified(a.source,a.dest)))
if __name__=='__main__': main()
