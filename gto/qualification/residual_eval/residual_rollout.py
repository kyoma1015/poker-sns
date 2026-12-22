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
from gto.qualification.residual_eval.fold_rb_weights import WeightCache,checked_weights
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
        if type(max_paths) is not int or not 1<=max_paths<=8192 or not math.isfinite(seconds) or not 0<seconds<=60 or type(max_RSS_bytes) is not int or max_RSS_bytes<=0:raise ValueError('explicit bounded work/RSS budget')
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


def rollout_world(native,game,policy,world,*,hero,expected_digest,verify_unchanged,budget,draw_cache=None):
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
        kwargs={} if draw_cache is None else {"draw_cache":draw_cache}
        chips=base.action_value(native,game,Causal(),world.deck,world.prefix[:-1],world.prefix[-1],hero,world.tape,**kwargs)
    finally:
        _verify(policy,expected_digest,verify_unchanged)
    budget.check()
    return F(chips,cfg['rules']['bb'])


class Prepared:
    def __init__(self,native,game,policy,analysis,label,*,expected_digest,verify_unchanged,enable_draw_cache=False,bounded_collision=False):
        if type(enable_draw_cache) is not bool:raise ValueError("explicit draw cache opt-in")
        self._enable_draw_cache=enable_draw_cache;self._draw_cache=None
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
        self.mixture=ResidualMixture(analysis,label,expected_digest=expected_digest,bounded_collision=bounded_collision)
        self._batch_owner=None
    @contextmanager
    def batch(self):
        if self._batch_owner is not None:raise ValueError('nested residual batch forbidden')
        _verify(self.policy,self.digest,self.verify)
        self._batch_owner=threading.get_ident()
        try:
            if self._enable_draw_cache:self._draw_cache=base.ExactDrawCache()
            yield self
        finally:
            self._draw_cache=None;self._batch_owner=None
            _verify(self.policy,self.digest,self.verify)
    def draw(self,rng,*,budget):
        budget.available();before=rng.getstate()
        if self._batch_owner is not None and self._batch_owner!=threading.get_ident():raise ValueError('residual batch owner mismatch')
        verify=(lambda:True) if self._batch_owner is not None else self.verify
        try:
            world=sample_world(self.mixture,self.hero,rng,check=budget.check)
            kwargs={} if self._draw_cache is None else {"draw_cache":self._draw_cache}
            return rollout_world(self.native,self.game,self.policy,world,hero=self.hero,expected_digest=self.digest,verify_unchanged=verify,budget=budget,**kwargs)
        except Exception:
            self._draw_cache=None
            rng.setstate(before);raise


# Explicit estimator selected by the separately approved residual live plan.
FOLD_RB_ESTIMATOR = 'fold-rb-v1'


def fold_rb_value(native,game,policy,world,hero,budget,cfg,*,weight_cache=None,max_runouts=0,runout_counter=None,runout_kernel=None,street_counter=None,river_credit=False):
    """Integrate Fold exactly, sample the conditional non-Fold spine.

    HU, no ante/rake, valid native ledger. At every visited decision all Fold
    mass is accounted for, never discarded. Conditional on the fixed world and
    non-Fold choices, this is E[ordinary payoff | spine]. No uniform BR claim.
    Caller must establish a deterministic causal frozen provider and IID worlds.
    """
    from gto.qualification.multiplayer_joint import observation
    from . import forced_runout
    if type(max_runouts) is not int or not 0<=max_runouts<=990 or (runout_counter is not None and not callable(runout_counter)) or (runout_kernel is not None and max_runouts!=990):
        raise ValueError('explicit runout integration budget')
    if type(river_credit) is not bool or river_credit and not callable(street_counter):raise ValueError('explicit river credit and accounting')
    def runout_check():
        budget.check();return True
    s=base.prepare_state(native,game,world.deck,world.prefix[:-1])
    if s.is_terminal() or s.is_chance_node() or world.prefix[-1] not in s.legal_actions():
        raise ValueError('illegal final prefix action')
    s.apply_action(world.prefix[-1]);rng=random.Random(world.tape)
    reach=F(1);total=F(0);street_done=set();street_records=[];river_attempted=False;bb=cfg['rules']['bb'];stacks=cfg['stacks']
    lo,hi=F(-stacks[hero],bb),F(stacks[1-hero],bb)
    def bounded(x):
        if max(x.numerator.bit_length(),x.denominator.bit_length())>16384:
            raise ValueError('fold RB rational size cap')
        return x
    def finish(value):
        value=bounded(value)
        if not lo<=value<=hi:raise ValueError('fold RB outside physical support')
        if street_counter is not None:street_counter(tuple(street_records))
        return value
    for _ in range(512):
        budget.check()
        if s.is_terminal():
            chips=s.returns()
            if len(chips)!=2 or any(int(v)!=v for v in chips) or sum(chips)!=0 or not -stacks[hero]<=chips[hero]<=stacks[1-hero]:
                raise ValueError('native zero-sum settlement')
            return finish(total+reach*F(int(chips[hero]),bb))
        if s.is_chance_node():
            if max_runouts:
                value=forced_runout.value(native,s,world.deck[:4],hero=hero,stacks=stacks,bb=bb,max_runouts=max_runouts,check=runout_check,kernel=runout_kernel)
                if value is not None:
                    if runout_counter is not None:runout_counter(len(s.audit()['board']))
                    return finish(total+reach*value)
            s.apply_action(world.deck[4+len(s.audit()['board'])]);continue
        if street_counter is not None and not river_credit:
            from . import street_terminal_credit as credit
            street=s.audit()['round']
            if street in credit.STREETS and street not in street_done:
                street_done.add(street)
                step=credit.integrate(native,game,s,policy,world.deck,hero,cfg,rng,budget.check,weight_cache=weight_cache)
                if step.rows:
                    # Exact portion of the current conditional world, not a
                    # global board/private probability transfer.
                    street_records.append((step.rows,step.edges,reach*(1-step.remaining),not step.remaining))
                    total=bounded(total+reach*step.terminal)
                    reach=bounded(reach*step.remaining)
                    if not reach:return finish(total)
                    s=step.state
                    continue
        o=observation(s);acts=tuple(o.actions)
        if not acts or len(set(acts))!=len(acts) or tuple(s.legal_actions())!=acts or o.actor not in (0,1):
            raise ValueError('native decision identity')
        raw=tuple(policy.row(o,True))
        if len(raw)!=len(acts):raise ValueError('normalized legal frozen policy row')
        weights,mass=checked_weights(raw) if weight_cache is None else weight_cache.weights(raw)
        if 0 in acts:
            i=acts.index(0);fold=weights[i]
            if fold:
                # Native HU settlement refunds unique excess live payment, then
                # sole nonfolder receives both matched live contributions.
                if (len(o.live)!=2 or len(o.remaining)!=2 or len(o.dead)!=2 or len(o.folded)!=2
                    or any(o.dead) or any(o.folded) or o.price<=o.street[o.actor]
                    or any(type(v) is not int or v<0 for v in (*o.live,*o.remaining))
                    or any(o.live[p]+o.remaining[p]!=stacks[p] for p in (0,1))):
                    raise ValueError('fold RB ledger proof unavailable')
                value=F(min(o.live),bb)*(-1 if o.actor==hero else 1)
                total=bounded(total+reach*F(fold,mass)*value)
                reach=bounded(reach*F(mass-fold,mass));mass-=fold
                weights=weights[:i]+(0,)+weights[i+1:]
                if mass==0:return finish(total)
        # Fold is already integrated above. Only a mixed river check/call
        # and raise row can benefit from another terminal-action split.
        # At most one replay attempt per world; no speculative tree cloning.
        if (river_credit and not river_attempted and o.round==3 and 1 in acts
            and (o.price>o.street[o.actor] or o.history and o.history[-1][0]==3)):
            i=acts.index(1);call=weights[i]
            if 0<call<mass:
                river_attempted=True
                from . import street_terminal_credit as credit
                value=credit.terminal_call(native,game,s,world.deck,hero,cfg,budget.check)
                if value is not None:
                    resolved=bounded(reach*F(call,mass))
                    total=bounded(total+resolved*value)
                    reach=bounded(reach*F(mass-call,mass))
                    street_records.append((1,1,resolved,False))
                    mass-=call;weights=weights[:i]+(0,)+weights[i+1:]
        budget.check();draw=rng.randrange(mass);acc=0
        for a,w in zip(acts,weights):
            acc+=w
            if draw<acc:s.apply_action(a);break
        else:raise ValueError('conditional draw outside mass')
    raise ValueError('fold RB step cap; no partial EV')


def rollout_world_rb(native,game,policy,world,*,hero,expected_digest,verify_unchanged,budget,weight_cache=None,max_runouts=0,runout_counter=None,runout_kernel=None,street_counter=None,river_credit=False):
    if not callable(verify_unchanged) or hero not in (0,1):raise ValueError('frozen policy verifier and HU owner required')
    cfg=_config(game)
    if len(world.deck)!=52 or set(world.deck)!=set(range(52)) or any(type(c) is not int for c in world.deck) or not world.prefix:
        raise ValueError('complete legal-card world and preflop prefix required')
    budget.begin();_verify(policy,expected_digest,verify_unchanged)
    class Causal:
        def row(self,o,average=False):
            budget.check();_verify(policy,expected_digest,verify_unchanged)
            value=policy.row(o,average)
            budget.check();_verify(policy,expected_digest,verify_unchanged)
            return value
    try:
        value=fold_rb_value(native,game,Causal(),world,hero,budget,cfg,weight_cache=weight_cache,max_runouts=max_runouts,runout_counter=runout_counter,runout_kernel=runout_kernel,street_counter=street_counter,river_credit=river_credit)
    finally:_verify(policy,expected_digest,verify_unchanged)
    budget.check();return value


def grid_sample(value,rng):
    """Exact unbiased stochastic rounding to 2^-20 BB; bounded sample size.

    Conditional on value, E[Y]=value and Var[Y]<=2^-42 BB^2. The caller's
    ideal independent random-bit assumption also covers this extra draw.
    Physical HU support endpoints are half-chip BB values on this grid.
    """
    scaled=value*(1<<20);floor=scaled.numerator//scaled.denominator
    rest=scaled-floor
    return F(floor+(int(rng.randrange(rest.denominator)<rest.numerator) if rest else 0),1<<20)


class PreparedRB(Prepared):
    """Separate estimator, no alteration of the approved Prepared.draw route."""
    estimator=FOLD_RB_ESTIMATOR
    def __init__(self,*args,**kwargs):
        if kwargs.get('enable_draw_cache',False) is not False:
            raise ValueError('raw draw cache not supported by fold RB')
        super().__init__(*args,bounded_collision=True,**kwargs)
        self._rb_cache=None
    @contextmanager
    def batch(self):
        with super().batch():
            self._rb_cache=WeightCache()
            try:yield self
            finally:self._rb_cache=None
    def draw(self,rng,*,budget):
        budget.available();before=rng.getstate()
        if self._batch_owner is not None and self._batch_owner!=threading.get_ident():raise ValueError('residual batch owner mismatch')
        verify=(lambda:True) if self._batch_owner is not None else self.verify
        try:
            world=sample_world(self.mixture,self.hero,rng,check=budget.check)
            value=rollout_world_rb(self.native,self.game,self.policy,world,hero=self.hero,expected_digest=self.digest,verify_unchanged=verify,budget=budget,weight_cache=self._rb_cache)
            budget.check();value=grid_sample(value,rng);budget.check()
            if not self.support[0]<=value<=self.support[1]:raise ValueError('rounded sample outside support')
            return value
        except Exception:
            self._rb_cache=None
            rng.setstate(before);raise
