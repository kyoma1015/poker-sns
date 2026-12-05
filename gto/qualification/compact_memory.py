"""Opt-in allocator release at checkpoint barriers; no model/cache eviction."""
import ctypes,gc,sys,time
from collections import Counter
import numpy as np

def rss_bytes():
    with open('/proc/self/statm') as f:pages=int(f.read().split()[1])
    import os
    return pages*os.sysconf('SC_PAGE_SIZE')

def inventory(*roots,max_objects=500000):
    """Bounded object walk, referenced allocation estimate, never process RSS."""
    seen=set();todo=list(roots);counts=Counter();storage=Counter()
    while todo and len(seen)<max_objects:
        value=todo.pop();key=id(value)
        if key in seen:continue
        seen.add(key);name=type(value).__name__;counts[name]+=1;storage[name]+=sys.getsizeof(value)
        if isinstance(value,dict):
            for k,v in value.items():todo.extend((k,v))
        elif isinstance(value,(tuple,list,set)):todo.extend(value)
        elif isinstance(value,np.ndarray):
            if isinstance(value.base,np.ndarray):todo.append(value.base)
        elif type(value).__module__.startswith('gto.') or type(value).__name__=='SimpleNamespace':todo.append(vars(value))
    return dict(objects_visited=len(seen),truncated=bool(todo),counts=dict(counts),
                referenced_bytes_by_type=dict(storage),scope='Python referenced storage, not RSS; native handles excluded')

def trim():
    """Return already-free libc pages; never clears a solver or its arrays."""
    before=rss_bytes();cpu=time.process_time();collected=gc.collect();libc=ctypes.CDLL(None)
    if not hasattr(libc,'malloc_trim'):return dict(supported=False,rss_before=before,rss_after=rss_bytes())
    libc.malloc_trim.argtypes=[ctypes.c_size_t];libc.malloc_trim.restype=ctypes.c_int
    result=libc.malloc_trim(0)
    return dict(supported=True,allocator_return=result,collected=collected,rss_before=before,
                rss_after=rss_bytes(),CPU=time.process_time()-cpu,
                peak_RSS_reduced_claim=False,model_cache_evicted=False)
