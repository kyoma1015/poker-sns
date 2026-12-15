"""Exact aggregate-only forced-showdown shard contract, not a proof of provenance."""
from fractions import Fraction as F
from math import comb
import hashlib
import json
from . import rational_wire as wire

TOTAL = comb(52, 5)
MAX_BOARDS = 4096
MAX_SHARDS = 4096


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def number(x):
    if type(x) not in (str, int, F):
        raise ValueError('exact rational required')
    return wire.parse(x)


def sha_check(x):
    if type(x) is not str or len(x) != 64 or any(c not in '0123456789abcdef' for c in x):
        raise ValueError('explicit SHA256 identity required')
    return x


def vector(x, keys):
    if not isinstance(x, dict) or set(x) != keys:
        raise ValueError('complete class vector required')
    return {k: wire.text(number(v)) for k, v in x.items()}


def prepare(law_sha256, engine_sha256, *, den, terminal, terminal_mass, eligible, support):
    if not isinstance(den, dict) or not 1 <= len(den) <= 169 or any(type(k) is not str or not 1 <= len(k) <= 3 for k in den):
        raise ValueError('bounded hand classes required')
    keys = set(den)
    a, b = map(number, support)
    if a >= b:
        raise ValueError('physical support')
    body = dict(law_sha256=sha_check(law_sha256), engine_sha256=sha_check(engine_sha256),
                den=vector(den, keys), terminal=vector(terminal, keys), terminal_mass=vector(terminal_mass, keys),
                eligible=vector(eligible, keys), support=[wire.text(a), wire.text(b)], total_boards=TOTAL)
    for k in keys:
        z,t,m,u = (number(body[f][k]) for f in ('den','terminal','terminal_mass','eligible'))
        if not 0 <= m <= m+u <= z or not a*m <= t <= b*m:
            raise ValueError('original mass or terminal partition')
    return dict(body, plan_sha256=digest(body))


def checked_plan(plan):
    if not isinstance(plan, dict) or set(plan) != {'law_sha256','engine_sha256','den','terminal','terminal_mass','eligible','support','total_boards','plan_sha256'}:
        raise ValueError('exact plan shape')
    p = prepare(plan['law_sha256'], plan['engine_sha256'], **{k:plan[k] for k in ('den','terminal','terminal_mass','eligible','support')})
    if p != plan or type(plan['total_boards']) is not int:
        raise ValueError('plan identity changed')
    return p


def shard(plan, start, stop, mass, ev):
    plan = checked_plan(plan)
    if type(start) is not int or type(stop) is not int or not 0 <= start < stop <= TOTAL or stop-start > MAX_BOARDS:
        raise ValueError('bounded nonempty board index range')
    keys = set(plan['den']);a,b = map(number,plan['support'])
    mass, ev = vector(mass,keys), vector(ev,keys)
    for k in keys:
        m,v = number(mass[k]),number(ev[k])
        if not 0 <= m <= number(plan['eligible'][k]) or not a*m <= v <= b*m:
            raise ValueError('shard mass or EV outside support')
    body = dict(plan_sha256=plan['plan_sha256'], start=start, stop=stop, rank_evaluations=1081*(stop-start), mass=mass, ev=ev)
    return dict(body, shard_sha256=digest(body))


def compose(plan, shards, *, verify):
    """verify(plan, shard) must establish computation provenance, not just hash.

    All ranges refer to the same fixed permutation of C(52,5) boards. Gaps
    remain unresolved. No statistical extrapolation or registry promotion.
    """
    plan=checked_plan(plan)
    if not callable(verify) or not isinstance(shards,(list,tuple)) or len(shards)>MAX_SHARDS:
        raise ValueError('bounded shards and independent verifier required')
    accepted=[]
    for s in shards:
        if not isinstance(s,dict) or set(s)!={'plan_sha256','start','stop','rank_evaluations','mass','ev','shard_sha256'}:
            raise ValueError('exact shard shape')
        canonical=shard(plan,s['start'],s['stop'],s['mass'],s['ev'])
        if canonical!=s or type(s['rank_evaluations']) is not int:
            raise ValueError('shard identity changed')
        accepted.append(canonical)
    accepted.sort(key=lambda s:s['start'])
    end=0; covered=0; keys=set(plan['den']); mass={k:F(0) for k in keys};ev=mass.copy()
    for s in accepted:
        if s['start']<end:
            raise ValueError('overlapping or duplicate board ranges')
        end=s['stop'];covered+=end-s['start']
        if verify(json.loads(json.dumps(plan)),json.loads(json.dumps(s))) is not True:
            raise ValueError('shard calculation not independently verified')
        for k in keys:
            mass[k]+=number(s['mass'][k]);ev[k]+=number(s['ev'][k])
    a,b=map(number,plan['support']);rows={}
    for k in sorted(keys):
        z,t,tm,eligible=(number(plan[f][k]) for f in ('den','terminal','terminal_mass','eligible'))
        m,v=mass[k],ev[k]
        if m>eligible or (covered==TOTAL and m!=eligible):
            raise ValueError('combined all-in mass conservation failed')
        if not z:
            rows[k]=None;continue
        unknown=z-tm-m; lo=(t+v+a*unknown)/z;hi=(t+v+b*unknown)/z
        rows[k]=dict(interval=[wire.text(lo),wire.text(hi)], interval_width=wire.text(hi-lo),
                     integrated=wire.text(m/z), residual=wire.text(unknown/z), eligible_allin_mass=wire.text(eligible/z))
    return dict(plan_sha256=plan['plan_sha256'], boards_integrated=covered, full_board_coverage=covered==TOTAL,
                shard_count=len(accepted), rows=rows, formal_pass=False, formal_precision_cells=0, ordinary_registry_admission=False)
