"""Replace matched-pot free river folds by a private check/fold subpolicy.

Merely changing fold to check and retaining arbitrary later calls is NOT safe.
Here the branch that would fold instead checks and then never contributes more
chips. Its terminal utility is >=fold-now against EVERY opponent strategy/deal.
The baseline/safe private-mode posterior is reconstructed from own public river
actions. Opponent actions cancel from this posterior; no hidden cards/future
board or global mutable per-hand flag is used. HU zero-ante/rake chipEV only.

The ideal rational behavioral transformation weakly dominates the baseline.
Float emission has an explicitly checked TV<=2^-40 per row; this is a relative
non-regression theorem, NOT an absolute BR/NC or release certificate.
"""
from fractions import Fraction as F
from pathlib import Path
from gto.qualification.native_mccfr import betting,digest
from gto.qualification.policy import act,sha
from gto.qualification.public_response import observe
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.range_continuation import history_action


class Policy:
    emission_TV_upper=F(1,2**40)
    def __init__(self,base,game,*,utility='chipEV'):
        c=checked_config(game)
        if len(c['stacks'])!=2 or c['rules']['bba'] or F(c['rules']['rake_rate']) or utility!='chipEV':raise ValueError('proved HU zero-ante/rake chipEV scope only')
        self.base=base;self.config=c;self.rules=base.rules;self.native=getattr(base,'native',None)
        self.policy_digest=digest(dict(base=base.policy_digest,game=c,source=sha(Path(__file__)),scope='matched-pot river free-fold -> latent safe check/fold',emission_TV=str(self.emission_TV_upper)))

    def baseline(self,o):
        p=[F.from_float(float(x)) for x in self.base.row(o,True)]
        if len(p)!=len(o.actions) or any(x<0 for x in p) or sum(p)<=0:raise ValueError('explicit legal baseline probabilities')
        z=sum(p);return [x/z for x in p]

    @staticmethod
    def free(o):return o.live[0]==o.live[1] and o.price<=o.street[o.actor] and 1 in o.actions and 0 in o.actions

    def exact_row(self,o):
        if len(o.live)!=2 or any(o.live[i]+o.remaining[i]+o.dead[i]!=self.config['stacks'][i] for i in (0,1)):raise ValueError('game identity')
        if o.round!=3:return self.baseline(o)
        if len(o.board)!=5:raise ValueError('river public board required')
        baseline,safe=F(1),F(0);b=betting(self.rules,self.config['stacks'])
        for entry in o.history:
            action=history_action(entry)
            if b.actor==o.actor and b.round==3:
                past=observe(b,o.own,o.board)
                p=self.baseline(past) if baseline else [F(0)]*len(past.actions)
                if self.free(past):
                    newbase=baseline*p[past.actions.index(action)] if action!=0 else F(0)
                    newsafe=safe+baseline*p[past.actions.index(0)] if action==1 else F(0)
                else:
                    newbase=baseline*p[past.actions.index(action)]
                    newsafe=safe if action==0 else F(0)
                z=newbase+newsafe
                baseline,safe=(newbase/z,newsafe/z) if z else (F(0),F(1))
            act(b,action)
        if b.actor!=o.actor or b.round!=o.round or tuple(b.live)!=o.live:raise ValueError('public history replay')
        p=self.baseline(o) if baseline else [F(0)]*len(o.actions)
        if self.free(o):
            result=[baseline*x for x in p];result[o.actions.index(0)]=F(0)
            result[o.actions.index(1)]+=safe+baseline*p[o.actions.index(0)]
        else:
            chosen=1 if o.price<=o.street[o.actor] else 0
            if chosen not in o.actions:raise ValueError('safe continuation must be native legal')
            result=[baseline*x+safe*int(a==chosen) for a,x in zip(o.actions,p)]
        if sum(result)!=1:raise ValueError('latent posterior normalization')
        return result

    def row(self,o,average=False):
        exact=self.exact_row(o);emitted=[float(x) for x in exact];raw=[F.from_float(x) for x in emitted];z=sum(raw)
        error=sum(abs(a-b/z) for a,b in zip(exact,raw))/2
        if error>self.emission_TV_upper:raise ArithmeticError('emitted row exceeds proven TV budget')
        return emitted

    def certificate(self):
        # Raises/calls advance finite integer-chip stacks; generous finite path cap.
        actions=8+4*sum(self.config['stacks']);width=F(sum(self.config['stacks']),self.config['rules']['bb'])
        error=2*width*actions*self.emission_TV_upper
        return dict(ideal_rational_profile_NC_nonincrease=True,
                    emitted_relative_NC_error_upper_rational=str(error),
                    scope='relative bound only; whole HU zero-ante/rake chipEV with this native finite-stack config',
                    full_native_BR_upper=None,formal_pass=False)
