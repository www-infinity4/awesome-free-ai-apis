"""Private POSIX directory. Serialize provisioning and rotation administratively."""
import os
import re
import secrets
import stat
import tempfile
from pathlib import Path

def _publish_no_clobber(tmp, dest):
    # Android/Termux: os.link may not exist. Fall back to O_EXCL copy.
    if hasattr(os, 'link'):
        os.link(tmp, dest)
        return
    fd = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with open(tmp, 'rb') as src:
            while True:
                chunk = src.read(65536)
                if not chunk:
                    break
                os.write(fd, chunk)
        os.fsync(fd)
    finally:
        os.close(fd)


def read_key(path):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    try:
        st=os.fstat(fd)
        if (not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode)!=0o600
                or st.st_uid!=os.geteuid() or st.st_nlink!=1):
            raise ValueError('unsafe credential file')
        value=os.read(fd,65)
        if not re.fullmatch(b'[0-9a-f]{64}',value):
            raise ValueError('invalid credential file')
        return value.decode('ascii')
    finally:
        os.close(fd)

def provision(path,rotate=False):
    path=Path(path)
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    try:
        current=read_key(path)
    except FileNotFoundError:
        if rotate: raise
    else:
        if not rotate: return current
    fd,tmp=tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as f:
            os.fchmod(fd,0o600)
            f.write(secrets.token_hex(32).encode('ascii'))
            f.flush()
            os.fsync(fd)
        read_key(tmp)
        if rotate:
            os.replace(tmp,path)
        else:
            _publish_no_clobber(tmp,path)
            os.unlink(tmp)
        parent=os.open(path.parent,os.O_DIRECTORY|os.O_RDONLY)
        try: os.fsync(parent)
        finally: os.close(parent)
    finally:
        Path(tmp).unlink(missing_ok=True)
    return read_key(path)

def rotate_key(path):
    provision(path,True)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser()
    p.add_argument('--rotate',required=True)
    rotate_key(p.parse_args().rotate)
