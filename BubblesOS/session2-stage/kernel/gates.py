"""Policy boundary for cooperative, authenticated application callers."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Principal:
    role: str  # assigned by trusted local authentication, never request JSON

POLICY={
    'purple': {'import.memory','import.journal','adviser.ask'},
    'orange': {'export.memory','export.journal'},
    'green': {'chat.read','ticket.create','ticket.read','journal.append','pair.request','pair.approve','proposal.accept'},
    'pink': {'audit.read','memory.search','journal.head'},
    'white': {'health.read','defense.check'},
    'black': set(),
}

def decision(principal,gate,action,*,approved=False):
    # Only fixed strings reach the audit journal; never store untrusted content.
    role=principal.role if isinstance(principal,Principal) and principal.role in {'owner','auditor','guest','black'} else 'unknown'
    g=gate if isinstance(gate,str) and gate in POLICY else 'unknown'
    known={a for actions in POLICY.values() for a in actions}
    a=action if isinstance(action,str) and action in known else 'unknown'
    allowed=False
    if role not in {'black','unknown'} and a in POLICY.get(g,set()):
        if role=='owner':
            allowed=g not in {'purple','orange'} or approved is True
            if a in ('pair.approve','proposal.accept'): allowed=approved is True
        elif role=='auditor': allowed=g=='pink' and a=='audit.read'
        elif role=='guest': allowed=g=='white' and a=='health.read'
    return dict(role=role,gate=g,action=a,allowed=allowed)

def authorize(journal,principal,gate,action,*,approved=False):
    d=decision(principal,gate,action,approved=approved)
    if not (d['allowed'] and action=='health.read'):
        journal.append('gate.decision',d)
    return d['allowed']

def require(journal,principal,gate,action,**kwargs):
    if not authorize(journal,principal,gate,action,**kwargs):
        raise PermissionError('gate denied')

EFFECTS={
    ('green','journal.append'):{'memory.note','owner.note'},
    ('green','ticket.create'):{'ticket.created'},
    ('green','proposal.accept'):{'proposal.accepted'},
    ('orange','export.journal'):{'external.intent'},
    ('purple','import.journal'):{'external.intent'},
}

def commit(journal,principal,gate,action,kind,payload,*,approved=False):
    def write(c,state):
        d=decision(principal,gate,action,approved=approved)
        if kind not in EFFECTS.get((d['gate'],d['action']),()):
            d['allowed']=False
        journal._next(c,state,'gate.decision',d)
        if d['allowed']:
            return journal._next(c,state,kind,payload)
    result=journal._run(write)
    if result is None:
        raise PermissionError('gate denied')
    return result
