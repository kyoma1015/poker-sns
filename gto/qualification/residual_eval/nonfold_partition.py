"""Bounded exact-head / sampled-tail first-action quadrature.

The caller supplies normalized causal action probabilities and independent
random bits, not an outcome-dependent selection. Tail mass is never omitted.
"""
from fractions import Fraction as F
from math import lcm

MAX_ACTIONS=128
MAX_BITS=16384


def partition(branches, cap, rng):
    if type(cap) is not int or not 1<=cap<=8:
        raise ValueError('bounded branch cap')
    if not isinstance(branches,(list,tuple)) or len(branches)>MAX_ACTIONS:
        raise ValueError('bounded action count')
    rows=tuple(branches)
    if any(type(a) is not int or a<=0 or type(w) is not F or w<=0
           or max(w.numerator.bit_length(),w.denominator.bit_length())>MAX_BITS for a,w in rows):
        raise ValueError('positive exact nonfold weights')
    if len({a for a,_ in rows})!=len(rows):
        raise ValueError('duplicate nonfold action')
    total=sum((w for _,w in rows),F(0))
    if total>1 or total.denominator.bit_length()>MAX_BITS:
        raise ValueError('bounded nonfold mass')
    if len(rows)<=cap:return rows
    if not callable(getattr(rng,'randrange',None)):
        raise ValueError('explicit independent tail RNG')
    ordered=sorted(rows,key=lambda row:(-row[1],row[0]))
    head,tail=ordered[:cap-1],ordered[cap-1:]
    denominator=1
    for _,w in tail:
        denominator=lcm(denominator,w.denominator)
        if denominator.bit_length()>MAX_BITS:raise ValueError('tail denominator cap')
    weights=[w.numerator*(denominator//w.denominator) for _,w in tail]
    mass=sum(weights)
    if not 0<mass or mass.bit_length()>MAX_BITS:raise ValueError('tail mass cap')
    draw=rng.randrange(mass)
    if type(draw) is not int or not 0<=draw<mass:raise ValueError('invalid tail draw')
    for (a,_),w in zip(tail,weights):
        if draw<w:return tuple(head)+((a,F(mass,denominator)),)
        draw-=w
    raise ValueError('tail selection failed')
