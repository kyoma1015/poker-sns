"""Opt-in forced-showdown board ordering and exact suit rank reuse.

A simultaneous permutation of the four suits preserves rank values in the
native rank7 primitive. It does NOT imply suit symmetry of a frozen policy.
Every physical board and its original private weights still contribute once.
Multiplication by orbit size is permitted only after exact invariance of BOTH
scaled reach vectors and the class labels under generators of S4.
No policy, snapshot, IO, training, or statistical approximation.
"""
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from itertools import combinations, combinations_with_replacement, permutations, product
from math import comb, prod
from . import native_rank_order

ORDER = 'suit-orbit-physical-v1'
TOTAL = comb(52, 5)
PERMS = tuple(permutations(range(4)))
GENERATORS = ((1,0,2,3), (0,2,1,3), (0,1,3,2))
IDENTITY = (0,1,2,3)
HANDS = comb(47,2)


def transform(cards, p):
    return tuple(sorted(4*(c//4)+p[c%4] for c in cards))


@lru_cache(maxsize=32)
def templates(counts):
    """Representatives of suit column multisets for one rank multiplicity."""
    if not counts or sum(counts)!=5 or any(type(c) is not int or not 1<=c<=4 for c in counts):
        raise ValueError('five-card rank multiplicity')
    columns=set()
    for choices in product(*(tuple(combinations(range(4),c)) for c in counts)):
        masks=[0]*4
        for i,suits in enumerate(choices):
            for s in suits:masks[s]|=1<<i
        columns.add(tuple(sorted(masks,reverse=True)))
    ends=[];out=[];total=0
    for masks in sorted(columns):
        rep=tuple((i,s) for i in range(len(counts)) for s in range(4) if masks[s]>>i&1)
        seen=set();members=[]
        for p in PERMS:
            image=tuple(sorted((i,p[s]) for i,s in rep))
            if image not in seen:seen.add(image);members.append(p)
        out.append((rep,tuple(members)));total+=len(members);ends.append(total)
    if total!=prod(comb(4,c) for c in counts):
        raise ValueError('complete suit orbit population required')
    return tuple(ends),tuple(out)


@lru_cache(maxsize=1)
def layouts():
    """Small rank-pattern index; no materialized 2.6M-board table."""
    out=[];ends=[];total=0
    for rank_row in combinations_with_replacement(range(13),5):
        counts=tuple(Counter(rank_row).values())
        if max(counts)>4:continue
        ranks=tuple(dict.fromkeys(rank_row));member_ends,orbits=templates(counts)
        total+=member_ends[-1];ends.append(total)
        out.append((ranks,member_ends,orbits))
    if total!=TOTAL:raise ValueError('complete physical board population required')
    return tuple(ends),tuple(out)


def locate(index):
    """Return representative, member permutation, remaining orbit boards, start."""
    if type(index) is not int or not 0<=index<TOTAL:
        raise ValueError('bounded physical board index')
    ends,rows=layouts();i=bisect_right(ends,index)
    origin=ends[i-1] if i else 0
    ranks,mends,orbits=rows[i];local=index-origin;j=bisect_right(mends,local)
    first=mends[j-1] if j else 0
    rep,members=orbits[j]
    board=tuple(4*ranks[k]+s for k,s in rep)
    return board,members[local-first],mends[j]-local,origin+first


def board_at(index):
    rep,p,_,_=locate(index)
    return transform(rep,p)


def invariant(kernel):
    """Exact S4 proof for one existing scaled-integer rank integral.

    Missing private weights mean zero; missing class labels mean no class.
    Testing adjacent transpositions proves every global suit permutation.
    This is independent of any policy-model symmetry claim.
    """
    for p in GENERATORS:
        for weights in (kernel.own,kernel.op,kernel.labels):
            for h,w in weights.items():
                if weights.get(transform(h,p))!=w:return False
    return True


class RankStream:
    """One cached board-local native ranking. No cache across a batch/witness."""
    def __init__(self,rank7,guard):
        if not callable(rank7) or not callable(guard):
            raise ValueError('explicit native rank and guard required')
        self.rank7,self.guard=rank7,guard
        self.origin=None;self.holes=self.ranks=None;self.native_rank_calls=0

    def _guard(self):
        if self.guard() is not True:raise ValueError('rank stream witness failed')

    def block(self,index,limit,*,collapse=False):
        if type(index) is not int or not 0<=index<TOTAL or type(limit) is not int or not 1<=limit<=TOTAL-index or type(collapse) is not bool:
            raise ValueError('bounded physical rank block')
        self._guard()
        rep,p,left,origin=locate(index)
        if self.origin!=origin:
            available=[c for c in range(52) if c not in rep];ranked=[]
            for h in combinations(available,2):
                self._guard();ranked.append((self.rank7(list(h)+list(rep)),h))
            holes,ranks=native_rank_order.order(ranked)
            if len(holes)!=HANDS:raise ValueError('complete representative rank vector')
            self._guard()
            self.origin,self.holes,self.ranks=origin,holes,ranks
            self.native_rank_calls+=HANDS
        # Original arbitrary suit-specific reach is applied to transformed
        # physical holes; only the ranks are reused. Equal ranks remain tied.
        if collapse:
            holes=self.holes;count=min(limit,left)
        else:
            holes=tuple(transform(h,p) for h in self.holes);count=1
        self._guard()
        return holes,self.ranks,count
