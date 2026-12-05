"""Lossless N-player snapshot loading with shared immutable information keys.
No information abstraction, row cap, probability, optimizer or RNG changes.
Original source files/digests remain untouched. JSON strings are interned only
within one load's lifetime; no process-global growing intern table is used.
"""
import gzip,json
from pathlib import Path


def load(path):
    pool={}
    def intern(value):
        if isinstance(value,str):return pool.setdefault(value,value)
        if isinstance(value,list):return [intern(x) for x in value]
        if isinstance(value,dict):return {pool.setdefault(k,k):intern(v) for k,v in value.items()}
        return value
    opener=gzip.open if Path(path).suffix=='.gz' else open
    with opener(path,'rt') as stream:return intern(json.load(stream))


def size(value):
    """Referenced Python storage, counting each object once (not process RSS)."""
    import sys
    seen=set()
    def walk(x):
        if id(x) in seen:return 0
        seen.add(id(x));n=sys.getsizeof(x)
        if isinstance(x,dict):n+=sum(walk(k)+walk(v) for k,v in x.items())
        elif isinstance(x,(list,tuple,set)):n+=sum(walk(v) for v in x)
        return n
    return walk(value)
