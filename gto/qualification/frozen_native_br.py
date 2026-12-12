"""Bounded full-native BR relaxation for an actual frozen total causal policy.

No replacement/fallback injected. On each independent uniform deck, the
deviator is allowed full information; all legal deviator actions included.
Opponent action rows are the exact normalized frozen-policy probabilities.
Unexpanded branches use a physical upper, not zero. Also bound the original
profile EV on independent action tapes to obtain an upper on unilateral gain.
These are conditional confidence bounds, NOT a formal convergence certificate.
"""
from fractions import Fraction as F
import random,time
from gto.qualification.frozen_all_action_ev import exact_row
from gto.qualification.clairvoyant_br_upper import sample_upper
from gto.qualification.measured_ev import outward
from gto.qualification.archived_integer_ev import integer_weights

def state_root(native,game,deck):
    s=native.NativeState(game)
    for c in deck[:4]:s.apply_action(c)
    return s

def support(game,owner):
    from gto.qualification.multiplayer_scope import checked_config
    c=checked_config(game)
    if len(c['stacks'])!=2 or owner not in (0,1) or c['rules']['bba'] or F(c['rules']['rake_rate']):
        raise ValueError('HU zero ante/rake only')
    bb=c['rules']['bb']
    return F(-c['stacks'][owner],bb),F(c['stacks'][1-owner],bb),bb

def advance(s,deck):
    while s.is_chance_node() and not s.is_terminal():
        s.apply_action(deck[4+len(s.audit()['board'])])

def terminal(s,owner,bb,lo,hi):
    chips=s.returns()
    if any(int(x)!=x for x in chips) or sum(chips)!=0:raise ValueError('native integer zero-sum settlement')
    x=F(int(chips[owner]),bb)
    if not lo<=x<=hi:raise ValueError('physical return')
    return x

def upper_deal(native,game,policy,deck,owner,*,depth,max_nodes):
    from gto.qualification.multiplayer_joint import observation,clone_native
    if type(depth) is not int or not 1<=depth<=12 or type(max_nodes) is not int or not 1<=max_nodes<=20000:
        raise ValueError('explicit bounded frontier')
    if len(deck)!=52 or set(deck)!=set(range(52)):raise ValueError('full deck')
    lo,hi,bb=support(game,owner);counts=dict(expanded=0,cuts=0,terminal=0,owner_legal_edges=0,opponent_positive_edges=0)
    def visit(s,d):
        advance(s,deck)
        if s.is_terminal():
            counts['terminal']+=1;v=terminal(s,owner,bb,lo,hi);return v,v
        if d==0 or counts['expanded']>=max_nodes:
            counts['cuts']+=1;return lo,hi
        o=observation(s);counts['expanded']+=1
        if not o.actions or len(set(o.actions))!=len(o.actions):raise ValueError('complete native legal row')
        is_owner=o.actor==owner
        weights=[F(1)]*len(o.actions) if is_owner else exact_row(policy,o)
        edges=[(a,w) for a,w in zip(o.actions,weights) if w]
        counts['owner_legal_edges' if is_owner else 'opponent_positive_edges']+=len(edges)
        values=[]
        for a,w in edges:
            child=clone_native(native,game,deck,s);child.apply_action(a)
            l,u=visit(child,d-1);values.append((w,l,u))
        if is_owner:return max(v[1] for v in values),max(v[2] for v in values)
        return sum(w*l for w,l,u in values),sum(w*u for w,l,u in values)
    l,u=visit(state_root(native,game,deck),depth)
    return l,u,counts

def baseline_deal(native,game,policy,deck,owner,tape):
    from gto.qualification.multiplayer_joint import observation
    lo,hi,bb=support(game,owner);s=state_root(native,game,deck);rng=random.Random(tape)
    for _ in range(512):
        advance(s,deck)
        if s.is_terminal():return terminal(s,owner,bb,lo,hi)
        o=observation(s);w=integer_weights(exact_row(policy,o));x=rng.randrange(sum(w));acc=0
        for a,p in zip(o.actions,w):
            acc+=p
            if x<acc:s.apply_action(a);break
        else:raise ValueError('invalid exact policy tape')
    raise ValueError('baseline rollout cap')

def evaluate(native,game,policy,*,expected_digest,owner,n,seed,depth,max_nodes,delta=.001):
    if policy.policy_digest!=expected_digest:raise ValueError('frozen policy identity mismatch')
    if type(n) is not int or not 2<=n<=512 or type(seed) is not int or not 0<delta<1:
        raise ValueError('predeclared bounded sample required')
    lo,hi,_=support(game,owner);rng=random.Random(seed);uppers=[];negbase=[];counts={}
    start=time.monotonic()
    for _ in range(n):
        deck=rng.sample(range(52),52);tape=rng.getrandbits(128)
        _,u,c=upper_deal(native,game,policy,deck,owner,depth=depth,max_nodes=max_nodes)
        v=baseline_deal(native,game,policy,deck,owner,tape)
        # A realized payoff need not be below its conditional expectation.
        # The two expected values are bounded separately with a union bound.
        if not lo<=u<=hi or not lo<=v<=hi:raise ValueError('physical sample support')
        uppers.append(u);negbase.append(-v)
        for k,x in c.items():counts[k]=counts.get(k,0)+x
    if policy.policy_digest!=expected_digest:raise ValueError('frozen policy changed')
    br=sample_upper(uppers,(lo,hi),F(delta)/2)
    neg=sample_upper(negbase,(-hi,-lo),F(delta)/2)
    gain=max(F(0),F(br['upper'])+F(neg['upper']))
    return dict(policy_digest=expected_digest,owner=owner,n=n,counts=counts,BR_relaxed_upper=br['upper'],
                baseline_EV_lower=-neg['upper'],gain_upper=outward(gain,True),
                confidence=1-float(delta),wall_seconds=time.monotonic()-start,
                full_native_BR_upper=None,formal_pass=False,learning_updates=0,
                scope='all native deviator actions; fixed original row provider; clairvoyant relaxation; unresolved frontier physical support')
