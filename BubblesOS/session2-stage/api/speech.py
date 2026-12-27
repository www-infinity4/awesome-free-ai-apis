"""Rank local notes. An optional cooperative adviser has no command channel."""
import copy
import queue
import re
import threading
import unicodedata
from collections import Counter
from kernel.gates import authorize, commit
from kernel.journal_v2 import parse, sha

_slot=threading.BoundedSemaphore(1)

def terms(text):
    return Counter(re.findall(r'[^\W_]+',unicodedata.normalize('NFKC',text).casefold()))

def search(j,q):
    wanted=set(terms(q))
    if not wanted: return []
    with j.tx() as c:
        rows=j.rows(c)
        j.verify_rows(rows)
    found={}
    for r in rows:
        if r['version']!=2 or r['kind']!='memory.note': continue
        p=parse(r['payload_json'])
        text=p.get('text') if isinstance(p,dict) else None
        if not isinstance(text,str) or not text: continue
        counts=terms(text)
        hit=wanted.intersection(counts)
        if not hit: continue
        score=1000*len(hit)+10*sum(min(3,counts[t]) for t in hit)
        digest=sha(text)
        found[digest]=dict(hash=digest,text=text,source='journal:memory.note',
                           seq=r['seq'],row_hash=r['hash'],score=score,
                           trust='unverified journal data')
    return sorted(found.values(),key=lambda x:(x['score'],x['seq']),reverse=True)[:20]

def consult(adviser,request):
    if not _slot.acquire(blocking=False): return 'busy',None
    result=queue.Queue(1)
    def worker():
        status,text='invalid',None
        try:
            reply=adviser(copy.deepcopy(request))
            if type(reply) is dict and reply.get('status')=='rate_limited':
                status='rate_limited'
            elif (type(reply) is dict and set(reply)=={'status','text'}
                  and reply['status']=='ok' and type(reply['text']) is str
                  and 0<len(reply['text'])<=2000):
                reply['text'].encode('utf-8')
                status,text='proposal',reply['text']
        except TimeoutError: status='timeout'
        except Exception: status='failed'
        finally:
            _slot.release()
            result.put((status,text))
    try:
        threading.Thread(target=worker,daemon=True).start()
    except RuntimeError:
        _slot.release()
        return 'failed',None
    try: return result.get(timeout=request['timeout_ms']/1000)
    except queue.Empty: return 'timeout',None

def speak(j,principal,message,adviser=None,*,approved=False,timeout_ms=500):
    # Handler already checked green chat.read. Also protect direct calls.
    if principal.role!='owner': raise PermissionError('owner only')
    if type(timeout_ms) is not int or not 1<=timeout_ms<=2000:
        raise ValueError('invalid deadline')
    if type(message) is not str or not 1<=len(message)<=200:
        raise ValueError('invalid message')
    matches=search(j,message)
    out=dict(mode='retrieval_only',matches=matches,adviser='absent',
             answer='Local journal retrieval only.' if matches else 'No local matches.')
    if adviser is None: return out
    if not authorize(j,principal,'purple','adviser.ask',approved=approved):
        out['adviser']='denied'
        return out
    notes=[dict(seq=m['seq'],source=m['source'],row_hash=m['row_hash'],
                excerpt=m['text'][:500]) for m in matches[:5]]
    request=dict(version=1,task='propose',message=message,notes=notes,timeout_ms=timeout_ms)
    status,text=consult(adviser,request)
    out['adviser']=status
    if status=='proposal':
        out['proposal']=dict(text=text,digest=sha(text),source='unverified adviser',
                             accepted=False)
    return out

def accept(j,principal,text,reviewed_digest,*,approved=False):
    if type(text) is not str or not 1<=len(text)<=2000 or sha(text)!=reviewed_digest:
        raise ValueError('review mismatch')
    return commit(j,principal,'green','proposal.accept','proposal.accepted',
                  dict(digest=reviewed_digest),approved=approved)
