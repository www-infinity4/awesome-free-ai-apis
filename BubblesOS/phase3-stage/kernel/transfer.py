"""Manual, owner-reviewed journal transfer. Separate audit chain avoids sync forks."""
import argparse
import os
from pathlib import Path
from kernel.journal_v2 import Journal, canonical, parse
from kernel.gates import Principal, require

def transfer(source,audit,operation,path,head,approved):
    j=Journal(source); log=Journal(audit)
    if j.path==log.path or (j.path.exists() and log.path.exists() and os.path.samefile(j.path,log.path)): raise ValueError('audit must be separate')
    log.initialize()
    if operation=='export':
        require(log,Principal('owner'),'orange','export.journal',approved=approved)
        batch=j.export_after(head)
        with open(path,'x',encoding='utf-8') as f: f.write(canonical(batch)); f.flush(); os.fsync(f.fileno())
        result={'head':batch['head'],'entries':len(batch['entries']),'more':batch['more']}
    elif operation=='import':
        require(log,Principal('owner'),'purple','import.journal',approved=approved)
        with open(path,encoding='utf-8') as f:
            data=f.read(100_000_001)
        if len(data)>100_000_000: raise ValueError('batch too large')
        result=j.import_after(parse(data),head)
    else: raise ValueError('unknown operation')
    log.append('transfer.completed',{'operation':operation,'head':result['head']})
    return result

def main():
    os.umask(0o077); p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--audit',default='journal/transfer-audit.db'); p.add_argument('--approve',action='store_true'); p.add_argument('operation',choices=['export','import']); p.add_argument('path'); p.add_argument('head'); a=p.parse_args(); print(canonical(transfer(a.db,a.audit,a.operation,a.path,a.head,a.approve)))
if __name__=='__main__': main()
