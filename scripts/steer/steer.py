"""Local advisory routing. No prompts are sent, stored or executed."""
import argparse
import json
import math
import re
from pathlib import Path

ROOT=Path(__file__).resolve().parent
RULES=json.loads((ROOT/'weights.json').read_text(encoding='utf-8'))
ORDER=('good','avatar','tech','complete','looks','pretty','doctor')

def number(x,low,high):
    if type(x) not in (int,float) or not math.isfinite(x) or not low<=x<=high:
        raise ValueError(f'Expected number between {low} and {high}')
    return x

def tokens(s):
    return re.findall(r"[^\W_]+",s.casefold())

def evidence(words,signals):
    # Longest phrases win. Each distinct phrase counts at most once.
    hits={}
    occupied=set()
    for label in sorted(signals,key=lambda x:-len(tokens(x))):
        phrase=tokens(label)
        for i in range(len(words)-len(phrase)+1):
            span=set(range(i,i+len(phrase)))
            if words[i:i+len(phrase)]==phrase and not span.intersection(occupied):
                hits[label]=number(signals[label],1,20)
                occupied.update(span)
    return hits

def route(text,weights=None,skip=()):
    weights=weights or {}
    if not text.strip() or len(text)>4000:
        raise ValueError('Supply 1–4000 characters.')
    if (set(weights)|set(skip))-set(RULES):
        raise ValueError('Unknown cart name')
    ranked=[]
    words=tokens(text)
    for key,r in RULES.items():
        hits=evidence(words,r['signals'])
        factor=number(weights.get(key,r['weight']),0.25,3)
        score=round(min(sum(hits.values()),12)*factor,3)
        if key not in skip and score>=3:
            ranked.append(dict(cart=key,name=r['name'],score=score,weight=factor,hits=hits))
    ranked.sort(key=lambda r:(-r['score'],ORDER.index(r['cart'])))
    tied=[r['cart'] for r in ranked if r['score']==ranked[0]['score']]
    lead=tied[0] if len(tied)==1 else None
    keys=[r['cart'] for r in ranked]
    plan=[k for k in ('good','avatar') if k in keys]
    plan.extend(k for k in keys if k not in ('good','avatar','doctor'))
    if 'doctor' in keys: plan.append('doctor')
    state='clarify' if not keys else 'tie' if not lead else 'suggested'
    return dict(status=state,lead=lead,tied=tied if len(tied)>1 else [],ranking=ranked,
                plan=[dict(cart=k,action=RULES[k]['action'],deliver=RULES[k]['deliver']) for k in plan],
                automatic_execution=False)

def models(cart,data):
    """Rank only user-supplied evaluations for the chosen task."""
    rows=[]
    if not isinstance(data,dict): raise ValueError('Expected a JSON object')
    for name,measures in data.items():
        if not isinstance(measures,dict): raise ValueError('Expected per-cart scores')
        if cart not in measures: continue
        m=measures[cart]
        if not isinstance(m,dict): raise ValueError('Expected quality, speed, economy')
        q,s,e=[number(m[k],0,100) for k in ('quality','speed','economy')]
        rows.append({'model':name,'score':round(.7*q+.2*s+.1*e,2)})
    return sorted(rows,key=lambda r:(-r['score'],r['model']))

def read_task():
    """Treat a pasted launcher as a text prefix, never as a shell command."""
    line=input('Task (type your request only) > ').strip()
    prefix=r'^(?:\$\s*)?python(?:3)?\s+(?:\./)?(?:scripts/steer/)?steer\.py(?:\s+|$)'
    if re.match(prefix,line):
        line=re.sub(prefix,'',line,count=1).strip()
        while not line or line.endswith('\\'):
            line=(line.rstrip('\\')+' '+input('Task text > ')).strip()
            if len(line)>4000:
                raise ValueError('Supply 1–4000 characters.')
    if len(line)>=2 and line[0]==line[-1] and line[0] in ('"',"'"):
        line=line[1:-1]
    return line

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('task',nargs='*')
    p.add_argument('--weight',action='append',default=[],metavar='CART=NUMBER')
    p.add_argument('--skip',action='append',choices=tuple(RULES),default=[])
    p.add_argument('--models',type=Path,help='JSON with your per-cart evaluation scores')
    p.add_argument('--json',action='store_true')
    args=p.parse_args()
    try:
        weights={}
        for entry in args.weight:
            key,value=entry.split('=',1)
            weights[key]=float(value)
        task=' '.join(args.task) or read_task()
        r=route(task,weights,args.skip)
        if args.models:
            data=json.loads(args.models.read_text(encoding='utf-8'))
            r['models']={step['cart']:models(step['cart'],data) for step in r['plan']}
    except (ValueError,KeyError,OSError,EOFError,OverflowError) as e:
        p.error(str(e))
    if args.json:
        print(json.dumps(r,indent=2,ensure_ascii=False))
        return
    if not r['ranking']:
        print('No clear match. Specify a goal such as recover context, finish, redesign or verify.')
        return
    print('Lead:',RULES[r['lead']]['name'] if r['lead'] else 'Tie — '+', '.join(r['tied']))
    for row in r['ranking']:
        print(' ',row['name'],row['score'],'points',row['hits'],'×',row['weight'])
    print('Suggested order')
    for i,step in enumerate(r['plan'],1):
        k=step['cart']
        print(i,RULES[k]['name'],'—',step['action'])
        print('  Output:',step['deliver'])
        if 'models' in r:
            print('  Model ranking:',json.dumps(r['models'][k]) if r['models'][k] else 'No evaluation supplied')
if __name__=='__main__':main()
