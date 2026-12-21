"""Bounded exact full-board integration of high-mass private-pair suit orbits.

The frozen policy is never assumed suit symmetric. Only the payoff of a forced
showdown is invariant under global suit relabeling; preserve every physical
reach product, and remove exactly the credited private stratum from sampling.
The existing pinned active library exports precision_exact and remains the
reference. Only the explicit population plan builds a child-private temporary
rank kernel; no policy changes, asset writes or evaluation authorization here.
"""
import ctypes as C
import time
from fractions import Fraction as F
from pathlib import Path
from math import comb
from types import SimpleNamespace
from . import (allin_board_batch as batch, allin_integer_kernel as ints,
    board_shard_contract as shards, rational_wire as wire, frontier_fold,
    frontier_fold_math, pair_complement, rank_population, residual_rollout as old)

ACTIVE_SHA='33e86d3a4babeb8ad3ae4a69e284739949d5f4886b47a20eb9cfb7c5f34dca2a'
NATIVE_SHA='b51805c9bdd56b65121c398be32cb0db54811cf511e90ecc89dde91cdec1b8a9'
SOURCE_SHA='7b1ac459ea0794c76b64321fe3242eae710c4b1995bcbd1b4030257df328e79a'
SOURCE=Path(__file__).resolve().parents[2]/'abstract/precision_native.cc'
BOARD_COUNT=comb(48,5)
MAX_ORBITS=64
POPULATION_KERNELS=2048
SECONDS=20.
REJECTION_CAP=100000

def manifest(direct=False,population=False):
    if type(direct) is not bool or type(population) is not bool or population and not direct:raise ValueError("explicit private orbit mode")
    cap=POPULATION_KERNELS if population else MAX_ORBITS
    result=dict(context='vs_3bet10p5',active_SHA=ACTIVE_SHA,native_SHA=NATIVE_SHA,
                equity_source_SHA=SOURCE_SHA,board_count=BOARD_COUNT,seconds=int(SECONDS),
                max_orbits=MAX_ORBITS,rejection_cap=REJECTION_CAP,flop_runouts=990,order='max-class-mass-then-canonical-v1')
    if direct:
        result.update(max_orbits=2*cap,max_kernel_evaluations=cap,
                      order='max-combined-class-mass-then-seat-unordered-v1',
                      complement=pair_complement.manifest(population),support_stop='exact-physical-support-before-sampling-v1')
        del result['rejection_cap']
    if population:
        result['context']=['rfi','vs_open3','vs_3bet10p5']
        result['rank_population']=rank_population.manifest()
    return result

def canonical(h,o):
    """First-occurrence suits, considering both orders only for pocket pairs.

    Canonicalize under S4 and within each unordered hand, never exchange seats.
    All permutations of the same suits in the four cards induce the same
    restricted-growth sequence; the within-pair alternatives cover ties.
    """
    def orders(x):return (x,x[::-1]) if x[0]//4==x[1]//4 else (x,)
    images=[]
    for a in orders(h):
        for b in orders(o):
            suits={};cs=[]
            for c in a+b:
                s=c%4
                if s not in suits:suits[s]=len(suits)
                cs.append(4*(c//4)+suits[s])
            images.append(tuple(sorted(cs[:2])+sorted(cs[2:])))
    return min(images)

class EquityKernel:
    def __init__(self,native,path):
        # Bind the already-loaded frozen active binary, not a lookalike
        # compiled during evaluation. Both source and binary are pinned.
        if batch.sha(native.__file__)!=NATIVE_SHA or batch.sha(path)!=ACTIVE_SHA or batch.sha(SOURCE)!=SOURCE_SHA:
            raise ValueError('pinned active/native rank identity')
        self._lib=C.CDLL(str(Path(path).resolve()))
        self._fn=self._lib.precision_exact
        self._fn.argtypes=[C.POINTER(C.c_int),C.POINTER(C.c_int),C.c_int,C.POINTER(C.c_uint64)]
        self._fn.restype=C.c_int

    def counts(self,private,board=()):
        private,board=tuple(private),tuple(board)
        if len(private)!=4 or len(board) not in (0,3) or len(set(private+board))!=len(private+board) or any(type(c) is not int or not 0<=c<52 for c in private+board):
            raise ValueError('physical exact payoff cards')
        h=(C.c_int*4)(*private);b=(C.c_int*3)(*board) if board else None;out=(C.c_uint64*3)()
        if self._fn(h,b,len(board),out)!=0 or sum(out)!=comb(48-len(board),5-len(board)):
            raise ValueError('complete exact forced showdown population')
        return tuple(out)

def bind(native,policy):
    # nut_completion -> aligned_policy -> sampling_policy -> restored q.lib.
    # Do not modify that library's ctypes function settings or any frozen state.
    return EquityKernel(native,policy.base.base.q.lib._name)

def engine(direct=False,population=False):
    identity=dict(manifest=manifest(direct,population),implementation=batch.sha(__file__))
    if direct:identity['complement_source']=batch.sha(pair_complement.__file__)
    return shards.digest(identity)

def capture(native,game,policy,q,*,verify,seconds=SECONDS,direct=False,population=False):
    if type(direct) is not bool or type(population) is not bool or population and not direct or type(seconds) not in (int,float) or not 0<seconds<=SECONDS or not callable(verify):
        raise ValueError('bounded pair-orbit credit')
    t=time.monotonic();hard=t+seconds;soft=t+seconds*.85
    def guard():
        if time.monotonic()>=hard:raise TimeoutError('pair orbit hard deadline')
        if policy.policy_digest!=q.digest:raise ValueError('policy changed')
    if verify() is not True:raise ValueError('frozen witness')
    cfg=old._config(game)
    if q.target!='actual' or q.hero not in (0,1) or q.identity.get('game')!=cfg or q.identity.get('native_SHA')!=batch.sha(native.__file__) or q.identity.get('source_SHA')!=batch.sha(batch.n.__file__) or q.bb!=cfg['rules']['bb'] or tuple(q.support)!=(F(-cfg['stacks'][q.hero],q.bb),F(cfg['stacks'][1-q.hero],q.bb)):
        raise ValueError('original actual native decomposition')
    if len(q.leaves)>129 or len({l.ident for l in q.leaves})!=len(q.leaves) or len(set(q.pairs))!=len(q.pairs):
        raise ValueError('bounded unique physical reach')
    kernel=bind(native,policy)
    cap=POPULATION_KERNELS if population else MAX_ORBITS
    law=batch.law_identity(q)
    totals=dict(q.terminal_mass);eligible={k:F(0) for k in q.den}
    groups={};cache={};orbits={};allin=set()
    for k,hs in q.groups.items():
        for h in hs:
            if h in groups:raise ValueError('disjoint class labels')
            groups[h]=k
    try:
        for leaf in q.leaves:
            guard()
            m=batch.n.weighted_mass(q.groups,q.pairs,leaf.opponent,leaf.own)
            for k in totals:totals[k]+=m[k]
            if leaf.kind!='allin_showdown':continue
            s=batch.n._state(native,game,leaf.prefix);a=s.audit()
            if s.is_terminal() or not s.is_chance_node() or a['board'] or any(a['dead']) or any(a['folded']) or sum(x>0 for x in a['remaining'])>=2 or any(a['live'][p]+a['remaining'][p]!=cfg['stacks'][p] for p in (0,1)):
                raise ValueError('forced preflop matched-pot scope')
            matched=min(a['live']);c0,c1=F(-matched,q.bb),F(2*matched,q.bb)
            if leaf.coefficients!=(c0,c1):raise ValueError('native settlement coefficients')
            allin.add(leaf.ident)
            for k in eligible:eligible[k]+=m[k]
            own,od=ints.scaled(leaf.own);op,pd=ints.scaled(dict(zip(q.pairs,leaf.opponent)))
            local={}
            for h,w in own.items():
                guard()
                if h not in groups:continue
                k=groups[h]
                for o,v in op.items():
                    if h[0] in o or h[1] in o:continue
                    key=(h,o)
                    orbit=cache.get(key)
                    if orbit is None:orbit=cache[key]=canonical(h,o)
                    index=(orbit,k);local[index]=local.get(index,0)+w*v
            check={k:F(0) for k in eligible}
            for (orbit,k),w in local.items():
                mass=F(w,od*pd);check[k]+=mass
                row=orbits.setdefault(orbit,{})
                prev=row.get(k,(F(0),F(0),F(0)))
                row[k]=(prev[0]+mass,prev[1]+mass*c0,prev[2]+mass*c1)
            if check!=m:raise ValueError('independent physical private orbit mass mismatch')
        if totals!=q.den:raise ValueError('original mass partition')
        # An oriented orbit and its seat-swapped counterpart have complementary
        # showdown equity. Group their independently measured physical masses;
        # never assume that either policy or the reaches are seat symmetric.
        jobs={}
        if direct:
            for orbit in orbits:
                guard()
                reverse=canonical(orbit[2:],orbit[:2])
                jobs.setdefault(min(orbit,reverse),[]).append(orbit)
        else:jobs={orbit:[orbit] for orbit in orbits}
        def priority(key):
            masses={}
            for orbit in jobs[key]:
                for k,(m,_,_) in orbits[orbit].items():masses[k]=masses.get(k,F(0))+m
            return max((m/q.den[k] for k,m in masses.items() if q.den[k]),default=F(0))
        ordered=sorted(jobs,key=lambda o:(-priority(o),o))
        # No compilation/reference work for an empty eligible population.
        population_ready=False
        if population and ordered and time.monotonic()<soft:
            kernel=rank_population.Kernel(kernel,seconds=min(8.,hard-time.monotonic()))
            guard();population_ready=True
        plan=shards.prepare(law,engine(direct,population),den=q.den,terminal=q.terminal,terminal_mass=q.terminal_mass,eligible=eligible,support=q.support)
        mass={k:F(0) for k in eligible};ev=mass.copy();selected=set();evaluations=0
        for key in (ordered[:cap] if not population or population_ready else ()):
            guard()
            if time.monotonic()>=soft:break
            win,tie,loss=kernel.counts(key)
            guard()
            equity=F(2*win+tie,2*BOARD_COUNT)
            if direct and canonical(key[2:],key[:2])==key and win!=loss:
                raise ValueError('self-mirrored payoff mismatch')
            for orbit in jobs[key]:
                if orbit!=key and canonical(key[2:],key[:2])!=orbit:
                    raise ValueError('seat-reversed payoff representative')
                oriented=equity if orbit==key else 1-equity
                for k,(m,c0,c1) in orbits[orbit].items():
                    mass[k]+=m;ev[k]+=c0+c1*oriented
                selected.add(orbit)
            evaluations+=1
        meta=dict(plan=plan,covered_orbits=len(selected),eligible_orbits=len(orbits),allin_leaves=len(allin),
            mass={k:wire.text(v) for k,v in mass.items()},ev={k:wire.text(v) for k,v in ev.items()},
            selection_SHA=shards.digest(sorted(selected)),formal_pass=False)
        if direct:meta['kernel_evaluations']=evaluations
        if population:
            meta['population_binary_SHA']=kernel.binary_SHA if population_ready else None
            meta['population_witnesses']=kernel.witness_count if population_ready else 0
        if batch.law_identity(q)!=law:raise ValueError('private law changed')
        checked(meta,direct=direct,population=population)
        return meta,frozenset(selected),frozenset(allin),mass,ev
    finally:
        try:guard()
        finally:
            if verify() is not True:raise ValueError('post-pair frozen witness')

def checked(meta,*,direct=False,population=False):
    cap=POPULATION_KERNELS if population else MAX_ORBITS
    fields={'plan','covered_orbits','eligible_orbits','allin_leaves','mass','ev','selection_SHA','formal_pass'}
    if direct:fields.add('kernel_evaluations')
    if population:fields.update(('population_binary_SHA','population_witnesses'))
    if type(direct) is not bool or type(population) is not bool or population and not direct or not isinstance(meta,dict) or set(meta)!=fields or meta['formal_pass'] is not False:
        raise ValueError('private orbit receipt shape')
    plan=shards.checked_plan(meta['plan'])
    if plan['engine_sha256']!=engine(direct,population):raise ValueError('private orbit engine identity')
    n,e,l=(meta[k] for k in ('covered_orbits','eligible_orbits','allin_leaves'))
    if any(type(x) is not int for x in (n,e,l)) or not 0<=n<=min(e,cap*(2 if direct else 1)) or not 0<=e<=1326*1326 or not 0<=l<=129 or n and not l:
        raise ValueError('bounded private orbit coverage')
    if direct:
        steps=meta['kernel_evaluations']
        if type(steps) is not int or not 0<=steps<=cap or not steps<=n<=2*steps:
            raise ValueError('bounded seat-reversed kernel count')
    if population:
        witnesses=meta['population_witnesses']
        if type(witnesses) is not int:raise ValueError('population witness count')
        if witnesses==len(rank_population.WITNESSES):
            shards.sha_check(meta['population_binary_SHA'])
            if not e:raise ValueError('empty eligible population must not compile')
        elif witnesses!=0 or n or meta['population_binary_SHA'] is not None:
            raise ValueError('population witness count/binary required for credited mass')
    shards.sha_check(meta['selection_SHA'])
    if not n and meta['selection_SHA']!=shards.digest([]):raise ValueError('empty orbit selection digest')
    keys=set(plan['den'])
    if set(meta['mass'])!=keys or set(meta['ev'])!=keys:raise ValueError('complete orbit credit class vector')
    m={k:wire.parse(meta['mass'][k]) for k in keys};v={k:wire.parse(meta['ev'][k]) for k in keys}
    a,b=map(wire.parse,plan['support'])
    for k in keys:
        u=wire.parse(plan['eligible'][k])
        if not 0<=m[k]<=u or not a*m[k]<=v[k]<=b*m[k] or not n and (m[k] or v[k]) or n==e and m[k]!=u:
            raise ValueError('exact private orbit credit')
    if n and not any(m.values()):raise ValueError('nonempty orbit selection lacks reach')
    return plan,m,v

def verify_aggregate(meta,fold,cells,remaining_leaves,parse,*,direct=False,population=False):
    plan,m,v=checked(meta,direct=direct,population=population)
    if set(plan['den'])!=set(cells) or meta['allin_leaves']>remaining_leaves or tuple(map(parse,plan['support']))!=(F(-50),F(50)):
        raise ValueError('orbit credit class/support')
    shadow={}
    for h,c in cells.items():
        z,t,tm=map(parse,(plan['den'][h],plan['terminal'][h],plan['terminal_mass'][h]))
        if not z:
            if c.get('status')!='ZERO_ACTUAL_REACH':raise ValueError('zero reach orbit cell')
            shadow[h]=c;continue
        if c.get('status')=='ZERO_ACTUAL_REACH' or parse(c['reach_mass'])!=z or parse(c['residual_mass'])!=(z-tm-m[h])/z or parse(c['terminal_contribution'])!=(t+v[h])/z:
            raise ValueError('private orbit EV transfer')
        shadow[h]=dict(c,residual_mass=wire.text((z-tm)/z),terminal_contribution=wire.text(t/z))
    return frontier_fold_math.verify_aggregate(fold,shadow,remaining_leaves,parse)

class PreparedPairCredit(frontier_fold.PreparedFrontierFold):
    def __init__(self,*args,pair_credit,**kwargs):
        super().__init__(*args,**kwargs)
        _,self._selected,self._allin,m,v=pair_credit
        self._proposal=self.mixture;h=self._proposal.label;z=self._proposal.z
        t=self._proposal.terminal+v[h];tm=self._proposal.terminal_mass+m[h];r=self._proposal.residual-m[h]
        if not 0<=r<=z or tm+r!=z or not self.support[0]*tm<=t<=self.support[1]*tm:
            raise ValueError('exact private complement partition')
        self.mixture=SimpleNamespace(z=z,terminal=t,terminal_mass=tm,residual=r)

    def _sample_world(self,rng,budget):
        for _ in range(REJECTION_CAP):
            budget.check()
            world=old.sample_world(self._proposal,self.hero,rng,check=budget.check)
            if world.leaf not in self._allin:return world
            own=tuple(sorted(world.deck[2*self.hero:2*self.hero+2]))
            op=tuple(sorted(world.deck[2*(1-self.hero):2*(1-self.hero)+2]))
            if canonical(own,op) not in self._selected:return world
        raise TimeoutError('private orbit complement rejection cap')


class PreparedDirectPairCredit(PreparedPairCredit):
    """New explicitly pinned estimator, no full-world orbit rejection."""
    def __init__(self,*args,pair_credit,prepare_check=lambda:None,population=False,**kwargs):
        super().__init__(*args,pair_credit=pair_credit,**kwargs)
        meta,selected,allin,m,_=pair_credit
        checked(meta,direct=True,population=population)
        if meta['selection_SHA']!=shards.digest(sorted(selected)) or len(selected)!=meta['covered_orbits'] or len(allin)!=meta['allin_leaves']:
            raise ValueError('direct complement selected strata identity')
        self._direct=pair_complement.DirectComplement(self._proposal,selected,allin,m[self._proposal.label],
                                                      canonical=canonical,check=prepare_check,population=population)
        if self._direct.residual!=self.mixture.residual:raise ValueError('direct complement transferred mass identity')

    def _sample_world(self,rng,budget):
        return old.sample_world(self._direct,self.hero,rng,check=budget.check)


class PreparedStreetCredit(PreparedDirectPairCredit):
    """Population complement + current-street conditional terminal credit.

    The global mixture is unmodified, so no sampled terminal mass is promoted
    to exact unconditional mass. Commit only aggregate counters after the
    parent draw, verification and unbiased rounding all succeed.
    """
    def __init__(self,*args,**kwargs):
        from . import street_terminal_credit as credit
        super().__init__(*args,**kwargs)
        self.street_stats=credit.empty_stats()
        self._pending_street=None

    def _value(self,world,provider,verify,budget,count):
        return old.rollout_world_rb(self.native,self.game,provider,world,hero=self.hero,
            expected_digest=self.digest,verify_unchanged=verify,budget=budget,weight_cache=self._rb_cache,
            max_runouts=self._max_runouts,runout_counter=count,runout_kernel=self._runout_kernel,
            street_counter=lambda records:setattr(self,'_pending_street',records))

    def draw(self,rng,*,budget):
        from . import street_terminal_credit as credit
        self._pending_street=None;before=rng.getstate()
        try:
            value=super().draw(rng,budget=budget)
            records=self._pending_street
            if records is None:raise ValueError('complete street aggregate required')
            if records:
                mass=sum((x[2] for x in records),F(0))
                if not 0<=mass<=1:raise ValueError('conditional street mass partition')
                scaled=mass*credit.GRID
                stats=dict(self.street_stats)
                stats['draws']+=1;stats['street_splits']+=len(records)
                stats['closed_streets']+=sum(x[3] for x in records)
                stats['expanded_rows']+=sum(x[0] for x in records)
                stats['native_edges']+=sum(x[1] for x in records)
                stats['conditional_mass_grid_lower_sum']+=scaled.numerator//scaled.denominator
                credit.checked_stats(stats,budget.started)
                self.street_stats=stats
            return value
        except Exception:
            self._rb_cache=None;rng.setstate(before);raise
        finally:self._pending_street=None


class PreparedRiverCredit(PreparedStreetCredit):
    """Same exact global complement, cheap single terminal-action integration."""
    def _value(self,world,provider,verify,budget,count):
        return old.rollout_world_rb(self.native,self.game,provider,world,hero=self.hero,
            expected_digest=self.digest,verify_unchanged=verify,budget=budget,weight_cache=self._rb_cache,
            max_runouts=self._max_runouts,runout_counter=count,runout_kernel=self._runout_kernel,
            street_counter=lambda records:setattr(self,'_pending_street',records),river_credit=True)
