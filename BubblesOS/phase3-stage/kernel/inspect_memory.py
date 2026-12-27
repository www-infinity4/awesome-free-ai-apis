"""Read-only inventory: no symlink traversal, no repo program execution or content output."""
import argparse
import hashlib
import json
import os
import stat
from pathlib import Path

NAMES=('Bubbles-Agent-Workshop','Bubbles-Cognitive-Automation','Bubbles-Memory-Conversations','Bubbles-Memory-Index','Bubbles-Memory-People','Bubbles-Memory-Scripts','BubblesVault','Builder-Reserve','C13B0','QuantaPhi','c13b0-knowledge')
EXT={'.txt','.md','.json','.jsonl','.csv','.sqlite','.db','.py','.js','.ts','.html','.zip'}
SKIP={'.git','.ssh','.config','node_modules','local-auth','__pycache__','backups','.env'}

def digest(path,limit=32*1024*1024):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        s=os.fstat(f.fileno())
        if not stat.S_ISREG(s.st_mode) or s.st_size>limit: return None,'skipped_type_or_size'
        h=hashlib.sha256(); total=0
        while True:
            data=f.read(1024*1024)
            if not data: break
            total+=len(data)
            if total>limit: return None,'grew_beyond_limit'
            h.update(data)
        e=os.fstat(f.fileno())
        if (s.st_size,s.st_mtime_ns,s.st_ctime_ns)!=(e.st_size,e.st_mtime_ns,e.st_ctime_ns) or total!=s.st_size: return None,'changed_during_read'
        return h.hexdigest(),'hashed'

def inspect(home):
    for name in NAMES:
        root=home/name
        if root.is_symlink() or not root.is_dir():
            yield {'component':name,'state':'missing_or_symlink'}; continue
        count=0; truncated=False; errors=0; scanned=0
        def onerror(_):
            nonlocal errors
            errors+=1
        for base,dirs,files in os.walk(root,followlinks=False,onerror=onerror):
            dirs[:]=sorted(d for d in dirs if not d.startswith('.') and d not in SKIP and not (Path(base)/d).is_symlink())
            scanned+=len(files)+len(dirs)+1
            if scanned>20000: truncated=True; break
            for file in sorted(files):
                p=Path(base)/file
                if file.startswith('.') or file in SKIP or p.suffix.lower() not in EXT or any(x in file.lower() for x in ('secret','credential','password','token','private','key','wallet')): continue
                if count>=5000: truncated=True; break
                count+=1
                try:
                    h,state=digest(p)
                except OSError: h,state=None,'unreadable'
                # Relative path is represented by a digest, not printed verbatim.
                yield {'component':name,'path_hash':hashlib.sha256(os.fsencode(p.relative_to(root))).hexdigest(),'sha256':h,'state':state}
            if truncated: break
        yield {'component':name,'state':'inventory','candidates':count,'truncated':truncated,'walk_errors':errors}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--home',type=Path,default=Path.home()); a=p.parse_args()
    for row in inspect(a.home): print(json.dumps(row,sort_keys=True))
if __name__=='__main__': main()
