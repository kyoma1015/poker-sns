"""Paired conditional expectation BR envelope for one fixed physical deck.

All native deviator actions and positive opponent actions are retained.
The same expanded tree encloses both clairvoyant BR and original-profile
conditional expectation, replacing a noisy single baseline rollout.
Unexpanded branches retain their full physical utility interval.
No training or protected asset access.
"""
from fractions import Fraction as F
import random,time
from gto.qualification import frozen_native_br as b
from gto.qualification.frozen_all_action_ev import exact_row
from gto.qualification.clairvoyant_br_upper import sample_upper
from gto.qualification.measured_ev import outward

class Node:
    def __init__(self,state,parent,lo,hi):
        self.state=state;self.parent=parent;self.depth=0 if parent is None else parent.depth+1
        self.bl=self.pl=lo;self.bu=self.pu=hi
        self.children=None;self.owner=False;self.blocked=False
        self.target=self if lo<hi else None;self.score=2*(hi-lo)
    def refresh(self):
        if self.children is None:
            self.target=None if self.blocked or self.bl==self.bu else self
            self.score=2*(self.bu-self.bl) if self.target else F(0)
            return
        old=self.bl,self.bu,self.pl,self.pu
        if self.owner:
            self.bl=max(c.bl for _,c in self.children);self.bu=max(c.bu for _,c in self.children)
        else:
            self.bl=sum(w*c.bl for w,c in self.children);self.bu=sum(w*c.bu for w,c in self.children)
        self.pl=sum(w*c.pl for w,c in self.children);self.pu=sum(w*c.pu for w,c in self.children)
        if not (old[0]<=self.bl<=self.bu<=old[1] and old[2]<=self.pl<=self.pu<=old[3] and self.pl<=self.bu):
            raise ValueError('nonmonotone shared envelope')
        # Refine the upper-maximizing alternatives and the positive-mass
        # baseline frontier. Nonmaximizing owner alternatives cannot simply
        # be dropped: they may carry original-profile probability.
        pool=[]
        for w,c in self.children:
            if c.target is None:continue
            importance=(1 if c.bu==self.bu else 0)+w if self.owner else 2*w
            if importance:pool.append((importance*c.score,c.target))
        self.score,self.target=max(pool,key=lambda x:(x[0],-x[1].depth)) if pool and self.bu>self.pl else (F(0),None)

def propagate(n):
    while n is not None:
        n.refresh();n=n.parent

def envelope(native,game,policy,deck,owner,*,max_expansions,max_edges):
    from gto.qualification.multiplayer_joint import observation,clone_native
    if len(deck)!=52 or set(deck)!=set(range(52)) or type(max_expansions) is not int or not 1<=max_expansions<=20000 or type(max_edges) is not int or not 1<=max_edges<=100000:
        raise ValueError('explicit bounded shared frontier')
    lo,hi,bb=b.support(game,owner)
    counts=dict(expanded=0,edges=0,terminal=0,blocked=0,owner_legal_edges=0,opponent_positive_edges=0)
    def make(s,parent):
        b.advance(s,deck)
        if s.is_terminal():
            counts['terminal']+=1;x=b.terminal(s,owner,bb,lo,hi)
            return Node(None,parent,x,x)
        return Node(s,parent,lo,hi)
    root=make(b.state_root(native,game,deck),None)
    while root.target is not None and counts['expanded']<max_expansions:
        n=root.target;o=observation(n.state);n.owner=o.actor==owner
        if not o.actions or len(set(o.actions))!=len(o.actions):raise ValueError('full legal row required')
        weights=exact_row(policy,o)
        edges=[(a,w) for a,w in zip(o.actions,weights) if n.owner or w]
        if counts['edges']+len(edges)>max_edges:
            n.blocked=True;counts['blocked']+=1;propagate(n);continue
        children=[]
        for a,w in edges:
            child=clone_native(native,game,deck,n.state);child.apply_action(a)
            children.append((w,make(child,n)))
        n.children=children;n.state=None
        counts['expanded']+=1;counts['edges']+=len(edges)
        counts['owner_legal_edges' if n.owner else 'opponent_positive_edges']+=len(edges)
        propagate(n)
    gain=max(F(0),root.bu-root.pl)
    if not 0<=gain<=hi-lo:raise ValueError('physical gain support')
    return dict(br=(root.bl,root.bu),profile=(root.pl,root.pu),gain_upper=gain,counts=counts)

def evaluate(native,game,policy,*,expected_digest,owner,n,seed,max_expansions,max_edges,delta=.001):
    if policy.policy_digest!=expected_digest or type(n) is not int or not 2<=n<=512 or type(seed) is not int or not 0<delta<1:
        raise ValueError('frozen policy and predeclared independent sample required')
    lo,hi,_=b.support(game,owner);rng=random.Random(seed);gains=[];uppers=[];negbase=[];counts={}
    start=time.monotonic()
    for _ in range(n):
        r=envelope(native,game,policy,rng.sample(range(52),52),owner,max_expansions=max_expansions,max_edges=max_edges)
        gains.append(r['gain_upper']);uppers.append(r['br'][1]);negbase.append(-r['profile'][0])
        for k,x in r['counts'].items():counts[k]=counts.get(k,0)+x
    if policy.policy_digest!=expected_digest:raise ValueError('frozen policy changed')
    # One direct concentration bound on a nonnegative difference; allocate
    # a separate half-budget for the two marginal bounds (union bound).
    direct=sample_upper(gains,(F(0),hi-lo),F(delta)/2)
    br=sample_upper(uppers,(lo,hi),F(delta)/4);neg=sample_upper(negbase,(-hi,-lo),F(delta)/4)
    marginal=outward(max(F(0),F(br['upper'])+F(neg['upper'])),True)
    return dict(policy_digest=expected_digest,owner=owner,n=n,counts=counts,
        gain_upper=min(direct['upper'],marginal),paired_gain_upper=direct['upper'],
        marginal_gain_upper=marginal,mean_paired_gain_upper=direct['mean'],
        paired_sample_variance=direct['sample_variance'],BR_relaxed_upper=br['upper'],
        baseline_EV_lower=-neg['upper'],confidence=1-float(delta),seconds=time.monotonic()-start,
        full_native_BR_upper=None,formal_pass=False,learning_updates=0,
        scope='clairvoyant BR upper minus conditional profile lower on common decks; finite independent sample, not a formal certificate')
