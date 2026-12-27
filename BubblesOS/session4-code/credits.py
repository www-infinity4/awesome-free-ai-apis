"""Private staging journal. One pinned operation per file."""
import getpass, hmac, json, os, re, sys, sqlite3
from rebuild import ROOT, connect, require, unique

def canonical(data):
    return json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()

def tag(key,data):
    return hmac.digest(key,canonical(data),'sha256').hex()

def label(v):
    return type(v)==str and re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',v) is not None

def setup(path,key,operation,owner,floor,prior):
    require(len(key)>=32 and label(owner) and label(operation),'identity')
    require(type(floor)==int and floor>=0 and all(label(x) for x in prior),'baseline')
    path.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with path.open('xb'):
        pass
    db=connect(path)
    try:
        with db:
            db.execute('begin immediate')
            db.execute('create table config(op,owner,floor,k)')
            db.execute('insert into config values(?,?,?,?)',(operation,owner,floor,tag(key,'binding')))
            db.execute('create table seen(event text primary key)')
            db.executemany('insert into seen values(?)',((e,) for e in prior))
            db.execute('create table credits(event text primary key,seq integer unique,kind,beneficiary,amount,proof unique)')
            db.execute('create table audit(id integer primary key,reason text,created default current_timestamp)')
            db.execute('create table notices(event text primary key,state default "queued")')
    finally:
        db.close()

def verdict(db,key,r):
    op,owner,floor,k=db.execute('select * from config').fetchone()
    if not hmac.compare_digest(k,tag(key,'binding')):
        return 'wrong_verifier'
    if type(r)!=dict or set(r)!={'payload','signature'}:
        return 'bad_envelope'
    p=r['payload']
    sig=r['signature']
    if not isinstance(sig,str) or not re.fullmatch('[a-f0-9]{64}',sig) or not hmac.compare_digest(sig,tag(key,p)):
        return 'invalid_proof'
    if type(p)!=dict or set(p)!=set('event seq operation owner actor beneficiary kind action amount request completed'.split()):
        return 'missing_or_extra_context'
    if not all(label(p[k]) for k in ('event','operation','owner','actor','beneficiary','request')):
        return 'invalid_context'
    if p['operation']!=op or p['owner']!=owner:
        return 'foreign_operation'
    if type(p['seq'])!=int or not floor<p['seq']<2**63:
        return 'outside_epoch'
    if p['completed'] is not True or type(p['amount'])!=int or not 0<p['amount']<2**63:
        return 'invalid_award'
    if p['kind']=='GIT':
        if p['beneficiary']!=owner or p['action']!='github.commit':
            return 'owner_required'
    elif p['kind']=='BIT':
        if p['beneficiary']!=p['actor'] or p['action']!='turn.accepted':
            return 'turn_required'
    else:
        return 'unknown_asset'
    event=p['event']
    if db.execute('select 1 from seen where event=?',(event,)).fetchone():
        return 'event_replay'
    if db.execute('select 1 from credits where seq=? or proof=?',(p['seq'],p['request'])).fetchone():
        return 'proof_replay'
    db.execute('insert into seen values(?)',(event,))
    db.execute('insert into credits values(?,?,?,?,?,?)',
               (event,p['seq'],p['kind'],p['beneficiary'],p['amount'],p['request']))
    db.execute('insert into notices(event) values(?)',(event,))
    return 'accepted'

def submit(path,key,raw):
    require(path.is_file(),'missing journal')
    db=connect(path)
    try:
        with db:
            db.execute('begin immediate')
            try:
                r=json.loads(raw,object_pairs_hook=unique)
                result=verdict(db,key,r)
            except (ValueError,TypeError,OverflowError,RecursionError):
                result='malformed'
            db.execute('insert into audit(reason) values(?)',(result,))
        return result
    except sqlite3.Error:
        print('STOP: journal unavailable. Preserve input for retry.',file=sys.stderr)
        raise
    finally:
        db.close()

if __name__=='__main__':
    os.umask(0o077)
    from pathlib import Path
    mode=input('init / submit / audit: ').strip()
    op=input('Operation ID: ').strip()
    require(label(op),'invalid ID')
    path=ROOT/'wallet'/(op+'.sqlite')
    if mode=='audit':
        require(path.is_file(),'missing journal')
        with connect(path) as db:
            for row in db.execute('select id,created,reason from audit order by id desc limit 50'):
                print(*row)
    else:
        require(mode in ('init','submit'),'mode')
        require(sys.stdin.isatty(),'private terminal required')
        key=bytes.fromhex(getpass.getpass('Staging verifier key in hex: '))
        if mode=='init':
            baseline=json.loads(Path(input('Reconciled baseline file: ')).read_bytes(),object_pairs_hook=unique)
            require(baseline['operation']==op and baseline['reconciled'] is True
                    and type(baseline['prior'])==list,'baseline incomplete')
            from baseline import reconcile
            require(baseline==reconcile(dict(baseline,reviewed=True)), 'baseline drift')
            setup(path,key,op,baseline['owner'],baseline['floor'],baseline['prior'])
        else:
            print(submit(path,key,Path(input('Signed receipt file: ')).read_bytes()))
