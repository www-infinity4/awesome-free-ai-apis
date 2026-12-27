"""Bind a reviewed history map to both sealed ledger snapshots."""
import json, os
from pathlib import Path
from rebuild import ROOT, digest, readonly, require, ident, unique
from credits import label

def reconcile(plan,root=ROOT):
    sources=plan['sources']
    require(set(sources)=={'infinity-ledger','starquest-ledger'},'both ledgers required')
    require(plan['reviewed'] is True and label(plan['operation']) and label(plan['owner']),
            'review identity and mappings')
    events=set()
    for kind,spec in sources.items():
        import re
        require(re.fullmatch('[0-9a-f]{64}',spec['manifest']) and spec['history'],'missing map')
        p=root/kind/spec['manifest']/'snapshot.sqlite'
        require(digest(p)==spec['snapshot'],'snapshot seal')
        db=readonly(p)
        try:
            for t,c in spec['history'].items():
                require(db.execute('select 1 from s4_done where name=?',(t,)).fetchone(),'table incomplete')
                require(c in [r[1] for r in db.execute('pragma table_info('+ident(t)+')')],'event column')
                for event, in db.execute('select '+ident(c)+' from '+ident(t)):
                    require(label(event),'need canonical text event IDs')
                    events.add(event)
        finally:
            db.close()
    return dict(operation=plan['operation'],owner=plan['owner'],floor=plan['floor'],
                prior=sorted(events),reconciled=True,sources=sources)

if __name__=='__main__':
    os.umask(0o077)
    src=Path(input('Reviewed history map: '))
    result=reconcile(json.loads(src.read_bytes(),object_pairs_hook=unique))
    out=ROOT/(result['operation']+'.baseline.json')
    with out.open('x') as f:
        json.dump(result,f)
    print(out)
