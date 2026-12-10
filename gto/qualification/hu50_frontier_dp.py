"""Read-only, all-action HU frontier relaxation for fixed declared policy.

Depth and node caps produce physical continuation envelopes, never dropped
legal actions. Owner may see the entire deal. Missing policy rows are exact
uniform legal, not a reconstruction of a trained strategy.
"""
from fractions import Fraction as F
import random,time
from gto.qualification.clairvoyant_br_upper import sample_upper

def deal(native,game,deck,owner,*,depth,max_nodes):
    from gto.qualification.multiplayer_scope import checked_config
    from gto.qualification.multiplayer_joint import clone_native
    config=checked_config(game);N=len(config['stacks']);bb=config['rules']['bb']
    if N!=2 or config['stacks']!=[100,100] or owner not in (0,1):
        raise ValueError('HU50 full native game only')
    if type(depth) is not int or not 1<=depth<=8 or type(max_nodes) is not int or not 1<=max_nodes<=20000:
        raise ValueError('bounded frontier')
    if len(deck)!=52 or set(deck)!=set(range(52)):raise ValueError('complete deal')
    lo=F(-config['stacks'][owner],bb);hi=F(sum(config['stacks'])-config['stacks'][owner],bb)
    s=native.NativeState(game)
    for c in deck[:2*N]:s.apply_action(c)
    counts=dict(expanded=0,cuts=0,terminals=0,legal_edges=0)
    def visit(s,d):
        while s.is_chance_node() and not s.is_terminal():
            s.apply_action(deck[2*N+len(s.audit()['board'])])
        if s.is_terminal():
            v=s.returns()[owner]
            if int(v)!=v:raise ValueError('integer chip settlement')
            x=F(int(v),bb)
            if not lo<=x<=hi:raise ValueError('physical return')
            counts['terminals']+=1;return x,x
        if d==0 or counts['expanded']>=max_nodes:
            counts['cuts']+=1;return lo,hi
        actor=s.current_player();actions=list(s.legal_actions())
        if actor not in (0,1) or not actions or len(set(actions))!=len(actions):
            raise ValueError('complete native legal row')
        counts['expanded']+=1;counts['legal_edges']+=len(actions)
        values=[]
        for action in actions:
            child=clone_native(native,game,deck,s);child.apply_action(action)
            values.append(visit(child,d-1))
        if actor==owner:return max(x[0] for x in values),max(x[1] for x in values)
        # Uniform legal policy, declared before any sampled deal.
        return sum(x[0] for x in values)/len(values),sum(x[1] for x in values)/len(values)
    lower,upper=visit(s,depth)
    return lower,upper,counts

def evaluate(native,game,*,owner,n,seed,depth,max_nodes,delta=.001):
    if type(n) is not int or not 2<=n<=128 or type(seed) is not int or not 0<delta<1:
        raise ValueError('bounded independent HU50 sample')
    from gto.qualification.multiplayer_scope import checked_config
    c=checked_config(game);bb=c['rules']['bb'];support=(F(-100,bb),F(100,bb))
    rng=random.Random(seed);values=[];lower=[];counts=dict(expanded=0,cuts=0,terminals=0,legal_edges=0);tick=time.monotonic()
    for _ in range(n):
        deck=rng.sample(range(52),52)
        l,u,t=deal(native,game,deck,owner,depth=depth,max_nodes=max_nodes)
        lower.append(l);values.append(u)
        for k in counts:counts[k]+=t[k]
    report=sample_upper(values,support,delta)
    return dict(**report,**counts,finite_relaxed_lower_mean=float(sum(lower)/n),
        wall_seconds=time.monotonic()-tick,depth=depth,max_nodes=max_nodes,
        policy='uniform legal (declared baseline; not trained strategy)',formal_pass=False,full_native_BR_upper=None,
        scope='complete native legal edges at expanded nodes; physical continuation at every cut; sampled clairvoyant upper')
