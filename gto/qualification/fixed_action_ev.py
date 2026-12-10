"""Fresh nonjam/nonfold EV and exact remaining fold ledger evaluation.

Original successful fold/jam cells never enter the rollout sampler.
Uses the actual frozen policy, exact conditioned private-card law and integer
moments. Diagnostic sample counts are not a formal precision certificate.
"""
from fractions import Fraction as F
import hashlib,math,random
from gto.qualification import frozen_all_action_ev as base
from gto.qualification import fixed_eval_plan as plan

def conservative_summary(n,total,squares):
    r=base.summarize(n,total,squares,plan.ACTION_DELTA)
    a,b=r['interval'];mid=a+(b-a)/2
    r['halfwidth']=math.nextafter(max(mid-a,b-mid),math.inf)
    r['proposal_precision_pass']=r['halfwidth']<=.05
    return r

def exact_fold(native,game,prefix,hero):
    s=base.prepare_state(native,game,list(range(52)),prefix)
    live=s.audit()['live'][hero]
    s.apply_action(0)
    if not s.is_terminal():raise ValueError('fold must settle immediately')
    chips=s.returns()
    if any(int(x)!=x for x in chips) or sum(chips)!=0 or chips[hero]!=-live:
        raise ValueError('exact fold ledger changed')
    return base.summarize(2,-2*live,2*live*live,plan.ACTION_DELTA,exact=True)

def evaluate(native,game,policy,unit):
    from gto.abstract.model import CLASSES,classes
    seed=unit['seed'];name=unit['context'];prefix=plan.CONTEXTS[name]
    if unit!=plan.unit(seed,unit['task']) or unit['kind']!='action' or policy.policy_digest!=unit['policy_digest']:
        raise ValueError('exact frozen unit required')
    hero,acts,pairs,weights=base.posterior(native,game,policy,prefix)
    if len(acts)!=plan.ACTIONS[name] or 0 not in acts or 102 not in acts:
        raise ValueError('native legal action family changed')
    nonterminal=tuple(a for a in acts if a not in (0,102))
    if len(set(acts))!=len(acts):raise ValueError('duplicate legal actions')
    n=unit['action_n'];labels=unit['labels'];fold_labels=set(unit['fold_labels'])
    if n*len(labels)*len(nonterminal)!=unit['max_paths']:
        raise ValueError('fixed all-action path budget mismatch')
    groups=dict(zip(CLASSES,classes()));fold=exact_fold(native,game,prefix,hero)
    rows={};paths=0
    for label in labels:
        group,cum,z=base.conditioned_group(groups[label],pairs,weights)
        if not z:
            rows[label]=dict(status='UNKNOWN_ZERO_RANGE',EVs=None);continue
        rng=random.Random(int.from_bytes(hashlib.sha256(
          f'fresh-native-action-v2:{seed}:{name}:{label}'.encode()).digest()[:8],'big'))
        totals=[0]*len(nonterminal);squares=totals.copy()
        for _ in range(n):
            deck=base.sample_deal(group,cum,z,hero,rng);tape=rng.getrandbits(128)
            for i,a in enumerate(nonterminal):
                x=base.action_value(native,game,policy,deck,prefix,a,hero,tape)
                totals[i]+=x;squares[i]+=x*x;paths+=1
        values={str(a):conservative_summary(n,t,sq) for a,t,sq in zip(nonterminal,totals,squares)}
        if label in fold_labels:values['0']=dict(fold)
        rows[label]=dict(status='EVALUATED',EVs=values)
    if paths>unit['max_paths'] or policy.policy_digest!=unit['policy_digest']:
        raise ValueError('frozen policy or path budget changed')
    return dict(policy_digest=policy.policy_digest,contexts={name:dict(prefix=list(prefix),hero=hero,
        legal_actions=list(acts),rows=rows)},paths=paths,n=n,formal_pass=False,
        scope='fresh nonfold nonjam diagnostic intervals plus exact remaining fold; original successful cells excluded')
