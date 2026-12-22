"""Bounded exact integer conversion for Fold-RB. Never caches policy queries."""
from collections import OrderedDict
from fractions import Fraction as F
import math

CAP=16384


def checked_weights(raw):
    exact=tuple(F(x) for x in raw)
    if not exact or any(x<0 for x in exact):raise ValueError('normalized legal frozen policy row')
    denominator=1
    total=F(0)
    for x in exact:
        if max(x.numerator.bit_length(),x.denominator.bit_length())>CAP:
            raise ValueError('fold RB rational size cap')
        denominator=math.lcm(denominator,x.denominator)
        if denominator.bit_length()>CAP:raise ValueError('fold RB common denominator cap')
        total+=x
        if max(total.numerator.bit_length(),total.denominator.bit_length())>CAP:
            raise ValueError('fold RB rational size cap')
    if total<=0 or abs(float(total)-1)>1e-10:raise ValueError('normalized legal frozen policy row')
    values=tuple(x.numerator*(denominator//x.denominator) for x in exact)
    divisor=math.gcd(*values)
    weights=tuple(v//divisor for v in values)
    mass=sum(weights)
    if mass<=0 or mass.bit_length()>CAP:raise ValueError('fold RB integer size cap')
    return weights,mass


class WeightCache:
    def __init__(self,max_entries=256):
        if type(max_entries) is not int or not 1<=max_entries<=256:raise ValueError('bounded cache')
        self.rows=OrderedDict()
        self.max_entries=max_entries

    def weights(self,raw):
        raw=tuple(raw)
        eligible=0<len(raw)<=128 and all(
            (type(x) is float and math.isfinite(x))
            or (type(x) is int and x.bit_length()<=256)
            or (type(x) is F and max(x.numerator.bit_length(),x.denominator.bit_length())<=256)
            for x in raw)
        if eligible and raw in self.rows:
            self.rows.move_to_end(raw)
            return self.rows[raw]
        result=checked_weights(raw)
        if eligible and result[1].bit_length()<=256:
            self.rows[raw]=result
            if len(self.rows)>self.max_entries:self.rows.popitem(last=False)
        return result
