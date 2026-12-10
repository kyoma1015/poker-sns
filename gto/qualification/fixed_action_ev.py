"""Exact immediate opponent-fold mass + conservative residual EV intervals.

Each action table is built once for all 169 starting classes, with exact
physical blocker removal. No sampling of known fold outcomes. Residual
rollouts are scheduled before sampling from exact mass and a fixed budget.
Loose intervals are explicitly NOT point estimates or precision certificates.
"""
from fractions import Fraction as F
import hashlib,math,random
from gto.qualification import frozen_all_action_ev as base,measured_ev as ev
from gto.qualification import fixed_eval_plan as plan
from gto.qualification.archived_integer_ev import integer_weights

def exact_fold(native,game,prefix,hero):
    s=base.prepare_state(native,game,list(range(52)),prefix)
    live=s.audit()['live'][hero];s.apply_action(0)
    if not s.is_terminal():raise ValueError('fold must settle immediately')
    chips=s.returns()
    if any(int(x)!=x for x in chips) or sum(chips)!=0 or chips[hero]!=-live:
        raise ValueError('exact fold ledger changed')
    return interval(F(-live,2),F(-live,2),0,'EXACT_FOLD')

def interval(lo,hi,n,status):
    if not F(-50)<=lo<=hi<=F(50):raise ValueError('physical EV interval')
    a,b=ev.outward(lo,False),ev.outward(hi,True);mid=a+(b-a)/2
    hw=0. if a==b else math.nextafter(max(mid-a,b-mid),math.inf)
    return dict(EV=mid,interval=[a,b],halfwidth=hw,n=n,exact=(lo==hi and n==0),
                proposal_precision_pass=hw<=.05,formal_precision_pass=False,status=status,
                point_estimate=False)

def compatible(groups,pairs,masses):
    """Sum exact compatible pair masses, with inclusion/exclusion per own pair."""
    if len(pairs)!=len(masses) or len(set(pairs))!=len(pairs) or any(m<0 for m in masses):
        raise ValueError('unique nonnegative physical pair masses required')
    inc=[F(0)]*52;by={};total=sum(masses,F(0))
    for (a,b),m in zip(pairs,masses):
        if not 0<=a<b<52:raise ValueError('ordered physical pair required')
        inc[a]+=m;inc[b]+=m;by[a,b]=m
    out={}
    for label,group in groups.items():
        z=sum((total-inc[a]-inc[b]+by.get(tuple(sorted((a,b))),0) for a,b in group),F(0))
        if z<0:raise ValueError('negative blocker mass')
        out[label]=z
    return out

def response_table(native,game,policy,prefix,action,hero,pairs):
    from gto.qualification.multiplayer_joint import observation
    s=base.prepare_state(native,game,list(range(52)),tuple(prefix)+(action,))
    if s.is_terminal() or s.is_chance_node() or s.current_player()!=1-hero or s.audit()['round']!=0 or 0 not in s.legal_actions():
        return None,tuple(F(0) for _ in pairs),0
    legal=tuple(s.legal_actions());probs=[];profit=None
    for other in pairs:
        own=tuple(c for c in range(52) if c not in other)[:2]
        deck=list(own+other if hero==0 else other+own)
        s=base.prepare_state(native,game,deck,tuple(prefix)+(action,))
        o=observation(s)
        if o.actor!=1-hero or o.actions!=legal or o.round!=0:
            raise ValueError('public response row changed')
        probs.append(base.exact_row(policy,o)[legal.index(0)])
        s.apply_action(0)
        if not s.is_terminal():raise ValueError('opponent fold must settle')
        chips=s.returns()
        if any(int(x)!=x for x in chips) or sum(chips)!=0:raise ValueError('integer zero-sum settlement')
        v=F(int(chips[hero]),2)
        if profit is None:profit=v
        if profit!=v or not 0<=v<=50:raise ValueError('public fold profit changed')
    return profit,tuple(probs),len(pairs)

def needed_samples(residual,max_n):
    if not 0<=residual<=1:raise ValueError('physical residual mass')
    if 50*residual<=F(49,1000):return 0
    def worst(n):return 100*residual*ev.radius(n,F(n,4*(n-1)),plan.ACTION_DELTA/2)
    if worst(max_n)>F(49,1000):return None
    lo,hi=2,max_n
    while lo<hi:
        mid=(lo+hi)//2
        if worst(mid)<=F(49,1000):hi=mid
        else:lo=mid+1
    return lo

def residual_value(native,game,policy,deck,prefix,action,hero,rng):
    from gto.qualification.multiplayer_joint import observation
    post=tuple(prefix)+(action,)
    s=base.prepare_state(native,game,deck,post);o=observation(s)
    if o.actor!=1-hero or o.round!=0 or 0 not in o.actions:
        raise ValueError('exact conditioned nonfold response required')
    w=integer_weights([p if a!=0 else F(0) for a,p in zip(o.actions,base.exact_row(policy,o))])
    if not sum(w):raise ValueError('zero residual response')
    draw=rng.randrange(sum(w));acc=0
    for a,p in zip(o.actions,w):
        acc+=p
        if draw<acc:
            if a==0:raise ValueError('fold entered residual sampler')
            return base.action_value(native,game,policy,deck,post,a,hero,rng.getrandbits(128))
    raise ValueError('invalid conditioned response draw')

def cell_interval(profit,fm,n,total=0,squares=0):
    residual=1-fm;fixed=fm*(profit if profit is not None else F(0))
    if not 0<=fm<=1 or (fm and profit is None):raise ValueError('exact fold mass')
    if n==0:return interval(fixed-50*residual,fixed+50*residual,0,'EXACT_FOLD_MASS_ENVELOPE')
    mean=F(total,2*n);var=F(n*squares-total*total,4*n*(n-1))
    if var<0:raise ValueError('integer residual moments')
    radius=100*ev.radius(n,var/10000,plan.ACTION_DELTA/2)
    return interval(fixed+residual*max(F(-50),mean-radius),
                    fixed+residual*min(F(50),mean+radius),n,'CONDITIONAL_RESIDUAL_CI')

def evaluate(native,game,policy,unit):
    from gto.abstract.model import CLASSES,classes
    seed=unit['seed'];name=unit['context'];prefix=plan.CONTEXTS[name]
    if unit!=plan.unit(seed,unit['task']) or unit['kind']!='action' or policy.policy_digest!=unit['policy_digest']:
        raise ValueError('exact frozen unit required')
    hero,acts,pairs,weights=base.posterior(native,game,policy,prefix)
    if len(acts)!=plan.ACTIONS[name] or 0 not in acts or 102 not in acts or len(set(acts))!=len(acts):
        raise ValueError('native legal action family changed')
    nonterminal=tuple(a for a in acts if a not in (0,102))
    selected=tuple(nonterminal[i] for i in unit['action_indices'])
    groups=dict(zip(CLASSES,classes()))
    totals=compatible(groups,pairs,weights);rows={label:dict(status='EVALUATED',EVs={}) if totals[label] else
        dict(status='UNKNOWN_ZERO_RANGE',EVs=None) for label in unit['labels']}
    if unit['fold_labels']:
        fold=exact_fold(native,game,prefix,hero)
        for label in unit['fold_labels']:
            if rows[label]['EVs'] is not None:rows[label]['EVs']['0']=dict(fold)
    paths=0;response_rows=0
    for a in selected:
        profit,folds,reads=response_table(native,game,policy,prefix,a,hero,pairs)
        response_rows+=reads
        if response_rows>unit['max_response_rows']:raise ValueError('response row budget')
        fold_masses=[w*p for w,p in zip(weights,folds)]
        folded=compatible(groups,pairs,fold_masses)
        residual_weights=None;work=[]
        for label in unit['labels']:
            if not totals[label]:continue
            fm=folded[label]/totals[label]
            if not 0<=fm<=1:raise ValueError('conditional fold mass')
            rows[label]['EVs'][str(a)]=cell_interval(profit,fm,0)
            n=needed_samples(1-fm,unit['max_residual_n']) if profit is not None else None
            if n:work.append((n,label,fm))
        # Sample only predeclared cells whose worst-case bound can reach
        # target; allocate by exact mass, never observed sample outcomes.
        for n,label,fm in sorted(work,key=lambda x:(x[0],x[1])):
            if paths+n>unit['max_paths']:break
            if residual_weights is None:
                residual_weights=integer_weights([w-m for w,m in zip(weights,fold_masses)])
            group,cum,z=base.conditioned_group(groups[label],pairs,residual_weights)
            if not z:raise ValueError('missing positive residual law')
            rng=random.Random(int.from_bytes(hashlib.sha256(
                f'conditional-action-v3:{seed}:{name}:{a}:{label}'.encode()).digest()[:8],'big'))
            total=squares=0
            for _ in range(n):
                deck=base.sample_deal(group,cum,z,hero,rng)
                x=residual_value(native,game,policy,deck,prefix,a,hero,rng)
                total+=x;squares+=x*x;paths+=1
            rows[label]['EVs'][str(a)]=cell_interval(profit,fm,n,total,squares)
    if paths>unit['max_paths'] or policy.policy_digest!=unit['policy_digest']:
        raise ValueError('frozen policy or path budget changed')
    return dict(policy_digest=policy.policy_digest,contexts={name:dict(prefix=list(prefix),hero=hero,
        legal_actions=list(acts),rows=rows)},paths=paths,response_rows=response_rows,formal_pass=False,
        scope='exact immediate fold mass and bounded residual support; fresh nonfold nonjam cells only')
