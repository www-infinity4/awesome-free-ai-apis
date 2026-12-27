"""Owner-reviewed external operations with a separate recovery journal."""
import argparse
import os
import uuid
from kernel.journal_v2 import Journal, canonical, parse, sha, valid_hash
from kernel.gates import Principal, commit

def pending(log):
    outstanding={}
    seen=set()
    with log.tx() as c:
        rows=log.rows(c)
        log.verify_rows(rows)
    for r in rows:
        if r['version']!=2 or r['kind'] not in ('external.intent','external.completed'):
            continue
        p=parse(r['payload_json'])
        ident=p['id']
        if r['kind']=='external.intent':
            if ident in seen: raise ValueError('duplicate intent')
            seen.add(ident)
            outstanding[ident]=p
        elif ident not in outstanding or outstanding[ident]['operation']!=p['operation']:
            raise ValueError('unmatched completion')
        else:
            del outstanding[ident]
    return outstanding

def external(log,operation,descriptor,effect,approved):
    gate={'export':'orange','import':'purple'}[operation]
    ident=uuid.uuid4().hex
    intent=dict(id=ident,operation=operation,descriptor=descriptor)
    commit(log,Principal('owner'),gate,operation+'.journal','external.intent',
           intent,approved=approved)
    result=effect(ident)
    log.append('external.completed',dict(id=ident,operation=operation,head=result['head']))
    return result

def transfer(source,audit,operation,path,head,approved):
    j=Journal(source)
    log=Journal(audit)
    if j.path==log.path or (j.path.exists() and log.path.exists() and os.path.samefile(j.path,log.path)):
        raise ValueError('audit must be separate')
    if not valid_hash(head): raise ValueError('invalid head')
    log.initialize()
    desc=dict(head=head,target=sha(canonical([str(j.path),os.path.abspath(path)])))
    if any(p['descriptor']==desc and p['operation']==operation for p in pending(log).values()):
        raise ValueError('reconcile outstanding intent')
    def perform(ident):
        if operation=='export':
            batch=j.export_after(head)
            with open(path,'x',encoding='utf-8') as f:
                f.write(canonical(batch))
                f.flush()
                os.fsync(f.fileno())
            return dict(head=batch['head'],entries=len(batch['entries']),more=batch['more'])
        with open(path,encoding='utf-8') as f:
            data=f.read(100_000_001)
        if len(data)>100_000_000: raise ValueError('batch too large')
        return j.import_after(parse(data),head)
    return external(log,operation,desc,perform,approved)

def main():
    os.umask(0o077); p=argparse.ArgumentParser(); p.add_argument('--db',required=True); p.add_argument('--audit',default='journal/transfer-audit.db'); p.add_argument('--approve',action='store_true'); p.add_argument('operation',choices=['export','import']); p.add_argument('path'); p.add_argument('head'); a=p.parse_args(); print(canonical(transfer(a.db,a.audit,a.operation,a.path,a.head,a.approve)))
if __name__=='__main__': main()
