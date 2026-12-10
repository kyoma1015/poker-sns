"""Measured-variance conditional HU50 EV candidate; frozen target, no learning.

Counts W/T/L exactly; uses empirical Bernstein plus simultaneous Hoeffding
and dyadic confidence spending under independent draws. PRNG is a simulation
of that law, not a proof of independence. Formal acceptance remains false.
"""
import ctypes as C
from decimal import Decimal, localcontext
from fractions import Fraction as F
import math
from pathlib import Path
import random
import subprocess
import tempfile
import numpy as np

Q = 2**53
_LIB = None


def moments(n, wins, ties):
    if any(type(x) is not int for x in (n,wins,ties)) or n<2 or wins<0 or ties<0 or wins+ties>n:
        raise ValueError('valid integer win/tie/loss counts required')
    twice = 2*wins+ties
    mean = F(twice,2*n)
    variance = F(n*(4*wins+ties)-twice**2,4*n*(n-1))
    return mean,variance


def proposal(prob):
    """Exact binary-rational target and exact 53-bit grid TV discrepancy."""
    p = tuple(F(x) for x in prob)
    if not p or any(x<0 for x in p) or sum(p)!=1:
        raise ValueError('exact normalized conditional range')
    cumulative=F(0); prev=0; thresholds=[]; tv=F(0)
    for x in p:
        cumulative+=x
        edge=(cumulative*Q).__floor__()
        tv+=abs(x-F(edge-prev,Q));prev=edge
        thresholds.append(edge/Q)
    if prev!=Q:raise ValueError('incomplete proposal')
    return thresholds,tv/2


def build():
    global _LIB
    if _LIB is None:
        with tempfile.TemporaryDirectory(prefix='gto-moments-') as tmp:
            out=Path(tmp)/'moments.so'
            subprocess.run(['c++','-std=c++17','-O3','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',str(Path(__file__).with_name('range_ev_moments.cc')),'-o',str(out)],check=True)
            lib=C.CDLL(str(out))
            ip=C.POINTER(C.c_int);dp=C.POINTER(C.c_double);up=C.POINTER(C.c_uint64)
            lib.range_equity_counts.argtypes=[ip,ip,C.c_int,ip,dp,C.c_int,C.c_uint64,C.c_uint64,up]
            lib.range_equity_counts.restype=C.c_int
            _LIB=lib
    return _LIB


def native_counts(own,pairs,cdf,n,seed,prefix=()):
    if type(n) is not int or not 1<=n<=2**25 or type(seed) is not int or not 0<=seed<2**64:
        raise ValueError('bounded count and seed required')
    own,prefix=tuple(own),tuple(prefix)
    pairs=tuple(tuple(p) for p in pairs);cdf=tuple(cdf)
    known=own+prefix
    if (len(own)!=2 or len(prefix) not in (0,3,4,5)
        or any(type(x) is not int or not 0<=x<52 for x in known)
        or len(set(known))!=len(known) or not pairs or len(pairs)!=len(cdf)
        or any(len(p)!=2 or p[0]==p[1] or any(type(x) is not int or not 0<=x<52 or x in known for x in p) for p in pairs)
        or len({tuple(sorted(p)) for p in pairs})!=len(pairs)
        or any(not math.isfinite(x) or not 0<=x<=1 for x in cdf)
        or any(a>b for a,b in zip(cdf,cdf[1:])) or cdf[-1]!=1.):
        raise ValueError('invalid physical cards or conditional CDF')
    own=(C.c_int*2)(*own);prefix=(C.c_int*len(prefix))(*prefix)
    cards=np.ascontiguousarray(pairs,dtype=np.int32).ravel()
    cdf=(C.c_double*len(cdf))(*cdf);out=(C.c_uint64*2)()
    rc=build().range_equity_counts(own,prefix,len(prefix),cards.ctypes.data_as(C.POINTER(C.c_int)),cdf,len(cdf),n,seed,out)
    if rc:raise ValueError('native moments evaluator '+str(rc))
    return int(out[0]),int(out[1])


def radius(n,variance,delta):
    if type(n) is not int or n<2 or not isinstance(variance,F) or variance<0 or not 0<delta<1:
        raise ValueError('finite variance and confidence required')
    # Two-sided empirical Bernstein and Hoeffding, each using its allocated
    # failure probability. Decimal guard + outward conversion for reporting.
    with localcontext() as ctx:
        ctx.prec=70
        d=lambda x:Decimal(x.numerator)/Decimal(x.denominator)
        l=(Decimal(4)/d(F(delta))).ln()
        eb=(2*d(variance)*l/n).sqrt()+7*l/(3*(n-1))
        hf=((Decimal(2)/d(F(delta))).ln()/(2*n)).sqrt()
        return F(math.nextafter(float(min(Decimal(1),eb,hf)+Decimal('1e-50')),math.inf))


def outward(x,upper):
    y=float(x)
    return math.nextafter(y,math.inf if upper else -math.inf) if (F(y)<x if upper else F(y)>x) else y


def cell(own,pairs,weights,calls,profit,*,delta,seed,halfwidth=.05,max_power=25,prefix=(),sampler=None):
    from gto.qualification.frozen_ev_family import _freeze
    c=_freeze(dict(key='measured',own=own,pairs=pairs,weights=weights,calls=calls,profit=profit,prefix=prefix))
    if not 0<delta<1 or not math.isfinite(halfwidth) or halfwidth<=0 or type(max_power) is not int or not 18<=max_power<=25 or type(seed) is not int:
        raise ValueError('bounded confidence and sample budget required')
    weights=[F(x) for x in c['weights']];z=sum(weights)
    mass=[w*F(v)/z for w,v in zip(weights,c['calls'])];cm=sum(mass);profit=F(c['profit'])
    if cm==0:
        return dict(EV=float(profit),interval=[float(profit)]*2,n=0,exact=True,formal_precision_pass=False,proposal_precision_pass=True)
    cdf,tv=proposal([x/cm for x in mass])
    draw=native_counts if sampler is None else sampler
    rng=random.Random(seed);wins=ties=n=0;lo,hi=F(-50),F(50);trace=[]
    for k,p in enumerate(range(18,max_power+1),1):
        m=2**p-n
        w,t=draw(c['own'],c['pairs'],cdf,m,rng.getrandbits(64),c['prefix'])
        moments(m,w,t)
        wins+=w;ties+=t;n+=m
        mean,var=moments(n,wins,ties)
        spend=F(delta)/(2*k*(k+1))
        bound=100*cm*(radius(n,var,spend)+tv)
        value=profit+cm*(100*mean-50-profit)
        lo=max(lo,value-bound);hi=min(hi,value+bound)
        if lo>hi:raise ValueError('incompatible simultaneous confidence intervals')
        a,b=outward(lo,False),outward(hi,True)
        mid=a+(b-a)/2;width=math.nextafter(max(mid-a,b-mid),math.inf)
        trace.append(dict(n=n,wins=wins,ties=ties,losses=n-wins-ties,sample_variance=float(var),halfwidth=width,interval=[a,b]))
        if width<=halfwidth:break
    return dict(EV=mid,interval=[a,b],n=n,halfwidth=width,trace=trace,
                CDF_bias_upper=outward(100*cm*tv,True),exact=False,
                proposal_precision_pass=width<=halfwidth,formal_precision_pass=False)
