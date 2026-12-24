"""Exact finite-game coupling correction for binary-normalized interval BR.

Couple desired and binary row draws maximally until first mismatch. Its chance
is bounded by chance-law TV plus the sum of row TVs along a public path, clipped
at one. For BR, only opponent rows differ: owner deviations are coupled
identically for EVERY admissible strategy, hence the same bound survives sup.
For baseline EV all seats differ. Payoffs on this COMPLETE finite native tree
lie in its actual terminal range, so expectation differences are at most range
width times mismatch probability. Caller must guard concurrent source/policy/deck
mutations across inputs; hashes bind the captured target but do not grant trust. This is not a statistical CI/uniform52 proof.
"""
from fractions import Fraction as F
import math,json,hashlib
from pathlib import Path
from gto.qualification.native_frontier_intervals import bound
from gto.qualification.residual_eval.rational_wire import parse,text,MAX_BITS


def normalize(row):
    try:a=[parse(x) for x in row]
    except (ValueError,TypeError,OverflowError,ZeroDivisionError):raise ValueError('finite rational probabilities') from None
    if not a or any(v<0 for v in a) or sum(a)<=0:raise ValueError('positive nonnegative probability row')
    return tuple(parse(v/sum(a)) for v in a)


def tv(a,b):return sum((abs(x-y) for x,y in zip(a,b)),F(0))/2

def outward(x,upper):
    y=float(x)
    if (F(y)<x if upper else F(y)>x):y=math.nextafter(y,math.inf if upper else -math.inf)
    return y


def enclose(q,desired_policy,owner,*,desired_chance=None):
    if q.action_scope!='native' or type(owner) is not int or not 0<=owner<q.N:raise ValueError('complete finite native game and owner required')
    # Caller must guard concurrent mutations of q/decks/provider sources across inputs.
    captured={k:tuple(parse(x) for x in row) for k,row in desired_policy.items()}
    exact={};binary={};deltas={}
    for node in q.nodes:
        if node['actor']<0:continue
        for key in node['keys']:
            if key in exact:continue
            if key not in captured:raise ValueError('complete desired policy required')
            row=normalize(captured[key])
            if len(row)!=len(node['children']):raise ValueError('legal action row length')
            # Match interval_br conversion of ORIGINAL supplied values, then normalize.
            converted=normalize([F.from_float(float(parse(x))) for x in captured[key]])
            exact[key]=row;binary[key]=converted;deltas[key]=tv(row,converted)
    wish=normalize(q.weights if desired_chance is None else desired_chance)
    actual=normalize([F.from_float(float(x)) for x in q.weights])
    if len(wish)!=q.W or len(actual)!=q.W:raise ValueError('finite chance dimension')
    chance_tv=tv(wish,actual)
    target=dict(game=q.identity,desired_rows={k:[text(x) for x in v] for k,v in exact.items()},desired_chance=[text(x) for x in wish])
    target_hash=hashlib.sha256(json.dumps(target,sort_keys=True,separators=(',',':'),allow_nan=False,default=lambda x:text(x) if isinstance(x,F) else (_ for _ in ()).throw(TypeError('unsupported target identity'))).encode()).hexdigest()
    proof_sources={name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() for name in ('rational_policy_envelope.py','native_frontier_intervals.py','interval_br.py')}
    proof_sources['residual_eval/rational_wire.py']=hashlib.sha256(Path(__file__).with_name('residual_eval').joinpath('rational_wire.py').read_bytes()).hexdigest()
    def path(k,opponents):
        n=q.nodes[k]
        if n['actor']<0:return F(0)
        here=max((deltas[key] for key in n['keys']),default=F(0)) if not opponents or n['actor']!=owner else F(0)
        return here+max(path(c,opponents) for c in n['children'])
    br_prob=min(F(1),chance_tv+path(0,True));ev_prob=min(F(1),chance_tv+path(0,False))
    bb=q.identity['config']['rules']['bb'];values=[]
    for n in q.nodes:
        if n['actor']<0:
            if 'utility_chips' not in n:raise ValueError('native integer terminal evidence required')
            for row in n['utility_chips']:
                if int(row[owner])!=row[owner]:raise ValueError('integer terminal payoff required')
                values.append(F(int(row[owner]),bb))
    width=max(values)-min(values);br_error=width*br_prob;ev_error=width*ev_prob
    binary_input={k:[float(parse(x)) for x in captured[k]] for k in exact}
    old=bound(q,binary_input,owner,[])
    intervals={}
    for field,error in [('BR_interval',br_error),('EV_interval',ev_error)]:
        lo,hi=map(F,old[field]);intervals[field]=[outward(lo-error,False),outward(hi+error,True)]
    gain_lo=max(F(0),F(intervals['BR_interval'][0])-F(intervals['EV_interval'][1]))
    gain_hi=max(F(0),F(intervals['BR_interval'][1])-F(intervals['EV_interval'][0]))
    intervals['gain_interval']=[outward(gain_lo,False),outward(gain_hi,True)]
    return dict(**intervals,target_identity_sha256=target_hash,proof_source_SHA256=proof_sources,binary_game=old,row_conversion_error=dict(count=len(deltas),max_TV=text(max(deltas.values(),default=F(0))),sum_TV=text(sum(deltas.values(),F(0)))),chance_TV=text(chance_tv),
                BR_conversion_error=text(br_error),EV_conversion_error=text(ev_error),terminal_width=text(width),
                scope='exact desired rational policy/chance on complete declared finite native tree; union coupling bound',
                full_native_BR_upper=None,full_native_NashConv_upper=None,all_chance_error_upper=None,formal_pass=False)


def all_owners(q,desired_policy,*,desired_chance=None):
    captured={k:tuple(parse(x) for x in row) for k,row in desired_policy.items()}
    chance=tuple(parse(x) for x in (q.weights if desired_chance is None else desired_chance))
    rows=[enclose(q,captured,p,desired_chance=chance) for p in range(q.N)]
    if len({r['target_identity_sha256'] for r in rows})!=1:raise ValueError('owner target identity changed')
    lo=sum((F(r['gain_interval'][0]) for r in rows),F(0))
    hi=sum((F(r['gain_interval'][1]) for r in rows),F(0))
    return dict(owners=rows,target_identity_sha256=rows[0]['target_identity_sha256'],proof_source_SHA256=rows[0]['proof_source_SHA256'],finite_unilateral_gain_sum_interval=[outward(lo,False),outward(hi,True)],
        scope='declared finite game unilateral gains only; no multiplayer Nash convergence guarantee',
        full_native_NashConv_upper=None,formal_pass=False)
