"""Source-bound, ephemeral exact preflop rank-population kernel.

The original pinned active precision library remains the reference and handles
all flop runouts. The new binary is built in child-private temporary storage
only for the separately authorized population plan; no checkpoint/asset IO.
"""
import ctypes as C
import hashlib
from pathlib import Path
import subprocess
import tempfile
import time
from math import comb

SOURCE=Path(__file__).with_suffix('.cc')
FLAGS=('-O3','-std=c++20','-fno-fast-math','-ffp-contract=off','-shared','-fPIC')
# Broad rank/suit shapes; no policy/card samples are used.
WITNESSES=((48,49,44,45),(48,44,49,45),(48,45,0,4),(0,5,10,15))

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def manifest():
    return dict(algorithm='exact-board-rank-multiset-disjoint-flush-v1',source_SHA=sha(SOURCE),
        adapter_SHA=sha(__file__),compiler_flags=list(FLAGS),reference_witnesses=len(WITNESSES),
        population=comb(48,5))

class Kernel:
    def __init__(self,reference,*,seconds=8.):
        if not callable(getattr(reference,'counts',None)) or type(seconds) not in (float,int) or not 0<seconds<=8:
            raise ValueError('bounded population build/reference')
        start=time.monotonic();source=sha(SOURCE);self.reference=reference
        with tempfile.TemporaryDirectory(prefix='gto-rank-population-') as folder:
            target=Path(folder)/'population.so'
            subprocess.run(['c++',*FLAGS,str(SOURCE),'-o',str(target)],check=True,timeout=seconds,
                           stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            self.binary_SHA=sha(target)
            self._lib=C.CDLL(str(target))
            self._fn=self._lib.rank_population_exact
            self._fn.argtypes=[C.POINTER(C.c_int),C.POINTER(C.c_uint64)]
            self._fn.restype=C.c_int
            for cards in WITNESSES:
                if time.monotonic()-start>=seconds:raise TimeoutError('population reference witness budget')
                if self.counts(cards)!=reference.counts(cards):
                    raise ValueError('exact population/reference witness mismatch')
            if time.monotonic()-start>=seconds:raise TimeoutError('population reference witness deadline')
            if sha(SOURCE)!=source or sha(target)!=self.binary_SHA:raise ValueError('population source/binary changed')
        self.witness_count=len(WITNESSES)

    def counts(self,private,board=()):
        if board:return self.reference.counts(private,board)
        private=tuple(private)
        if len(private)!=4 or len(set(private))!=4 or any(type(c) is not int or not 0<=c<52 for c in private):
            raise ValueError('physical private population cards')
        out=(C.c_uint64*3)()
        if self._fn((C.c_int*4)(*private),out)!=0 or sum(out)!=comb(48,5):
            raise ValueError('complete exact population')
        return tuple(out)
