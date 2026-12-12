"""Fixed pre-sampling budgets for untouched physical-combo jam EV cells.

Exact opponent call mass determines the worst-case sufficient sample budget;
no pilot samples or observed equity are used to select n. Existing successful
cell receipts must be excluded by the caller's explicit pinned work plan.
This is a credential-free evaluator component, not an authorization mechanism.
"""
from fractions import Fraction as F
import hashlib,math,time
from gto.qualification import joint_jam_ev as jam,measured_ev as ev

MAX_N=2**25
TARGET=F(49,1000)  # 0.001 BB safety reserve below 0.05 reporting threshold
GRID_TV=F(15925,2**53)

def mass(group,pairs,weights,calls):
    if (not group or len(set(map(tuple,group)))!=len(group) or len(pairs)!=len(weights)
        or len(pairs)!=len(calls) or len(set(map(tuple,pairs)))!=len(pairs)
        or any(len(h)!=2 or len(set(h))!=2 or any(type(c) is not int or not 0<=c<52 for c in h) for h in list(group)+list(pairs))
        or any(type(w) is not int or w<0 for w in weights)
        or any(not 0<=F(c)<=1 for c in calls)):
        raise ValueError('exact physical pre-sampling inputs')
    total=0;call=F(0)
    for own in group:
        own=set(own)
        for other,w,c in zip(pairs,weights,calls):
            if w and not own.intersection(other):
                total+=w;call+=w*F(c)
    return None if total==0 else call/total

def worst_radius(n,call_mass):
    # For Xi in [0,1], unbiased sample variance <= n/(4(n-1)).
    # Quantized CDF discrepancy <= number of cells / 2**53.
    return 100*call_mass*(ev.radius(n,F(n,4*(n-1)),jam.DELTA/2)+GRID_TV)

def samples(call_mass):
    if call_mass is None or call_mass==0:return 0
    if not isinstance(call_mass,F) or not 0<call_mass<=1:
        raise ValueError('exact nonnegative conditional call mass')
    if worst_radius(MAX_N,call_mass)>TARGET:return MAX_N
    lo,hi=2,MAX_N
    while lo<hi:
        mid=(lo+hi)//2
        if worst_radius(mid,call_mass)<=TARGET:hi=mid
        else:lo=mid+1
    return lo

def prepare(native,game,policy,context,labels,*,expected_digest,completed,max_samples):
    from gto.abstract.model import CLASSES,classes
    if policy.policy_digest!=expected_digest or context not in jam.CONTEXTS:
        raise ValueError('exact frozen policy and declared context')
    labels=tuple(labels);completed=tuple(completed)
    if (not labels or len(set(labels))!=len(labels) or not set(labels)<=set(CLASSES)
        or len(set(completed))!=len(completed) or not set(completed)<=set(CLASSES)
        or set(labels)&set(completed) or type(max_samples) is not int or max_samples<0):
        raise ValueError('explicit fresh cells, no successful-cell repeat')
    hero,pairs,weights,calls,profit=jam.table(native,game,policy,jam.CONTEXTS[context])
    groups=dict(zip(CLASSES,classes()))
    plan={label:samples(mass(groups[label],pairs,weights,calls)) for label in labels}
    if sum(plan.values())>max_samples:raise ValueError('aggregate pre-sampling budget exceeded')
    if policy.policy_digest!=expected_digest:raise ValueError('policy changed during plan')
    return (hero,pairs,weights,calls,profit,groups,plan)

def evaluate(native,game,policy,context,labels,*,expected_digest,completed,max_samples,seed):
    if type(seed) is not int:raise ValueError('fixed independent seed')
    start=time.monotonic()
    hero,pairs,weights,calls,profit,groups,plan=prepare(native,game,policy,context,labels,
        expected_digest=expected_digest,completed=completed,max_samples=max_samples)
    rows={}
    for label,n in plan.items():
        # A zero-call or zero-range cell is exact/unknown; the existing
        # cell evaluator performs the independent mass checks without draws.
        s=int.from_bytes(hashlib.sha256(f'jam-planned-v1:{seed}:{context}:{label}'.encode()).digest()[:8],'big')
        row=jam.cell(groups[label],pairs,weights,calls,profit,n=max(2,n),seed=s)
        if row['n']!=n:raise ValueError('predeclared sample count mismatch')
        rows[label]=row
    if policy.policy_digest!=expected_digest:raise ValueError('policy changed')
    return dict(policy_digest=expected_digest,context=context,hero=hero,rows=rows,
        planned_samples=sum(plan.values()),samples=sum(r['n'] for r in rows.values()),
        precision_cells=sum(r.get('proposal_precision_pass',False) for r in rows.values()),
        seconds=time.monotonic()-start,learning_updates=0,formal_pass=False)
