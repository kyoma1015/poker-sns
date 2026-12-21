"""Restored fixed-provider -> actual public posterior -> opt-in math kernels.
Internal postflop continuation only. No remote dispatch, learning, asset IO,
4bet preflop expansion budgets, registry mutation or formal quality promotion.
"""
import hashlib,json,time,itertools,math
from pathlib import Path
from fractions import Fraction as F
from gto.abstract.model import CLASSES,classes
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.public_policy_posterior import build
from gto.qualification.residual_eval.posterior_continuation import evaluate as posterior_ev
from gto.qualification.posterior_native_br import evaluate as native_bound
from gto.qualification.residual_eval.rational_wire import text


def request(value):
    keys={'schema','public_prefix','public_board','hero','labels','kind','forced_action_ordinal','limits'}
    if not isinstance(value,dict) or set(value)!=keys or value['schema']!='posterior-math-v1':raise ValueError('explicit posterior math request schema')
    prefix=tuple(value['public_prefix']);board=tuple(value['public_board']);labels=tuple(value['labels']);limits=dict(value['limits'])
    if len(prefix)>512 or any(type(a) is not int for a in prefix) or len(board) not in (3,4,5) or len(set(board))!=len(board) or any(type(c) is not int or not 0<=c<52 for c in board):raise ValueError('known public internal-continuation root')
    if type(value['hero']) is not int or not 0<=value['hero']<9 or not labels or len(set(labels))!=len(labels) or not set(labels)<=set(CLASSES) or value['kind'] not in ('ev','br','both'):raise ValueError('explicit hero/169 class/method')
    forced=value['forced_action_ordinal']
    if forced is not None and (type(forced) is not int or not 0<=forced<len(prefix)):raise ValueError('explicit do-action index')
    if set(limits)!={'seconds','max_policy_rows','max_worlds','max_nodes'}:raise ValueError('exact math work limits')
    if type(limits['seconds']) not in (int,float) or not math.isfinite(limits['seconds']) or not 0<limits['seconds']<=60:raise ValueError('cooperative wall ceiling')
    for name,cap in [('max_policy_rows',100000),('max_worlds',16384),('max_nodes',200000)]:
        if type(limits[name]) is not int or not 1<=limits[name]<=cap:raise ValueError('explicit work ceiling')
    return dict(schema=value['schema'],public_prefix=prefix,public_board=board,hero=value['hero'],labels=labels,kind=value['kind'],forced_action_ordinal=forced,limits=limits)


def public_events(native,game,prefix,board):
    n=game.num_players();private=[c for c in range(52) if c not in board][:2*n]
    s=native.NativeState(game)
    for c in private:s.apply_action(c)
    events=[];actors=[];i=0
    def chance():
        nonlocal i
        while s.is_chance_node() and not s.is_terminal() and i<len(board):
            events.append(('card',board[i]));s.apply_action(board[i]);i+=1
    for a in prefix:
        chance()
        if s.is_terminal() or s.is_chance_node() or a not in s.legal_actions():raise ValueError('illegal public replay')
        actors.append((len(events),s.current_player(),tuple(s.legal_actions())));events.append(('action',a));s.apply_action(a)
    chance()
    if i!=len(board) or tuple(s.audit()['board'])!=tuple(board):raise ValueError('public board/history mismatch')
    return tuple(events),tuple(actors),s


def evaluate(native,game,policy,value,*,expected_digest,verify_unchanged):
    plan=request(value);cfg=checked_config(game);hero=plan['hero']
    if hero>=game.num_players() or not callable(verify_unchanged):raise ValueError('native profile/owner mismatch')
    start=time.monotonic();deadline=start+plan['limits']['seconds'];before_digest=policy.policy_digest
    if before_digest!=expected_digest:raise ValueError('restored selected policy digest')
    provider_token=getattr(policy.row,'__func__',policy.row)
    plan_SHA=hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    def check():
        if time.monotonic()>=deadline:raise TimeoutError('whole posterior math cooperative deadline')
        if policy.policy_digest!=expected_digest or getattr(policy.row,'__func__',policy.row) is not provider_token:raise ValueError('selected policy/provider changed')
        return True
    def witness():
        if verify_unchanged() is False:raise ValueError('array/RNG witness failed')
        check()
    witness()
    try:
        events,actors,state=public_events(native,game,plan['public_prefix'],plan['public_board'])
        forced=()
        if plan['forced_action_ordinal'] is not None:
            index,actor,legal=actors[plan['forced_action_ordinal']]
            if actor!=hero:raise ValueError('only target owner action may be intervened')
            action=events[index][1]
            if action==0 or action>1 and action==max(legal):raise ValueError('completed Fold/Jam actions are excluded')
            forced=(index,)
        posterior=build(native,game,policy,events,policy_digest=expected_digest,verify=check,seconds=max(.001,deadline-time.monotonic()),max_policy_rows=plan['limits']['max_policy_rows'],forced_actions=forced)
        class FrozenRows:
            def __init__(self):self.cache={};self.hits=0;self.calls=0
            @property
            def policy_digest(inner):return policy.policy_digest
            def row(inner,o,average=False):
                check();key=(o.key,bool(average))
                if key in inner.cache:inner.hits+=1;return inner.cache[key]
                if posterior.policy_rows+inner.calls>=plan['limits']['max_policy_rows']:raise ValueError('whole posterior math policy-row budget')
                from gto.qualification.residual_eval.rational_wire import parse
                value=tuple(parse(x) for x in policy.row(o,average));check();inner.calls+=1
                if len(inner.cache)<8192:inner.cache[key]=value
                return value
        cached=FrozenRows()
        posterior_pin=posterior.fingerprint();rows={};groups=dict(zip(CLASSES,classes()))
        for label in plan['labels']:
            check();own=tuple(tuple(sorted(h)) for h in groups[label])
            try:z=posterior.conditional_mass(hero,own)
            except ValueError as e:
                if 'normalizer UNKNOWN' not in str(e):raise
                rows[label]=dict(status='UNKNOWN_MULTIWAY_NORMALIZER',EV=None,BR=None);continue
            if z==0:
                rows[label]=dict(status='ZERO_ACTUAL_REACH',EV=None,BR=None);continue
            row=dict(status='BOUNDED_INTERNAL_MATH',conditional_class_probability=text(z/posterior.Z) if posterior.Z else None,EV=None,BR=None)
            if plan['kind'] in ('ev','both'):
                row['EV']=posterior_ev(native,game,cached,posterior,hero=hero,own=own,public_prefix=plan['public_prefix'],public_board=plan['public_board'],expected_digest=expected_digest,verify=check,max_worlds=plan['limits']['max_worlds'],max_nodes=plan['limits']['max_nodes'],seconds=max(.001,deadline-time.monotonic()))
            if plan['kind'] in ('br','both'):
                if game.num_players()!=2:row['BR']=dict(status='UNKNOWN_MULTIPLAYER_NATIVE_BR',full_native_BR_upper=None)
                elif state.is_terminal() or state.is_chance_node() and sum(r>0 and not f for r,f in zip(state.audit()['remaining'],state.audit()['folded']))<2:
                    row['BR']=dict(status='NO_FUTURE_STRATEGIC_DECISIONS',conditional_unilateral_gain_interval=[0,0],BR_value=None,full_native_BR_upper=None)
                else:row['BR']=native_bound(native,game,cached,posterior,hero=hero,own=own,public_prefix=plan['public_prefix'],public_board=plan['public_board'],expected_digest=expected_digest,verify=check,max_worlds=plan['limits']['max_worlds'],max_nodes=min(100000,plan['limits']['max_nodes']),seconds=max(.001,deadline-time.monotonic()))
            rows[label]=row
        if posterior.fingerprint()!=posterior_pin:raise ValueError('posterior factors changed')
        result=dict(schema='restored-public-posterior-math-v1',policy_digest=expected_digest,game=cfg,plan=plan,plan_SHA=plan_SHA,posterior=posterior.summary(),rows=rows,
            shared_policy_rows=dict(queries=cached.calls,hits=cached.hits,stored=len(cached.cache)),parent_array_rng_verified=True,formal_precision_cells=0,formal_pass=False,ordinary_registry_admission=False,learning_updates=0,
            full_native_BR_upper=None,full_native_NashConv_upper=None,
            scope='internal continuation conditioned on public board/history and explicit interventions; NOT full preflop EV/BR',
            wall_seconds=time.monotonic()-start,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    finally:witness()
    return result
