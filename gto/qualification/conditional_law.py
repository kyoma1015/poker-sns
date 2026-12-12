"""Independent combinatorial oracle for the existing13-stratum public sampler.
No learning or quality adoption. The ideal uniform-random-bit premise is the
same premise as Monte Carlo confidence bounds, not a PRNG security theorem.
"""
import itertools,math
from fractions import Fraction as F
import numpy as np
from gto.qualification import stream_chance as source
from gto.qualification.fullstreet_solver import public_code
from gto.qualification.stream_multiplayer import systematic_indices


def _flop(cards):
    ranks=[c//4+2 for c in cards];pair=len(set(ranks))!=3;mono=len({c%4 for c in cards})==1
    low=[1 if r==14 else r for r in ranks]
    connected=not pair and (max(ranks)-min(ranks)<=4 or max(low)-min(low)<=4)
    return pair,mono,connected


def verify(K=13):
    if type(K) is not int or not 1<=K<=64:raise ValueError('existing bounded public batch')
    counts={};representatives={}
    for flop in itertools.combinations(range(52),3):
        key=_flop(flop)
        if key!=source.flop_features(flop):raise ValueError('independent flop partition')
        counts[key]=counts.get(key,0)+1;representatives.setdefault(key,flop)
    table={};tail_counts={}
    for (paired,mono,connected),flop in representatives.items():
        remain=[c for c in range(52) if c not in flop];actual={}
        for turn,river in itertools.permutations(remain,2):
            board=list(flop)+[turn,river]
            # Independent rank multiplicity code, compared to existing encoder.
            code=sum((len(set(c//4 for c in board[:n]))<n)<<(5-n) for n in (3,4,5))
            if public_code(board)!=code:raise ValueError('ordered turn/river partition')
            actual[code]=actual.get(code,0)+1
        expected={7:49*48} if paired else {0:40*36,1:40*12,3:9*48}
        if actual!=expected:raise ValueError('exact continuation counts')
        tail_counts[str((paired,mono,connected))]=actual
        for code,ways in actual.items():table[code,mono,connected]=F(counts[paired,mono,connected]*ways,22100*49*48)
    if len(table)!=13 or sum(table.values())!=1:raise ValueError('complete public chance partition')
    target=source.strata()
    if table.keys()!=target.keys() or any(float(v)!=target[k] for k,v in table.items()):raise ValueError('source stratum probabilities')
    # Uniform continuous systematic offset integrates each stratum's expected
    # count EXACTLY; correlations inside one batch are retained, not called IID.
    ordered=sorted(table);weights=[table[k] for k in ordered];cdf=list(itertools.accumulate(weights));cuts={F(0),F(1)}
    for c in cdf:
        for j in range(K):
            u=K*c-j
            if 0<u<1:cuts.add(u)
    expected=[F(0)]*13;cuts=sorted(cuts)
    for a,b in zip(cuts,cuts[1:]):
        u=(a+b)/2;ids=[next(i for i,c in enumerate(cdf) if (u+j)/K<c) for j in range(K)]
        if systematic_indices([float(v) for v in weights],K,float(u))!=ids:raise ValueError('source systematic midpoint oracle')
        for i in ids:expected[i]+=(b-a)/K
    if expected!=weights:raise ValueError('systematic target expectation')
    # Actual cumsum values have exact binary-rational values. For the remaining
    # (u+j)/K roundings, 4*epsilon is a conservative absolute position envelope.
    # A grid53 uniform offset contributes at most2/(K*2^53) per CDF boundary.
    # TV of the categorical marginal <=sum internal CDF deviations.
    floating=np.cumsum([float(v) for v in weights]);floating[-1]=1.
    cdf_error=sum(abs(F.from_float(float(x))-c) for x,c in zip(floating[:-1],cdf[:-1]))
    tv=min(F(1),cdf_error+12*(4*F.from_float(np.finfo(float).eps)+F(2,K*(1<<53))))
    minp=min(weights)
    return dict(strata=13,K=K,flops_enumerated=22100,representative_ordered_tails=sum(sum(v.values()) for v in tail_counts.values()),
        probabilities={str(k):str(v) for k,v in table.items()},sum_probability='1',
        ideal_systematic_marginals_exact=True,source_midpoint_oracle=True,
        float_cdf_grid53_marginal_TV_upper=str(tv),float_cdf_grid53_marginal_TV_upper_float=float(tv),
        conditional_rejection_failure_log_upper=str(-200000*minp),
        uniform_bit_premise=True,PRNG_security_or_independence_proved=False,
        native_floating_integration_error_upper=None,formal_precision_cells=0,
        scope='public board marginal; batch offsets independent, within-batch boards NOT IID')
