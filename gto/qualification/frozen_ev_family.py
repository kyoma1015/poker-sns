"""Frozen conditional EV family: simultaneous confidence, explicit work ceiling.
No training, uploads, formal acceptance or claim of verified policy provenance.
"""
import hashlib
import json
import math
from gto.qualification.bound_refinement import conditional_cell


def _freeze(cell):
    if set(cell) != {'key','own','pairs','weights','calls','profit','prefix'}:
        raise ValueError('explicit conditional EV cell fields required')
    key=cell['key'];own=tuple(cell['own']);prefix=tuple(cell['prefix'])
    if not isinstance(key,str) or not key or len(key)>256 or len(own)!=2 or len(prefix) not in (0,3,4,5):
        raise ValueError('cell identity or board length')
    seen=own+prefix
    if any(type(c) is not int or not 0<=c<52 for c in seen) or len(set(seen))!=len(seen):
        raise ValueError('distinct physical hero/board cards required')
    pairs=tuple(tuple(p) for p in cell['pairs'])
    if not pairs or any(len(p)!=2 or any(type(c) is not int or not 0<=c<52 or c in seen for c in p) or p[0]==p[1] for p in pairs):
        raise ValueError('legal physical opponent pairs required')
    if len({tuple(sorted(p)) for p in pairs})!=len(pairs):
        raise ValueError('duplicate opponent combo')
    weights=tuple(float(w) for w in cell['weights']);calls=tuple(float(w) for w in cell['calls']);profit=float(cell['profit'])
    if (len(weights)!=len(pairs) or len(calls)!=len(pairs) or
        any(not math.isfinite(w) or w<0 for w in weights) or abs(math.fsum(weights)-1)>1e-12 or
        any(not math.isfinite(w) or not 0<=w<=1 for w in calls) or not math.isfinite(profit) or not -50<=profit<=50):
        raise ValueError('normalized caller range and finite HU50 payoff required')
    return dict(key=key,own=own,prefix=prefix,pairs=pairs,weights=weights,calls=calls,profit=profit)


def evaluate_family(cells, *, family_delta, halfwidth, max_power, max_total_samples, seed, sampler=None):
    if (not math.isfinite(family_delta) or not 0<family_delta<1 or not math.isfinite(halfwidth) or halfwidth<=0
        or type(max_power) is not int or not 18<=max_power<=25 or type(max_total_samples) is not int or max_total_samples<=0
        or type(seed) is not int):
        raise ValueError('explicit bounded confidence and sampling budget required')
    frozen=[_freeze(c) for c in cells]
    if not 1<=len(frozen)<=1000 or len({c['key'] for c in frozen})!=len(frozen):
        raise ValueError('bounded unique frozen EV cell family required')
    if len(frozen)*2**max_power>max_total_samples:
        raise ValueError('family worst-case sample budget exceeded')
    frozen.sort(key=lambda c:c['key'])
    encoded=json.dumps(frozen,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    fingerprint=hashlib.sha256(encoded).hexdigest()
    cell_delta=math.nextafter(family_delta/len(frozen),0.)
    if cell_delta<=0:raise ValueError('unrepresentable family confidence allocation')
    if sampler is None:
        from gto.qualification.range_ev import equity as sampler
    out=[];total=0
    for c in frozen:
        cell_seed=int.from_bytes(hashlib.sha256(f'{seed}:{fingerprint}:{c["key"]}'.encode()).digest()[:8],'big')
        def draw(own,pairs,prob,n,s):
            return sampler(own,pairs,prob,n,s,c['prefix'])
        result=conditional_cell(c['own'],c['pairs'],c['weights'],c['calls'],c['profit'],delta=cell_delta,
                                seed=cell_seed,halfwidth=halfwidth,max_power=max_power,sampler=draw)
        total+=result['n']
        out.append(dict(key=c['key'],cell_delta=cell_delta,**result))
    return dict(frozen_inputs_sha256=fingerprint,cells=out,family_delta=family_delta,cell_delta=cell_delta,
                total_samples=total,worst_case_samples=len(frozen)*2**max_power,
                candidate_all_precision_pass=all(r['exact'] or r['proposal_precision_pass'] for r in out),
                formal_precision_pass=False,scope='frozen HU50 conditional payoff family only; no policy provenance certificate')
