"""ISOLATED proposal: exact interval priorities, no evaluation or publication.

Only ranks supplied same-digest/same-scope evidence. Overlap is ambiguity, not a
proven order. UNKNOWN contributes no invented number. Safe upper-reduction uses
the existing enclose export-excess certificate, not an incorrect one-ULP claim.
"""
from fractions import Fraction as F


def number(x):
    if x is None or isinstance(x,bool):raise ValueError('finite rational required')
    try:return F(x)
    except (ValueError,TypeError,OverflowError,ZeroDivisionError):raise ValueError('finite rational required') from None


def upper_reduction(base, refined):
    """Bound exact upper-envelope decrease; original EV error is a different target."""
    def endpoints(r):
        interval=r['BR_interval']
        if len(interval)!=2:raise ValueError('BR interval required')
        lo,hi=map(number,interval)
        excess=number(r['interval_export_width_excess_upper']['BR'])
        if lo>hi or excess<0:raise ValueError('ordered interval and nonnegative export evidence')
        # Total export excess bounds the upper endpoint's excess individually.
        return hi-excess,hi
    blo,bhi=endpoints(base);rlo,rhi=endpoints(refined)
    return [str(max(F(0),blo-rhi)),str(max(F(0),bhi-rlo))]


def rank(rows, *, policy_digest,scope,kind):
    if not all(isinstance(x,str) and x for x in (policy_digest,scope,kind)):raise ValueError('explicit evidence identity')
    rows=list(rows)
    if not rows:raise ValueError('nonempty supplied evidence required')
    parsed={};unknown=[]
    for r in rows:
        key=r['id']
        if not isinstance(key,str) or not key or key in parsed or key in unknown:raise ValueError('unique evidence id')
        if (r['policy_digest'],r['scope'],r['kind'])!=(policy_digest,scope,kind):raise ValueError('mixed evidence identity')
        interval=r['interval']
        if interval is None:unknown.append(key);continue
        if not isinstance(interval,(list,tuple)) or len(interval)!=2:raise ValueError('two interval endpoints')
        lo,hi=map(number,interval)
        if lo<0 or lo>hi:raise ValueError('ordered nonnegative uncertainty interval')
        parsed[key]=(lo,hi)
    edges=sorted((a,b) for a,x in parsed.items() for b,y in parsed.items() if a!=b and x[0]>y[1])
    maximal=sorted(a for a in parsed if not any(b==a for _,b in edges))
    return dict(policy_digest=policy_digest,scope=scope,kind=kind,
        intervals={k:[str(x) for x in v] for k,v in sorted(parsed.items())},
        proven_greater_than=[list(e) for e in edges],maximal_unresolved_candidates=maximal,
        UNKNOWN=sorted(unknown),complete_population_rank=not unknown,
        unique_proven_maximum=maximal[0] if len(maximal)==1 and not unknown else None,
        full_native_BR_upper=None,formal_pass=False)
