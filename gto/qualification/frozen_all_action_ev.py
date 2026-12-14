"""Frozen native all-legal-action EV using exact card-removable history mass.

A class conditional counterfactual integrates all compatible hero combos,
weighted by opponent history likelihood, NOT hero history reach. All actions
share the same deal and random tape. No optimizer, file writes or promotion.
Intervals are conditional on the supplied causal frozen policy and iid law.
"""
from bisect import bisect_right
from fractions import Fraction as F
import hashlib,itertools,math,random,time
from gto.qualification.archived_integer_ev import integer_weights
from gto.qualification.measured_ev import radius,outward

def prepare_state(native,game,deck,prefix):
    s=native.NativeState(game)
    for c in deck[:4]:s.apply_action(c)
    for a in prefix:
        if s.is_terminal() or s.is_chance_node() or a not in s.legal_actions():
            raise ValueError('illegal preflop prefix')
        s.apply_action(a)
    return s

def validated_raw_row(policy,o):
    raw=tuple(F(x) for x in policy.row(o,True))
    if len(raw)!=len(o.actions) or not raw or any(x<0 for x in raw):
        raise ValueError('normalized legal frozen policy row')
    total=sum(raw)
    if abs(float(total)-1)>1e-10:
        raise ValueError('normalized legal frozen policy row')
    return raw,total


def exact_row(policy,o):
    raw,total=validated_raw_row(policy,o)
    return tuple(x/total for x in raw)

def posterior(native,game,policy,prefix):
    from gto.qualification.multiplayer_joint import observation
    from gto.qualification.multiplayer_scope import checked_config
    config=checked_config(game)
    if config['stacks']!=[100,100] or config['rules']['bb']!=2 or config['rules']['bba']!=0 or F(config['rules']['rake_rate'])!=0:
        raise ValueError('HU50 zero ante/rake scope only')
    s=prepare_state(native,game,list(range(52)),prefix)
    if s.is_terminal() or s.is_chance_node() or s.audit()['round']!=0:
        raise ValueError('live preflop decision required')
    hero=s.current_player();acts=tuple(s.legal_actions())
    pairs=list(itertools.combinations(range(52),2));mass=[]
    for other in pairs:
        own=next(itertools.combinations([c for c in range(52) if c not in other],2))
        deck=list(own+other if hero==0 else other+own)
        p=prepare_state(native,game,deck,());w=F(1)
        for a in prefix:
            o=observation(p)
            if a not in o.actions:raise ValueError('prefix legal mismatch')
            if o.actor!=hero:w*=exact_row(policy,o)[o.actions.index(a)]
            p.apply_action(a)
        if p.current_player()!=hero or tuple(p.legal_actions())!=acts:raise ValueError('public action identity changed')
        mass.append(w)
    return hero,acts,pairs,integer_weights(mass)

def conditioned_group(group,pairs,weights):
    result=[];cum=[];z=0
    for own in group:
        own=tuple(own);indices=[];cdf=[];mass=0
        for other,w in zip(pairs,weights):
            if w and not set(own).intersection(other):
                mass+=w;indices.append(other);cdf.append(mass)
        if mass:
            z+=mass;cum.append(z);result.append((own,indices,cdf))
    return result,cum,z

def sample_deal(group,cum,total,hero,rng):
    own,other,cdf=group[bisect_right(cum,rng.randrange(total))]
    op=other[bisect_right(cdf,rng.randrange(cdf[-1]))]
    board=rng.sample([c for c in range(52) if c not in own+op],5)
    return list(own+op if hero==0 else op+own)+board

class ExactDrawCache:
    """Batch-local memoization of pure integer conversion, never policy.row.

    Keys are actual returned built-in immutable scalars, not observations alone.
    Oversized/nonstandard rows use the ordinary validated conversion. No RNG,
    provider state or native objects are cached. Caller retains full watchdog.
    """
    def __init__(self,max_entries=256):
        from collections import OrderedDict
        if type(max_entries) is not int or not 1<=max_entries<=256:
            raise ValueError('bounded integer draw cache')
        self.rows=OrderedDict();self.max_entries=max_entries
        self.hits=self.misses=self.bypasses=0

    @staticmethod
    def _eligible(raw):
        if not 0<len(raw)<=128:return False
        for x in raw:
            if type(x) is float:
                if not math.isfinite(x):return False
            elif type(x) is int:
                if x.bit_length()>256:return False
            elif type(x) is F:
                if max(x.numerator.bit_length(),x.denominator.bit_length())>256:return False
            else:return False
        return True

    def weights(self,policy,o):
        # Never skip the causal provider call (including its checks and stats).
        raw=tuple(policy.row(o,True))
        if len(raw)!=len(o.actions):raise ValueError('normalized legal frozen policy row')
        eligible=self._eligible(raw)
        # A raw row is indexed in its original positional order. Reusing the
        # arithmetic result across action IDs is valid; no action is cached.
        if eligible and raw in self.rows:
            self.hits+=1;self.rows.move_to_end(raw);return self.rows[raw]
        exact=tuple(F(x) for x in raw)
        if not exact or any(x<0 for x in exact) or abs(float(sum(exact))-1)>1e-10:
            raise ValueError('normalized legal frozen policy row')
        weights=integer_weights(exact);total=sum(weights)
        if eligible and max(w.bit_length() for w in weights)<=256 and total.bit_length()<=256:
            self.misses+=1;self.rows[raw]=(weights,total)
            if len(self.rows)>self.max_entries:self.rows.popitem(last=False)
        else:self.bypasses+=1
        return weights,total


def action_value(native,game,policy,deck,prefix,action,hero,tape,*,draw_cache=None):
    from gto.qualification.multiplayer_joint import observation
    s=prepare_state(native,game,deck,prefix);s.apply_action(action);rng=random.Random(tape)
    for _ in range(512):
        if s.is_terminal():
            chips=s.returns()
            if any(int(x)!=x for x in chips) or sum(chips)!=0 or not -100<=chips[hero]<=100:
                raise ValueError('native zero-sum settlement')
            return int(chips[hero])
        if s.is_chance_node():s.apply_action(deck[4+len(s.audit()['board'])]);continue
        o=observation(s)
        if draw_cache is None:
            weights=integer_weights(validated_raw_row(policy,o)[0]);total=sum(weights)
        else:weights,total=draw_cache.weights(policy,o)
        draw=rng.randrange(total);acc=0
        for a,w in zip(o.actions,weights):
            acc+=w
            if draw<acc:s.apply_action(a);break
        else:raise ValueError('policy draw outside mass')
    raise ValueError('native rollout step cap; no partial EV')

def summarize(n,total,squares,delta,exact=False):
    mean=F(total,2*n);var=F(n*squares-total*total,4*n*(n-1))
    if var<0:raise ValueError('invalid integer moments')
    r=F(0) if exact else 100*radius(n,var/10000,delta/2)
    lo=max(F(-50),mean-r);hi=min(F(50),mean+r)
    a,b=outward(lo,False),outward(hi,True)
    mid=a+(b-a)/2;hw=max(mid-a,b-mid)
    return dict(EV=mid,interval=[a,b],halfwidth=hw,n=n,sample_variance=float(var),
                exact=exact,proposal_precision_pass=hw<=.05,formal_precision_pass=False)

def evaluate_policy(native,game,policy,*,expected_digest,contexts,n,seed,max_paths,labels=None):
    """Reusable actual-policy entrypoint; no fallback injected by this evaluator."""
    from gto.abstract.model import CLASSES,classes
    if policy.policy_digest!=expected_digest:raise ValueError('frozen policy identity mismatch')
    if type(n) is not int or not 2<=n<=2**20 or type(seed) is not int or type(max_paths) is not int or max_paths<1:
        raise ValueError('predeclared bounded work')
    labels=tuple(CLASSES if labels is None else labels)
    if not labels or len(set(labels))!=len(labels) or not set(labels)<=set(CLASSES):
        raise ValueError('explicit unique classes')
    if not contexts or len(contexts)>8:raise ValueError('bounded context family')
    # 103 legal integer action IDs max; covers 2 seeds / 8 contexts / 169
    # classes / all legal actions. No adaptive stopping or significance reuse.
    delta=F(1,8000)/(2*8*169*103)
    groups=dict(zip(CLASSES,classes()));reports={};paths=0
    prepared=[]
    for name,prefix in contexts.items():
        hero,acts,pairs,weights=posterior(native,game,policy,prefix)
        prepared.append((name,prefix,hero,acts,pairs,weights))
    if n*len(labels)*sum(len(a) for _,_,_,a,_,_ in prepared)>max_paths:
        raise ValueError('worst-case native path budget exceeded')
    for name,prefix,hero,acts,pairs,weights in prepared:
        rows={}
        for label in labels:
            group,cum,z=conditioned_group(groups[label],pairs,weights)
            if not z:
                rows[label]=dict(status='UNKNOWN_ZERO_RANGE',actions=list(acts),EVs=None);continue
            s=int.from_bytes(hashlib.sha256(f'action-ev-v1:{seed}:{name}:{label}'.encode()).digest()[:8],'big')
            rng=random.Random(s);totals=[0]*len(acts);squares=totals.copy()
            for _ in range(n):
                deck=sample_deal(group,cum,z,hero,rng);tape=rng.getrandbits(128)
                for j,a in enumerate(acts):
                    x=action_value(native,game,policy,deck,prefix,a,hero,tape)
                    totals[j]+=x;squares[j]+=x*x;paths+=1
            # Folding has no hidden dependence at a preflop decision.
            # Prove the payoff from public native ledger and check every sample.
            b=prepare_state(native,game,list(range(52)),prefix);live=b.audit()['live'][hero]
            if 0 in acts:
                j=acts.index(0)
                if totals[j]!=-live*n or squares[j]!=live*live*n:raise ValueError('fold ledger mismatch')
            rows[label]=dict(status='EVALUATED',actions=list(acts),EVs={str(a):summarize(n,t,sq,delta,exact=(a==0))
                       for a,t,sq in zip(acts,totals,squares)})
        reports[name]=dict(prefix=list(prefix),hero=hero,legal_actions=list(acts),rows=rows)
    if policy.policy_digest!=expected_digest:raise ValueError('policy changed during evaluation')
    return dict(policy_digest=expected_digest,contexts=reports,n=n,paths=paths,
                formal_pass=False,formal_precision_cells=0,full_native_BR_upper=None,
                scope='all native legal actions at declared preflop decisions; fixed policy continuation; no formal strategy quality claim')
