"""Isolated causal nonfold expectation, including public chance replay.
Fold RB remains external. Exactness is over the selected action only, conditional
on fixed private/world chance and future tape; no general variance×CPU claim.
Cooperative checks require a caller process watchdog against hostile callbacks.
"""
from fractions import Fraction as F
import random,time,math
from gto.qualification import frozen_all_action_ev as base
from gto.qualification.multiplayer_joint import observation,clone_native
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.residual_eval.fold_rb_weights import checked_weights
from . import nonfold_partition,rational_wire


def integrate(native,game,policy,deck,prefix,*,hero,tape,expected_digest,check,max_branches=8,max_steps=512,seconds=30,continuation_chips=None,tail_rng=None):
    if continuation_chips is not None and not callable(continuation_chips):raise ValueError('explicit continuation operator')
    cfg=checked_config(game)
    if len(cfg['stacks'])!=2 or max(cfg['stacks'])>100 or cfg['rules']['bb']!=2 or cfg['rules']['bba'] or F(cfg['rules']['rake_rate']):raise ValueError('HU<=50BB zero ante/rake scope')
    if not callable(check) or type(max_branches) is not int or not 1<=max_branches<=8 or type(max_steps) is not int or not 1<=max_steps<=512 or type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=60:raise ValueError('bounded branch/step/deadline')
    if (len(deck)!=52 or any(type(c) is not int for c in deck) or set(deck)!=set(range(52))
        or type(hero) is not int or hero not in (0,1) or type(tape) is not int or not 0<=tape<2**128
        or any(type(a) is not int for a in prefix)):raise ValueError('complete legal world and explicit simulator tape')
    deadline=time.monotonic()+seconds;steps=0
    def guard():
        if time.monotonic()>=deadline:raise TimeoutError('nonfold absolute cooperative deadline')
        if check() is False or policy.policy_digest!=expected_digest:raise ValueError('fixed policy/resource witness')
    def step(s,a):
        nonlocal steps
        guard();steps+=1
        if steps>max_steps:raise TimeoutError('nonfold total native step cap')
        s.apply_action(a);guard()
    def chance(s):
        while s.is_chance_node() and not s.is_terminal():step(s,deck[4+len(s.audit()['board'])])
    guard();state=native.NativeState(game)
    for card in deck[:4]:step(state,card)
    for action in prefix:
        chance(state)
        if state.is_terminal() or action not in state.legal_actions():raise ValueError('legal public action prefix')
        step(state,action)
    chance(state)
    if state.is_terminal():raise ValueError('live decision required')
    o=observation(state);guard();p=base.exact_row(policy,o);guard()
    branches=[(a,w) for a,w in zip(o.actions,p) if a!=0 and w]
    if len(branches)>max_branches and tail_rng is None:raise ValueError('bounded nonfold branches')
    total=F(0);mass=sum((w for _,w in branches),F(0))
    if tail_rng is not None:
        branches=nonfold_partition.partition(branches,max_branches,tail_rng)
        guard()
    for action,weight in branches:
        if continuation_chips is not None:
            guard();value=F(continuation_chips(action,o));guard()
            if not -cfg['stacks'][hero]<=value<=cfg['stacks'][1-hero]:raise ValueError('continuation outside native cashflow support')
        else:
            guard();s=clone_native(native,game,deck,state);guard();step(s,action);rng=random.Random(tape)
            while not s.is_terminal():
                chance(s)
                if s.is_terminal():break
                # Observation contains ONLY acting own holes/public board/history.
                obs=observation(s);guard();weights,z=checked_weights(policy.row(obs,True));guard();draw=rng.randrange(z)
                for a,w in zip(obs.actions,weights):
                    if draw<w:step(s,a);break
                    draw-=w
                else:raise ValueError('normalized native row')
            values=s.returns()
            if any(int(v)!=v for v in values) or sum(values):raise ValueError('native zero-sum settlement')
            value=F(int(values[hero]))
        total+=weight*value
    fold=F(0)
    if 0 in o.actions and p[o.actions.index(0)]:
        guard();fold_state=clone_native(native,game,deck,state);guard();step(fold_state,0)
        if not fold_state.is_terminal():raise ValueError('HU fold must terminate')
        settlement=fold_state.returns()
        if any(int(v)!=v for v in settlement) or sum(settlement):raise ValueError('exact fold settlement')
        fold=p[o.actions.index(0)]*int(settlement[hero])
    guard()
    return dict(expectation_chips=rational_wire.text(total+fold),analytic_fold_chips=rational_wire.text(fold),conditional_chips=rational_wire.text(total/mass) if mass else None,nonfold_mass=rational_wire.text(mass),branch_count=len(branches),native_steps=steps,native_step_scope='guarded steps excluding existing clone replay internals; outer watchdog required',scope=('bounded exact-head sampled-tail first action; causal future continuation sampled' if tail_rng is not None else 'fixed-world conditional first nonfold expectation; causal future continuation sampled'),old_MC_stream_preserved=False,formal_precision_cells=0)
