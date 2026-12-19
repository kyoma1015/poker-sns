"""Uniform LOCAL native BR-gain envelope for a specific passive HU profile.

Not a bound for the active policy. Both players check/call forever, never bet or
fold. Against this fixed opponent, a unilateral deviator cannot win by inducing
a fold and cannot improve by folding. On every complete deal its extra gain is
at most the matched residual stack if it wins, zero otherwise. Revealing future
cards to the BR only enlarges its value. Exclusive winners imply sum gains<=r.
This controls a low-SPR frontier without substituting a global50/100BB cap.
"""
from pathlib import Path
from gto.qualification.policy import sha
from gto.qualification.native_mccfr import digest


class CheckCall:
    def row(self,o,average=False):
        if o.round<1 or len(o.live)!=2 or 1 not in o.actions:raise ValueError('postflop HU passive profile only')
        return [float(a==1) for a in o.actions]


def certify(b):
    if (b.n!=2 or b.done or b.round<1 or any(b.folded) or any(b.dead)
        or b.rules.rake_rate or b.rules.bba or b.price or any(b.street)
        or b.live[0]!=b.live[1] or b.remaining[0]!=b.remaining[1]
        or b.remaining[0]<=0):raise ValueError('equal matched postflop HU zero-ante/rake frontier required')
    r=b.remaining[0]/b.rules.bb
    identity=dict(profile='both always native check/call, never fold/bet',source_sha=sha(Path(__file__)),rules=b.rules.manifest(),live=list(b.live),remaining=list(b.remaining),round=b.round,history=b.history)
    return dict(profile_digest=digest(identity),identity=identity,
                conditional_native_unilateral_gain_upper_bb=[r,r],
                conditional_native_sum_gain_upper_bb=r,
                scope='ONLY this defined passive continuation; every legal unilateral action/private hand/future runout, not the active policy',
                proof='per-deal gain_i <= r*1(owner_i wins); ties0; disjoint winners; expectation/limited information cannot increase this upper',
                full_root_native_BR_upper=None,formal_pass=False)
