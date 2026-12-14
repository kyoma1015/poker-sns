"""ISOLATED residual mixture -> existing causal native exact-row rollout.

No archive access, learning, confidence interval, strategy publication or IO.
Only synthetic-native validation is authorized for this candidate. Time/RSS are
cooperative checks; hostile callbacks still require a caller process watchdog.
"""
from dataclasses import dataclass
from contextlib import contextmanager
from fractions import Fraction as F
import hashlib,math,random,resource,time,threading
from pathlib import Path
from gto.qualification.residual_eval.residual_mixture import ResidualMixture
from gto.qualification import frozen_all_action_ev as base, nonterminal_ev as decomposition_source
from gto.qualification.multiplayer_scope import checked_config

@dataclass(frozen=True)
class World:
    leaf:int
    prefix:tuple
    deck:tuple
    tape:int


class Budget:
    def __init__(self,*,max_paths=64,seconds=5.,max_RSS_bytes=256*1024**2):
        if type(max_paths) is not int or not 1<=max_paths<=1024 or not math.isfinite(seconds) or not 0<seconds<=60 or type(max_RSS_bytes) is not int or max_RSS_bytes<=0:raise ValueError('explicit bounded work/RSS budget')
        self.max_paths=max_paths;self.deadline=time.monotonic()+seconds;self.max_RSS_bytes=max_RSS_bytes;self.started=0
    def check(self):
        if time.monotonic()>self.deadline:raise TimeoutError('cooperative residual rollout deadline')
        if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024>self.max_RSS_bytes:raise MemoryError('residual rollout RSS ceiling')
    def available(self):
        self.check()
        if self.started>=self.max_paths:raise ValueError('residual path budget exhausted')
    def begin(self):
        self.available();self.started+=1


def sample_world(mixture,hero,rng,check=None):
    """Private world stays simulator-only; uniform future deck excludes four holes."""
    if hero not in (0,1):raise ValueError('HU owner')
    leaf,own,opponent,prefix=mixture.draw(rng,check=check)
    if not prefix:raise ValueError('nonempty preflop leaf prefix required')
    private=tuple(own+opponent if hero==0 else opponent+own)
    if len(set(private))!=4:raise ValueError('private card removal')
    remaining=[c for c in range(52) if c not in private]
    return World(leaf,tuple(prefix),private+tuple(rng.sample(remaining,48)),rng.getrandbits(128))


def _verify(policy,digest,verify):
    verdict=verify()
    if policy.policy_digest!=digest or verdict is False:raise ValueError('frozen policy/optimizer witness changed')


def _config(game):
    cfg=checked_config(game)
    if len(cfg['stacks'])!=2 or max(cfg['stacks'])>100 or cfg['rules']['bb']!=2 or cfg['rules']['bba'] or F(cfg['rules']['rake_rate']):raise ValueError('HU<=50BB zero ante/rake native rollout scope')
    return cfg


def rollout_world(native,game,policy,world,*,hero,expected_digest,verify_unchanged,budget):
    if not callable(verify_unchanged) or hero not in (0,1):raise ValueError('frozen policy verifier and HU owner required')
    cfg=_config(game)
    if len(world.deck)!=52 or set(world.deck)!=set(range(52)) or not world.prefix:raise ValueError('complete legal-card world and preflop prefix required')
    budget.begin();_verify(policy,expected_digest,verify_unchanged)
    class Causal:
        def row(self,o,average=False):
            budget.check();_verify(policy,expected_digest,verify_unchanged)
            # Existing action_value supplies only observation(native state): own
            # hole pair, current public board and public action history. Neither
            # the opponent's holes nor future cards are arguments to this call.
            value=policy.row(o,average)
            budget.check();_verify(policy,expected_digest,verify_unchanged)
            return value
    try:
        chips=base.action_value(native,game,Causal(),world.deck,world.prefix[:-1],world.prefix[-1],hero,world.tape)
    finally:
        _verify(policy,expected_digest,verify_unchanged)
    budget.check()
    return F(chips,cfg['rules']['bb'])


class Prepared:
    def __init__(self,native,game,policy,analysis,label,*,expected_digest,verify_unchanged):
        cfg=_config(game)
        if analysis.target!='actual' or analysis.hero not in (0,1) or analysis.bb!=cfg['rules']['bb']:raise ValueError('actual target/native BB identity')
        if analysis.identity.get('game')!=cfg or analysis.identity.get('native_SHA')!=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest():raise ValueError('decomposition/native configuration identity')
        if analysis.identity.get('source_SHA')!=hashlib.sha256(Path(decomposition_source.__file__).read_bytes()).hexdigest():raise ValueError('decomposition source identity')
        _verify(policy,expected_digest,verify_unchanged)
        self.native,self.game,self.policy=native,game,policy;self.hero=analysis.hero;self.digest=expected_digest;self.verify=verify_unchanged
        expected_support=(F(-cfg['stacks'][analysis.hero],cfg['rules']['bb']),F(cfg['stacks'][1-analysis.hero],cfg['rules']['bb']))
        if hasattr(analysis,'support'):
            declared=tuple(map(F,analysis.support))
            if len(declared)!=2 or not expected_support[0]<=declared[0]<=declared[1]<=expected_support[1]:raise ValueError('declared support outside native ledger')
        self.support=expected_support
        self.mixture=ResidualMixture(analysis,label,expected_digest=expected_digest)
        self._batch_owner=None
    @contextmanager
    def batch(self):
        if self._batch_owner is not None:raise ValueError('nested residual batch forbidden')
        _verify(self.policy,self.digest,self.verify)
        self._batch_owner=threading.get_ident()
        try:
            yield self
        finally:
            self._batch_owner=None
            _verify(self.policy,self.digest,self.verify)
    def draw(self,rng,*,budget):
        budget.available();before=rng.getstate()
        if self._batch_owner is not None and self._batch_owner!=threading.get_ident():raise ValueError('residual batch owner mismatch')
        verify=(lambda:True) if self._batch_owner is not None else self.verify
        try:
            world=sample_world(self.mixture,self.hero,rng,check=budget.check)
            return rollout_world(self.native,self.game,self.policy,world,hero=self.hero,expected_digest=self.digest,verify_unchanged=verify,budget=budget)
        except Exception:
            rng.setstate(before);raise
