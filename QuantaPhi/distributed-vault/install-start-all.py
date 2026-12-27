#!/usr/bin/env python3
"""Guarded update of the owner's existing C13B0-START-ALL.sh.

Does not modify the start-all shell alias/command, run services, download
packages, change credentials or overwrite an unknown owner modification.
"""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

ORIGINAL_SHA256 = '05e762fcdfd269816a37b11edefbefa8d7c51fdb8c811991d40b9cc1c058e72e'
FILES = ('start-all.py', 'local-workloads.py')


class Blocked(RuntimeError):
    pass


def digest(data):
    return hashlib.sha256(data).hexdigest()


def regular(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise Blocked('private_regular_file_required')


def directory(path):
    if not path.exists():
        path.mkdir(mode=0o700,parents=True)
    info = path.lstat()
    if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise Blocked('private_directory_required')


def create(path, data, mode=0o600):
    if path.exists() or path.is_symlink():
        regular(path)
        if path.read_bytes() != data:
            raise Blocked('existing_install_file_mismatch')
        return
    fd = os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,mode)
    with os.fdopen(fd,'wb') as output:
        output.write(data)
        output.flush()
        os.fsync(output.fileno())


def replace(path, data, mode=0o600):
    fd, temp = tempfile.mkstemp(prefix='install.',dir=path.parent)
    try:
        os.fchmod(fd,mode)
        with os.fdopen(fd,'wb') as output:
            output.write(data)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temp,path)
        fd = os.open(path.parent,os.O_RDONLY|os.O_DIRECTORY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
    finally:
        if os.path.exists(temp):
            os.unlink(temp)


def install(home=None, rollback=False):
    os.umask(0o077)
    home = Path(home or Path.home())
    target = home / 'C13B0-START-ALL.sh'
    # Require the original launcher. This is an update, not another service
    # installer or an assumption that an unknown phone has no existing work.
    if not target.exists():
        raise Blocked('existing_C13B0_launcher_required')
    regular(target)
    before = target.read_bytes()
    before_sha = digest(before)
    root = home / '.infinity'
    state = root / 'start-all'
    directory(root)
    directory(state)
    lock_fd = os.open(state / 'start.lock',os.O_RDWR|os.O_CREAT|os.O_NOFOLLOW,0o600)
    try:
        regular(state / 'start.lock')
        try:
            fcntl.flock(lock_fd,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:
            raise Blocked('existing_startup_in_progress') from None
        receipt_path = state / 'installed.json'
        receipt = None
        if receipt_path.exists():
            regular(receipt_path)
            receipt = json.loads(receipt_path.read_text())
        recognized = before_sha == ORIGINAL_SHA256 or receipt and before_sha == receipt.get('launcherSha256')
        if not recognized:
            raise Blocked('unknown_existing_launcher_preserved')
        if rollback:
            if not receipt or before_sha != receipt.get('launcherSha256'):
                raise Blocked('installed_launcher_required_for_rollback')
            backup = Path(receipt['backup'])
            if backup.parent != state / 'backups':
                raise Blocked('verified_backup_required')
            regular(backup)
            original = backup.read_bytes()
            if digest(original) != receipt.get('previousSha256'):
                raise Blocked('backup_checksum_mismatch')
            replace(target,original,0o700)
            return {'state':'rolled_back','servicesRestarted':False,'helperFilesPreserved':True}
        sources = {name:Path(__file__).with_name(name).read_bytes() for name in FILES}
        bundle = digest(b''.join(name.encode()+b'\0'+sources[name] for name in FILES))
        destination = state / 'source' / bundle
        directory(state / 'source')
        directory(destination)
        for name,data in sources.items():
            compile(data,name,'exec')
            create(destination/name,data)
        wrapper = ('#!/data/data/com.termux/files/usr/bin/bash\nset -eu\nset +x\numask 077\ncd "$HOME"\n'
                   'exec python3 "$HOME/.infinity/start-all/source/'+bundle+'/start-all.py" "$@"\n').encode()
        if before == wrapper:
            return {'state':'already_installed','launcher':str(target),'backup':receipt['backup'],'servicesRestarted':False}
        backups = state / 'backups'
        directory(backups)
        backup = backups / ('C13B0-START-ALL.'+before_sha+'.sh')
        create(backup,before,0o700)
        if target.read_bytes() != before:
            raise Blocked('owner_launcher_changed_during_install')
        replace(target,wrapper,0o700)
        receipt = {'format':'c13b0-start-all-install/v1','launcherSha256':digest(wrapper),
                   'previousSha256':before_sha,'backup':str(backup),
                   'bundleSha256':bundle,'servicesRestarted':False,
                   'watchAdoptionVerified':False,'startAllCommandVerified':False}
        replace(receipt_path,(json.dumps(receipt,sort_keys=True)+'\n').encode())
        return {'state':'installed','launcher':str(target),'backup':str(backup),'servicesRestarted':False,
                'watchAdoptionVerified':False,'startAllCommandVerified':False}
    finally:
        os.close(lock_fd)


if __name__ == '__main__':
    try:
        if len(sys.argv)>2 or len(sys.argv)==2 and sys.argv[1]!='--rollback':
            raise Blocked('usage_install_or_rollback')
        print(json.dumps(install(rollback='--rollback' in sys.argv)),flush=True)
    except Blocked as error:
        print(json.dumps({'state':'blocked','reason':str(error)}),flush=True)
        raise SystemExit(1)
    except Exception:
        print(json.dumps({'state':'blocked','reason':'installation_unverified_existing_files_preserved'}),flush=True)
        raise SystemExit(1)
