"""Body Room • silent offline pattern study."""
import argparse, array, html, json, math, sys, wave
from pathlib import Path
from datetime import datetime

MARKS='¢€¥§©®£π#*$+'
LAYERS=[20,74,27,77,12,92,13,31,94,23,41,11,16,83,62]
ELEMENTS='Ca W Co Ir Mg U Al Ga Pu V Nb Na S Bi Sm'.split()

def symbols(value):
    lanes=value.split('|')
    if len(lanes)>8 or any(not s or len(s)>48 or not s.isprintable() for s in lanes):
        raise ValueError('Use 1–8 nonempty lanes of up to 48 printable characters each.')
    return dict(lanes=lanes,shared=[c for c in dict.fromkeys(''.join(lanes))
                                    if sum(c in s for s in lanes)>1])

def envelope(path):
    if not path:
        return [1.]+[0.]*39
    with wave.open(str(path),'rb') as w:
        rate,n=w.getframerate(),w.getnchannels()
        if w.getsampwidth()!=2 or not 1<=n<=2 or not 20<=rate<=192000:
            raise ValueError('Choose 16-bit PCM WAV, mono or stereo.')
        bins=[]
        for _ in range(40):
            buf=array.array('h',w.readframes(rate//20))
            if not buf: break
            if sys.byteorder!='little': buf.byteswap()
            bins.append(math.sqrt(sum(x*x for x in buf)/len(buf))/32768)
        if not bins: raise ValueError('Empty WAV.')
        return bins+[0.]*(40-len(bins))

def room(values,keep):
    tail=0.
    out=[]
    for v in values:
        tail=v+keep*tail
        out.append(round(tail,7))
    return out

def model(value,path=None):
    src=envelope(path)
    return dict(source='Local WAV · first two seconds' if path else 'One synthetic pulse',
                **symbols(value),layers=dict(zip(ELEMENTS,LAYERS)),
                input=src,soft=room(src,.22),reflective=room(src,.82))

def page(m):
    art=[]
    for j,(name,count) in enumerate(m['layers'].items()):
        r=15+9*j
        art.append(f'<circle cx="160" cy="160" r="{r}" fill="none" stroke="#253c50" stroke-width="1"/>')
        for k in range(count):
            a=math.tau*k/count+.33*j
            x,y=160+r*math.cos(a),160+r*math.sin(a)
            color=['#80d4bf','#c3a5ed','#eab87f'][j%3]
            art.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="1.65" fill="{color}"/>')
    def chart(key,color):
        scale=max(.00001,max(m['reflective']))
        points=' '.join(f'{i*8+4},{86-80*v/scale:.2f}' for i,v in enumerate(m[key]))
        return f'<svg viewBox="0 0 320 92"><path d="M4 86 H316" stroke="#526375"/><polyline points="{points}" stroke="{color}" fill="none" stroke-width="2"/></svg>'
    lanes=''.join('<p><small>Lane '+str(i+1)+'</small><br><bdi>'+html.escape(v)+'</bdi></p>' for i,v in enumerate(m['lanes']))
    common=html.escape(' '.join(m['shared'])) or 'None'
    key=' · '.join(f'{k} {v}' for k,v in m['layers'].items())
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Body Room</title><style>body{{background:#0c1623;color:#dbe4ec;font:17px/1.5 system-ui;max-width:520px;margin:auto;padding:20px}}section{{background:#132436;padding:16px;margin:16px 0;border-radius:18px}}small,h2{{color:#80d4bf}}svg{{width:100%}}bdi{{font-size:22px;overflow-wrap:anywhere}}h2{{font-size:19px;margin:0}}h1{{margin:0}}</style>
<small>OMNI / SILENT STUDY</small><h1>Body Room</h1>Three ways to view a pattern.
<section><h2>01 · Shared marks</h2>{lanes}In multiple lanes · {common}</section>
<section><h2>02 · Same input, two rooms</h2>{m['source']}<p>More absorption · 22% carried forward</p>{chart('soft','#80d4bf')}
<p>More reflection · 82% carried forward</p>{chart('reflective','#eab87f')}<small>Left to right · 40 steps, shared scale. The higher curve retains more of the earlier input. These are illustrative values, not measured room properties.</small></section>
<section><h2>03 · Rad.io / 676 points</h2><svg viewBox="0 0 320 320">{''.join(art)}</svg>Center to edge · {key}</section>
The rings follow a fixed sequence. Symbols and audio are separate inputs. This artwork makes no inference about people, messages or entities.</html>"""

def main(argv=None):
    args=sys.argv[1:] if argv is None else argv
    if args and args[0] in ('find','layers','repeats'):
        import atlas
        return atlas.main(args)
    p=argparse.ArgumentParser(epilog='Also available: find [query], layers [numbers...], repeats [marks]')
    p.add_argument('cart',choices=['all','symbols','room','rings'],nargs='?',default='all')
    p.add_argument('--marks',default=MARKS+'|π+¢')
    p.add_argument('--wav',type=Path)
    p.add_argument('--out',type=Path,default=Path.home()/'BodyRoom')
    a=p.parse_args(argv)
    try:
        m=model(a.marks,a.wav)
        if a.cart!='all':
            keys={'symbols':['lanes','shared'],'room':['source','input','soft','reflective'],'rings':['layers']}
            print(json.dumps({k:m[k] for k in keys[a.cart]},ensure_ascii=False,indent=2))
            return
        folder=a.out/datetime.now().strftime('study-%Y%m%d-%H%M%S-%f')
        folder.mkdir(parents=True)
        (folder/'data.json').write_text(json.dumps(m,indent=2,ensure_ascii=False),encoding='utf8')
        (folder/'index.html').write_text(page(m),encoding='utf8')
        print('15 rings • 676 points • shared marks:',*m['shared'])
        print('Report:',folder/'index.html')
        print('On Termux: termux-open '+__import__('shlex').quote(str(folder/'index.html')))
    except (ValueError,OSError,EOFError,wave.Error) as exc:
        p.error(str(exc) or 'Invalid audio file')
if __name__=='__main__': main()
