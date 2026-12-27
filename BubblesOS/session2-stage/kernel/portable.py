"""Strict interoperable subset. Keep historical journal encoding unchanged."""
from kernel.journal_v2 import canonical

def portable(value):
    def check(x):
        if x is None or type(x) is bool: return
        if type(x) is int and abs(x)<=2**53-1: return
        if type(x) is str:
            x.encode('utf-8')
            return
        if type(x) is list:
            for item in x: check(item)
            return
        if type(x) is dict:
            for k,v in x.items():
                if type(k) is not str: raise ValueError('key')
                check(k)
                check(v)
            return
        raise ValueError('outside portable profile')
    check(value)
    return canonical(value).encode('ascii')
