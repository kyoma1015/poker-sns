"""All-action BR upper via independently sampled clairvoyant per-deal relaxation.

A fixed opponent policy is bound before sampling. The deviator can see the
whole deal in this relaxation, so its value is an upper, not a causal strategy.
This can shrink the physical complement but need not be tight. Confidence
assumes independent uniform draws; PRNG simulations are not a formal proof.
"""
from fractions import Fraction as F
import hashlib,json,math,random
import numpy as np
from gto.qualification.measured_ev import radius,outward

def sample_upper(values,support,delta):
    lo,hi=map(F,support);xs=list(map(F,values));n=len(xs)
    if lo>=hi or n<2 or any(not lo<=x<=hi for x in xs) or not 0<delta<1:
        raise ValueError('bounded independent upper samples required')
    normalized=[(x-lo)/(hi-lo) for x in xs]
    mean=sum(normalized)/n
    variance=sum((x-mean)**2 for x in normalized)/(n-1)
    # EB and Hoeffding get separate halves of the declared failure budget.
    r=radius(n,variance,F(delta)/2)
    upper=min(hi,lo+(hi-lo)*(mean+r))
    return dict(n=n,mean=outward(lo+(hi-lo)*mean,True),sample_variance=outward(variance*(hi-lo)**2,True),
                upper=outward(upper,True),physical_upper=outward(hi,True),confidence=1-float(delta))

def evaluate(native,game,owner,frozen_rows,*,n,seed,delta,max_nodes,max_seconds):
    from gto.qualification.multiplayer_joint import Joint
    from gto.qualification.multiplayer_scope import checked_config
    from gto.qualification.native_frontier_intervals import envelopes
    from gto.qualification.finite_br_candidate import enclose_streaming
    config=checked_config(game);players=len(config['stacks'])
    if type(owner) is not int or not 0<=owner<players or type(n) is not int or not 2<=n<=128 or type(seed) is not int or not 0<delta<1:
        raise ValueError('explicit bounded independent evaluation required')
    # Snapshot all supplied rows before RNG. Unseen rows have uniform legal
    # support by declaration; do not infer an extension of a restricted policy.
    frozen={}
    for key,row in frozen_rows.items():
        actions=tuple(row['actions']);p=tuple(float(x) for x in row['prob'])
        if not isinstance(key,str) or not actions or len(set(actions))!=len(actions) or len(p)!=len(actions) or any(not math.isfinite(x) or x<0 for x in p) or abs(math.fsum(p)-1)>1e-12:
            raise ValueError('invalid fixed legal row')
        frozen[key]=(actions,p)
    fingerprint=hashlib.sha256(json.dumps(frozen,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    stacks=config['stacks'];bb=config['rules']['bb'];lo=F(-stacks[owner],bb);hi=F(sum(stacks)-stacks[owner],bb)
    rng=random.Random(seed);values=[]
    for _ in range(n):
        deck=rng.sample(range(52),52)
        q=Joint(native,game,[deck],[1.],max_nodes=max_nodes,max_seconds=max_seconds,action_scope='native')
        pi={}
        for key,actions in q.actions.items():
            a,p=frozen.get(key,(tuple(actions),tuple([1/len(actions)]*len(actions))))
            if tuple(actions)!=a:raise ValueError('frozen policy legal action mismatch')
            pi[key]=np.asarray(p,dtype=float)
        # Exact terminal chip envelopes; one world grants the deviator full
        # deal knowledge. This upper dominates every causal unilateral policy.
        leaves=[i for i,node in enumerate(q.nodes) if node['actor']<0]
        frontier=envelopes(q,owner,leaves)
        r=enclose_streaming(q,pi,owner,frontier)
        value=min(hi,F(r['BR_interval'][1]))
        if value<lo:raise ValueError('native upper outside physical support')
        values.append(value)
    report=sample_upper(values,(lo,hi),delta)
    return dict(**report,owner=owner,policy_sha256=fingerprint,seed=seed,
                missing_rows='uniform legal',full_native_BR_upper=None,formal_pass=False,
                scope='conditional independent-deal clairvoyant BR upper for fixed declared policy; no policy provenance certificate')
