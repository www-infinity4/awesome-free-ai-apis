"""Policy boundary for cooperative, authenticated application callers."""
from dataclasses import dataclass
import re

@dataclass(frozen=True)
class Principal:
    role: str  # assigned by trusted local authentication, never request JSON

POLICY={
    'purple': {'import.memory','import.journal'},
    'orange': {'export.memory','export.journal'},
    'green': {'chat.read','ticket.create','ticket.read','journal.append','pair.request','pair.approve'},
    'pink': {'audit.read','memory.search','journal.head'},
    'white': {'health.read','defense.check'},
    'black': set(),
}

def authorize(journal,principal,gate,action,*,approved=False):
    # Only fixed strings reach the audit journal; never store untrusted content.
    role=principal.role if isinstance(principal,Principal) and principal.role in {'owner','auditor','guest','black'} else 'unknown'
    g=gate if isinstance(gate,str) and gate in POLICY else 'unknown'
    known={a for actions in POLICY.values() for a in actions}
    a=action if isinstance(action,str) and action in known else 'unknown'
    allowed=False
    if role not in {'black','unknown'} and a in POLICY.get(g,set()):
        if role=='owner':
            allowed=g not in {'purple','orange'} or approved is True
            if a=='pair.approve': allowed=approved is True
        elif role=='auditor': allowed=g=='pink' and a=='audit.read'
        elif role=='guest': allowed=g=='white' and a=='health.read'
    journal.append('gate.decision',{'role':role,'gate':g,'action':a,'allowed':allowed})
    return allowed

def require(journal,principal,gate,action,**kwargs):
    if not authorize(journal,principal,gate,action,**kwargs): raise PermissionError('gate denied')
