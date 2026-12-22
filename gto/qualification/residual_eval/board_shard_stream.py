"""Ordered, streaming exact board receipts. Never publishes partial failure."""
from fractions import Fraction as F
import json
from . import board_shard_contract as c


def compose_stream(plan, receipts, *, verify, check):
    """The caller supplies ordered receipts and a whole-process watchdog.

    No list accumulation, no relaxed provenance, no formal certification.
    Gaps remain unknown; only verified nonoverlapping ranges are counted.
    """
    plan=c.checked_plan(plan)
    if not callable(verify) or not callable(check):
        raise ValueError('independent verifier and work guard required')
    def guard():
        if check() is not True:raise ValueError('stream guard failed')
    guard()
    end=covered=count=0
    keys=set(plan['den']);mass={k:F(0) for k in keys};ev=mass.copy()
    for s in receipts:
        guard()
        if count>=c.TOTAL:raise ValueError('physical shard count cap')
        if not isinstance(s,dict) or set(s)!={'plan_sha256','start','stop','rank_evaluations','mass','ev','shard_sha256'}:
            raise ValueError('exact shard shape')
        canonical=c.shard(plan,s['start'],s['stop'],s['mass'],s['ev'])
        if canonical!=s or type(s['rank_evaluations']) is not int:
            raise ValueError('shard identity changed')
        if s['start']<end:raise ValueError('unsorted or overlapping ranges')
        if verify(json.loads(json.dumps(plan)),json.loads(json.dumps(canonical))) is not True:
            raise ValueError('shard calculation not independently verified')
        guard()
        for k in keys:
            mass[k]+=c.number(canonical['mass'][k]);ev[k]+=c.number(canonical['ev'][k])
            if mass[k]>c.number(plan['eligible'][k]):raise ValueError('combined all-in mass conservation failed')
        end=canonical['stop'];covered+=end-canonical['start'];count+=1
    guard()
    a,b=map(c.number,plan['support']);rows={}
    for k in sorted(keys):
        z,t,tm,eligible=(c.number(plan[f][k]) for f in ('den','terminal','terminal_mass','eligible'))
        m,v=mass[k],ev[k]
        if covered==c.TOTAL and m!=eligible:raise ValueError('combined all-in mass conservation failed')
        if not z:rows[k]=None;continue
        unknown=z-tm-m;lo=(t+v+a*unknown)/z;hi=(t+v+b*unknown)/z
        rows[k]=dict(interval=[c.wire.text(lo),c.wire.text(hi)],interval_width=c.wire.text(hi-lo),
                     integrated=c.wire.text(m/z),residual=c.wire.text(unknown/z),eligible_allin_mass=c.wire.text(eligible/z))
    guard()
    return dict(plan_sha256=plan['plan_sha256'],boards_integrated=covered,full_board_coverage=covered==c.TOTAL,
                shard_count=count,rows=rows,formal_pass=False,formal_precision_cells=0,ordinary_registry_admission=False)
