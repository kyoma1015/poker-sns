"""Best-first conservative full-action BR envelope per fixed physical deal.
Refines the root upper by exact positive opponent mass and all current
maximizing owner alternatives. Every unexpanded action remains represented
by its physical support. No assumed opponent fold, no strategy changes.
"""
from fractions import Fraction as F
import random,time
from gto.qualification import frozen_native_br as b
from gto.qualification.frozen_all_action_ev import exact_row
from gto.qualification.clairvoyant_br_upper import sample_upper
from gto.qualification.measured_ev import outward

class Node:
    def __init__(self,state,parent,lo,hi):
        self.state=state;self.parent=parent;self.lo=lo;self.hi=hi
        self.depth=0 if parent is None else parent.depth+1
        self.children=None;self.owner=False;self.blocked=False
        self.target=self if lo<hi else None;self.score=hi-lo

def refresh(node):
    if node.children is None:
        node.target=None if node.blocked or node.lo==node.hi else node
        node.score=node.hi-node.lo if node.target else F(0)
        return
    oldlo,oldhi=node.lo,node.hi
    if node.owner:
        node.lo=max(c.lo for _,c in node.children);node.hi=max(c.hi for _,c in node.children)
        pool=[(c.score,c.target) for _,c in node.children if c.hi==node.hi and c.target is not None]
    else:
        node.lo=sum(w*c.lo for w,c in node.children);node.hi=sum(w*c.hi for w,c in node.children)
        pool=[(w*c.score,c.target) for w,c in node.children if c.target is not None]
    if not oldlo<=node.lo<=node.hi<=oldhi:raise ValueError('BR envelope not monotone')
    node.score,node.target=max(pool,key=lambda x:(x[0],-x[1].depth)) if pool and node.lo<node.hi else (F(0),None)

def propagate(node):
    while node is not None:
        refresh(node);node=node.parent

def upper_deal(native,game,policy,deck,owner,*,max_expansions,max_edges):
    from gto.qualification.multiplayer_joint import observation,clone_native
    if (len(deck)!=52 or set(deck)!=set(range(52))
        or type(max_expansions) is not int or not 1<=max_expansions<=20000
        or type(max_edges) is not int or not 1<=max_edges<=100000):
        raise ValueError('explicit bounded full-deal frontier')
    lo,hi,bb=b.support(game,owner)
    counts=dict(expanded=0,edges=0,terminal=0,blocked=0,owner_legal_edges=0,opponent_positive_edges=0)
    def make(s,parent):
        b.advance(s,deck)
        if s.is_terminal():
            counts['terminal']+=1;x=b.terminal(s,owner,bb,lo,hi);return Node(None,parent,x,x)
        return Node(s,parent,lo,hi)
    root=make(b.state_root(native,game,deck),None)
    while root.target is not None and counts['expanded']<max_expansions:
        n=root.target;o=observation(n.state);n.owner=o.actor==owner
        if not o.actions or len(set(o.actions))!=len(o.actions):raise ValueError('full legal row required')
        weights=[F(1)]*len(o.actions) if n.owner else exact_row(policy,o)
        edges=[(a,w) for a,w in zip(o.actions,weights) if w]
        if counts['edges']+len(edges)>max_edges:
            n.blocked=True;counts['blocked']+=1;propagate(n);continue
        children=[]
        for a,w in edges:
            child=clone_native(native,game,deck,n.state);child.apply_action(a)
            children.append((w,make(child,n)))
        # Every legal owner action and positive-probability opponent action
        # has a child before the physical frontier is replaced.
        n.children=children;n.state=None
        counts['expanded']+=1;counts['edges']+=len(edges)
        counts['owner_legal_edges' if n.owner else 'opponent_positive_edges']+=len(edges)
        propagate(n)
    return root.lo,root.hi,counts

def evaluate(native,game,policy,*,expected_digest,owner,n,seed,max_expansions,max_edges,delta=.001):
    if policy.policy_digest!=expected_digest or type(n) is not int or not 2<=n<=512 or type(seed) is not int or not 0<delta<1:
        raise ValueError('frozen policy and predeclared independent sample required')
    lo,hi,_=b.support(game,owner);rng=random.Random(seed);uppers=[];negbase=[];counts={}
    start=time.monotonic()
    for _ in range(n):
        deck=rng.sample(range(52),52);tape=rng.getrandbits(128)
        _,u,c=upper_deal(native,game,policy,deck,owner,max_expansions=max_expansions,max_edges=max_edges)
        v=b.baseline_deal(native,game,policy,deck,owner,tape)
        # u bounds the conditional EXPECTED clairvoyant response, not every
        # realization of the stochastic profile. A favorable opponent draw
        # can produce v > u without violating any BR inequality.
        if not lo<=u<=hi or not lo<=v<=hi:raise ValueError('physical sample support')
        uppers.append(u);negbase.append(-v)
        for k,x in c.items():counts[k]=counts.get(k,0)+x
    if policy.policy_digest!=expected_digest:raise ValueError('frozen policy changed')
    br=sample_upper(uppers,(lo,hi),F(delta)/2);neg=sample_upper(negbase,(-hi,-lo),F(delta)/2)
    return dict(policy_digest=expected_digest,owner=owner,n=n,counts=counts,mean_deal_upper=outward(sum(uppers)/n,True),
        BR_relaxed_upper=br['upper'],baseline_EV_lower=-neg['upper'],
        gain_upper=outward(max(F(0),F(br['upper'])+F(neg['upper'])),True),confidence=1-float(delta),
        seconds=time.monotonic()-start,full_native_BR_upper=None,formal_pass=False,learning_updates=0,
        scope='best-first complete legal action relaxation, fixed causal opponent; finite independent sample, no formal certificate')
