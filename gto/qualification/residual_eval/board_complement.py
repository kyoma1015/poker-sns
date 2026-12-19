"""Exact forced-showdown board credit + conditional residual sampling.

Only preflop all-in leaves of the frozen HU law can receive board credit.
A complete physical world is redrawn when it belongs to an integrated shard.
The turn integral for those leaves excludes precisely the credited rivers.
An aggregate receipt verifies arithmetic, not independent native provenance.
"""
from fractions import Fraction as F
from types import SimpleNamespace
from math import comb
from . import (allin_board_batch as batch, board_shard_contract as shards,
               suit_orbit_rank as orbit, rational_wire as wire,
               frontier_fold, frontier_fold_math, residual_rollout as old)

# The frozen native build uses a comparison rank vector based only on ranks
# (card//4), suit equality (card%4), and rank multiplicities. A simultaneous
# suit permutation preserves every such comparison, not the policy reach.
# Do not opt in for a different build even if a sampled symmetry test passes.
NATIVE_SHA='b51805c9bdd56b65121c398be32cb0db54811cf511e90ecc89dde91cdec1b8a9'
START=0
MAX_BOARDS=4096
SECONDS=8.
MAX_REJECTIONS=128

def manifest():
    return dict(context='vs_3bet10p5',order=orbit.ORDER,start=START,max_boards=MAX_BOARDS,
                seconds=int(SECONDS),native_SHA=NATIVE_SHA,rejection_cap=MAX_REJECTIONS,
                river='exact-conditioned-complement-v1')

def rank_witness(binary_sha):
    return binary_sha==NATIVE_SHA

def sources():
    return (batch,shards,orbit,batch.allin_board_math,batch.allin_integer_kernel,batch.native_rank_order)

def checked(meta):
    if not isinstance(meta,dict) or set(meta)!={'plan','shard','boards','native_rank_calls','kernel_evaluations','allin_leaves','formal_pass'} or meta['formal_pass'] is not False:
        raise ValueError('board complement receipt shape')
    plan=shards.checked_plan(meta['plan'])
    if plan['engine_sha256']!=batch.engine_identity(orbit.ORDER):
        raise ValueError('board complement engine identity')
    n,r,k,l=(meta[f] for f in ('boards','native_rank_calls','kernel_evaluations','allin_leaves'))
    if any(type(x) is not int for x in (n,r,k,l)) or not 0<=n<=MAX_BOARDS or not 0<=l<=129 or not 0<=r<=1081*n or not 0<=k<=n*l:
        raise ValueError('board complement work counts')
    s=meta['shard']
    if n:
        if not l or not r or r%1081 or not k or not isinstance(s,dict) or s!=shards.shard(plan,START,START+n,s['mass'],s['ev']):
            raise ValueError('canonical contiguous board credit')
    elif s is not None or r or k:
        raise ValueError('zero coverage cannot credit mass')
    keys=plan['den']
    m={h:wire.parse(s['mass'][h]) if n else F(0) for h in keys}
    v={h:wire.parse(s['ev'][h]) if n else F(0) for h in keys}
    for h in keys:
        if m[h]>wire.parse(plan['eligible'][h])*F(n,comb(48,5)):
            raise ValueError('board credit exceeds compatible physical coverage')
    return plan,m,v

def capture(native,game,policy,q,*,verify,seconds=SECONDS):
    """One shared bounded deterministic shard; never extrapolate unfinished work."""
    if batch.sha(native.__file__)!=NATIVE_SHA:
        raise ValueError('unapproved native rank binary')
    result=batch.evaluate(native,game,policy,q,expected_digest=q.digest,verify_unchanged=verify,
        max_boards=MAX_BOARDS,start_board=START,seconds=seconds,board_order=orbit.ORDER,
        verify_rank_suit_equivariance=rank_witness)
    meta=dict(plan=result['board_plan'],shard=result['board_shard'],boards=result['boards_integrated'],
              native_rank_calls=result['native_rank_calls'],kernel_evaluations=result['kernel_evaluations'],
              allin_leaves=result['allin_leaves'],formal_pass=False)
    plan,m,v=checked(meta)
    if plan['law_sha256']!=batch.law_identity(q):
        raise ValueError('board credit original reach identity')
    covered=frozenset(orbit.board_at(i) for i in range(START,START+meta['boards']))
    if len(covered)!=meta['boards']:
        raise ValueError('duplicate physical board')
    leaves={l.ident:l.coefficients for l in q.leaves if l.kind=='allin_showdown'}
    if len(leaves)!=meta['allin_leaves']:
        raise ValueError('board credit leaf mismatch')
    return meta,covered,leaves,m,v

def verify_aggregate(meta,fold,cells,remaining_leaves,parse):
    """Independent parent transfer audit from post-Fold to post-board cells."""
    plan,m,v=checked(meta)
    if set(plan['den'])!=set(cells) or meta['allin_leaves']>remaining_leaves or tuple(map(parse,plan['support']))!=(F(-50),F(50)):
        raise ValueError('board credit class/support identity')
    original={}
    for h,c in cells.items():
        z,t,tm=map(parse,(plan['den'][h],plan['terminal'][h],plan['terminal_mass'][h]))
        if not z:
            if c.get('status')!='ZERO_ACTUAL_REACH':raise ValueError('zero reach board cell')
            original[h]=c;continue
        if c.get('status')=='ZERO_ACTUAL_REACH' or parse(c['reach_mass'])!=z:
            raise ValueError('board credit changed reach')
        if parse(c['residual_mass'])!=(z-tm-m[h])/z or parse(c['terminal_contribution'])!=(t+v[h])/z:
            raise ValueError('board credit transfer mismatch')
        original[h]=dict(c,residual_mass=wire.text((z-tm)/z),terminal_contribution=wire.text(t/z))
    return frontier_fold_math.verify_aggregate(fold,original,remaining_leaves,parse)

def excluded(world,covered,leaves):
    return world.leaf in leaves and tuple(sorted(world.deck[4:9])) in covered

class PreparedBoardComplement(frontier_fold.PreparedFrontierFold):
    """Maintain original proposal law and sample only its uncredited complement."""
    def __init__(self,*args,board_credit,**kwargs):
        super().__init__(*args,**kwargs)
        _,self._covered,self._allin,m,v=board_credit
        self._proposal=self.mixture
        h=self._proposal.label
        t=self._proposal.terminal+v[h];tm=self._proposal.terminal_mass+m[h]
        z=self._proposal.z;residual=self._proposal.residual-m[h]
        if not 0<=residual<=z or tm+residual!=z or not self.support[0]*tm<=t<=self.support[1]*tm:
            raise ValueError('exact complement partition')
        self.mixture=SimpleNamespace(z=z,terminal=t,terminal_mass=tm,residual=residual)

    def _sample_world(self,rng,budget):
        for _ in range(MAX_REJECTIONS):
            budget.check()
            world=old.sample_world(self._proposal,self.hero,rng,check=budget.check)
            if not excluded(world,self._covered,self._allin):return world
        raise TimeoutError('board complement rejection cap')

    def _value(self,world,provider,verify,budget,count):
        if not self._covered or world.leaf not in self._allin:
            return super()._value(world,provider,verify,budget,count)
        # For a retained all-in world, conditioning on private cards and the
        # ordered first four board cards leaves a uniform uncredited river.
        # The original 44-river integral would reintroduce excluded boards.
        budget.begin();old._verify(provider,self.digest,verify)
        try:
            board=world.deck[4:8];private=world.deck[:4]
            if len(world.deck)!=52 or set(world.deck)!=set(range(52)) or excluded(world,self._covered,self._allin):
                raise ValueError('retained physical board required')
            c0,c1=self._allin[world.leaf]
            if c1<=0 or c0!=-c1/2:raise ValueError('native matched pot coefficients')
            def rank(cards):
                r=self.native.rank7(list(cards))
                if type(r) not in (list,tuple) or not 1<=len(r)<=16 or any(type(x) is not int for x in r):
                    raise ValueError('native rank vector required')
                return tuple(r)
            wins=ties=n=0
            for river in range(52):
                budget.check()
                if river in private or river in board or tuple(sorted(board+(river,))) in self._covered:continue
                full=board+(river,)
                x,y=(rank(private[2*p:2*p+2]+full) for p in (self.hero,1-self.hero))
                wins+=int(x>y);ties+=int(x==y);n+=1
            if not n or n>44:raise ValueError('nonempty conditioned river population')
            count(4)
            return c0+c1*F(2*wins+ties,2*n)
        finally:
            old._verify(provider,self.digest,verify);budget.check()
