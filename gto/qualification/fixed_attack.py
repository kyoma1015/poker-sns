"""Candidate-INDEPENDENT unilateral continuation attacks, not BR upper bounds.
Unlike Force(candidate,a), the attacker's EVERY subsequent action is fixed by
public legality, not the candidate's changing continuation. Opponent stays frozen.
"""
import json,time
from pathlib import Path
from gto.qualification.native_mccfr import digest
from gto.qualification.policy import sha


class FixedRoot:
    def __init__(self,opponent,opening,continuation):
        if opening not in (100,101) or continuation not in ('call','jam'):raise ValueError('declared HU50 nearjam attacks')
        self.base=opponent;self.native=getattr(opponent,'native',None);self.rules=getattr(opponent,'rules',None);self.opening=opening;self.continuation=continuation
        self.attack_id=digest(dict(owner=0,opening=opening,continuation=continuation,source=sha(Path(__file__))))
        self.policy_digest=digest(dict(attack=self.attack_id,opponent=opponent.policy_digest))
    def row(self,o,average=False):
        if o.actor!=0:return self.base.row(o,True)
        if o.round==0 and not o.history:chosen=self.opening
        elif self.continuation=='jam':chosen=max([a for a in o.actions if a>1],default=1)
        else:chosen=1
        if chosen not in o.actions:raise ValueError('fixed attack outside declared legal HU50 scope')
        return [float(a==chosen) for a in o.actions]


class FrozenSeat:
    """One immutable attacker's entire behavior against a changing opponent.

    The caller constructs `attacker` once from an immutable baseline. In
    particular, never construct Force(candidate,a) anew for each comparison.
    Both providers receive only the acting player's legal public observation.
    """
    def __init__(self,opponent,attacker,owner,attack_id):
        if owner not in (0,1) or not isinstance(attack_id,str) or len(attack_id)!=64 or any(c not in '0123456789abcdef' for c in attack_id):raise ValueError('fixed owner and attack identity')
        self.base=opponent;self.attacker=attacker;self.owner=owner;self.attack_id=attack_id
        self.native=getattr(opponent,'native',None);self.rules=getattr(opponent,'rules',None)
        self.policy_digest=digest(dict(opponent=opponent.policy_digest,attack_id=attack_id,owner=owner,source=sha(Path(__file__))))
    def row(self,o,average=False):
        return (self.attacker if o.actor==self.owner else self.base).row(o,True)


def evaluate(p,native,module,folder):
    from gto.qualification.sparse_study import samples,rb_value
    from gto.qualification.action_native import interval
    from gto.qualification.variance_study import compressed
    from gto.qualification.evaluate import atomic
    from gto.native.training import NativeGame
    folder=Path(folder);folder.mkdir(exist_ok=True);path=folder/'result.json'
    if path.exists():raise FileExistsError('fixed attack final evidence immutable')
    attacks=[FixedRoot(p,a,c) for a in (100,101) for c in ('call','jam')];policies=[p]+attacks;values=[[] for _ in policies];start=time.monotonic();n=32768;delta=.001/64
    for j,(deck,tape) in enumerate(samples(17183701,n)):
        for policy,row in zip(policies,values):row.append(rb_value(policy,native,NativeGame([100,100]),deck,tape,module))
        if (j+1)%2048==0:
            compressed(folder/'progress.json.gz',dict(digest=p.policy_digest,n=n,completed=j+1,values=values));print(json.dumps(dict(fixed_attacks_worlds=j+1,seconds=time.monotonic()-start)),flush=True)
    rows=[]
    for a,v in zip(attacks,values[1:]):
        gain=interval([x-y for x,y in zip(v,values[0])],-100,100,delta)
        rows.append(dict(opening=a.opening,continuation=a.continuation,attack_id=a.attack_id,EV=interval(v,-50,50,delta),gain=gain,native_BR_gain_lower=max(0.,gain['interval'][0])))
    compressed(folder/'values.json.gz',dict(digest=p.policy_digest,n=n,seed=17183701,values=values,attack_ids=[a.attack_id for a in attacks]))
    atomic(path,dict(digest=p.policy_digest,n=n,seed=17183701,EV=interval(values[0],-50,50,delta),attacks=rows,native_BR_gain_lower=max(r['native_BR_gain_lower'] for r in rows),family=.999,events=64,seconds=time.monotonic()-start,source_sha=sha(Path(__file__)),full_native_BR_upper=None,selection=False,formal_pass=0,scope='fixed unilateral owner0 policy vs each frozen opponent; lower bounds only, not a Nash certificate'))
