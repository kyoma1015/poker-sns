"""Rational allocation of independent conditional draws, not a BR certificate.

Minimize sum_s w_s²/n_s for fixed integer budget, n_s>=1. Each next draw takes
the largest exact diminishing marginal reduction; exchange optimality follows
from separability/discrete convexity. The bound still requires frozen policy,
independent target-conditional draws and a proved finite-game arithmetic upper.
"""
import heapq,math
from fractions import Fraction as F
from gto.qualification.interval_br import chance_br_upper


def allocate(weights,budget):
    if not weights or any(not math.isfinite(w) or w<=0 for w in weights) or type(budget) is not int or not len(weights)<=budget<=65536:raise ValueError('bounded positive independent strata allocation')
    w=[F.from_float(float(x)) for x in weights];z=sum(w);w=[x/z for x in w]
    n=[1]*len(w);heap=[(-x*x/2,i) for i,x in enumerate(w)];heapq.heapify(heap)
    for _ in range(budget-len(w)):
        _,i=heapq.heappop(heap);n[i]+=1
        heapq.heappush(heap,(-w[i]*w[i]/(n[i]*(n[i]+1)),i))
    return n


def diagnostic(weights,budget,width=100.,delta=.0005):
    counts=allocate(weights,budget)
    atoms=[w/n for w,n in zip(weights,counts) for _ in range(n)]
    bound=chance_br_upper(None,atoms,width,delta)
    return dict(counts=counts,draws=budget,prospective_statistical_radius=bound['statistical_radius'],
        sampled_boards=0,full_native_BR_upper=None,finite_arithmetic_upper=None,
        scope='planned independent conditional-stratum allocation; no actual solver quality measurement')
