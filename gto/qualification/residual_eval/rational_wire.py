"""Bounded decimal Fraction transport without changing interpreter limits."""
import re
from decimal import Decimal
from fractions import Fraction

MAX_BITS=65536
MAX_DIGITS=19729


def _bounded(q):
    if max(q.numerator.bit_length(),q.denominator.bit_length())>MAX_BITS:
        raise ValueError('residual rational wire size cap')
    return q


def text(value):
    q=_bounded(Fraction(value))
    # Decimal(int) is exact and does not use Python's int-to-str digit limit.
    a=str(Decimal(q.numerator))
    return a if q.denominator==1 else a+'/'+str(Decimal(q.denominator))


def parse(value):
    if value is None or isinstance(value,bool):raise ValueError('finite exact scalar required')
    if not isinstance(value,str):return _bounded(Fraction(value))
    if len(value)>2*MAX_DIGITS+2:raise ValueError('residual rational wire size cap')
    # Preserve ordinary Fraction syntax, but use a bounded, exact decimal
    # integer parser for canonical large fractions. No global limit changes.
    if len(value)>4096:
        if not re.fullmatch(r'-?(?:0|[1-9][0-9]*)(?:/[1-9][0-9]*)?',value):
            raise ValueError('canonical large residual rational required')
        a,sep,b=value.partition('/')
        if len(a.lstrip('-'))>MAX_DIGITS or len(b)>MAX_DIGITS:raise ValueError('residual rational wire size cap')
        return _bounded(Fraction(int(Decimal(a)),int(Decimal(b)) if sep else 1))
    # Decimal exponents are bounded before Fraction can allocate huge integers.
    if not value.isascii() or '_' in value:raise ValueError('ASCII residual scalar required')
    exponents=re.findall(r'[eE]([+-]?[0-9]+)',value)
    if any(len(x.lstrip('+-'))>5 or abs(int(x))>MAX_DIGITS for x in exponents):
        raise ValueError('residual rational wire exponent cap')
    return _bounded(Fraction(value))
