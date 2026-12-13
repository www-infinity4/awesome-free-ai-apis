"""Offline path search, symbol counts and sequence comparison."""
import argparse
import collections
import json
import itertools
import math
import pathlib
import subprocess
import sys
import zipfile

SERIES = {
    "genesis": [53,6,2,19,74,35,3,8,41,48],
    "radial": [20,74,27,77,12,92,13,31,94,23,41,11,16,83,62],
    "8290": [53,4,85,41,23,21,22,74,62,39,92,57,5,40,66,16,70,15,36,8]
}

def compare(values):
    if not 1 <= len(values) <= 128 or any(type(x) is not int or not 1 <= x <= 100000 for x in values):
        raise ValueError('Use 1 to 128 positive whole numbers up to 100000.')
    total=sum(values)
    side=math.isqrt(total)
    return {'layers':len(values),'sum':total,'square_side':side if side*side==total else None,
            'cumulative':list(itertools.accumulate(values))}

def repeats(marks):
    if not marks.isprintable() or len(marks)>512:
        raise ValueError('Choose 1 to 512 printable characters.')
    lanes=marks.split('|')
    if any(not lane for lane in lanes):
        raise ValueError('Empty lane.')
    return [{'mark':c,'count':n,'lanes':[i+1 for i,s in enumerate(lanes) if c in s]}
            for c,n in collections.Counter(''.join(lanes)).items() if n>1]

def paths():
    if zipfile.is_zipfile(sys.argv[0]):
        with zipfile.ZipFile(sys.argv[0]) as z:
            return [p for p in z.namelist() if p!='__main__.py' and not p.endswith('/')]
    root=pathlib.Path(__file__).resolve().parents[2]
    if (root/'.git').exists():
        raw=subprocess.check_output(['git','-C',str(root),'ls-files','-z'])
        return raw.decode('utf8','replace').split(chr(0))[:-1]
    if not (root/'scripts'/'body_room'/'atlas.py').is_file():
        raise ValueError('Run from the full ZIP or scripts/body_room folder.')
    return [p.relative_to(root).as_posix() for p in root.rglob('*')
            if p.is_file() and not p.is_symlink() and '__pycache__' not in p.parts and p.name!='__main__.py']

def search(names,query):
    hits=sorted(n for n in names if query.casefold() in n.casefold())
    return {'count':len(hits),'paths':hits}

def main(args=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='cart',required=True)
    sub.add_parser('find').add_argument('query',nargs='?',default='')
    sub.add_parser('layers').add_argument('values',type=int,nargs='*')
    sub.add_parser('repeats').add_argument('marks',nargs='?',default='¢€¥§©®£π#*$+|π+¢')
    opt=parser.parse_args(args)
    try:
        if opt.cart=='find':
            result=search(paths(),opt.query)
        elif opt.cart=='layers':
            groups={'custom':opt.values} if opt.values else SERIES
            result={key:compare(seq) for key,seq in groups.items()}
        else:
            result=repeats(opt.marks)
        print(json.dumps(result,ensure_ascii=False,indent=2))
    except (OSError,ValueError,subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
if __name__=='__main__':
    main()
