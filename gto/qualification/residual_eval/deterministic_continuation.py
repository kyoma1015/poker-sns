"""Bounded full-future integration of a declared private law and fixed policy.
No snapshot IO, learning, BR maximization, confidence spending or live activation.
An unfinished tree emits NO certified interval. Cooperative limits require an
outer process watchdog for hostile providers, as in the existing evaluator.
"""
import hashlib,json,time,math,inspect
from pathlib import Path
from fractions import Fraction as F
from gto.qualification.multiplayer_joint import observation
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.range_continuation import history_action
from gto.qualification.frozen_all_action_ev import exact_row
from gto.qualification.residual_eval.rational_wire import text,parse,MAX_BITS


def _bounded(x):
    if max(x.numerator.bit_length(),x.denominator.bit_length())>MAX_BITS:
        raise ValueError('deterministic rational cap; no partial certificate')
    return x


def _replay(native,game,holes,board,prefix):
    s=native.NativeState(game);i=0
    for hand in holes:
        for c in hand:s.apply_action(c)
    for a in prefix:
        while s.is_chance_node() and not s.is_terminal() and i<len(board):s.apply_action(board[i]);i+=1
        if s.is_terminal() or s.is_chance_node() or a not in s.legal_actions():raise ValueError('public prefix/board inconsistent')
        s.apply_action(a)
    while s.is_chance_node() and not s.is_terminal() and i<len(board):s.apply_action(board[i]);i+=1
    if i!=len(board) or list(s.audit()['board'])!=list(board):raise ValueError('unused/inconsistent observed board')
    return s


def integrate(native,game,policy,private_law,*,public_board,public_prefix,hero,expected_digest,
              verify_unchanged,max_nodes=200000,max_seconds=30,max_depth=512,max_cache_rows=8192):
    """Exact supplied-private-law expectation if every native branch completes.

    private_law = [(all_seat_hole_pairs, exact_positive_probability), ...], sum1.
    Remaining chance actions are the full uniform native remaining-card law.
    Opponent posterior correctness is an external obligation, NOT inferred here.
    Policy sees acting own/public Observation only. Zero-policy actions are
    excluded for fixed EV; this is explicitly NOT strategic BR action coverage.
    """
    cfg=checked_config(game);n=len(cfg['stacks'])
    if cfg['fixture'] is not None:raise ValueError('full52 native reference chance required')
    if (type(hero) is not int or not 0<=hero<n or not callable(verify_unchanged)
        or not isinstance(expected_digest,str) or not 0<len(expected_digest)<=256
        or type(max_nodes) is not int or not 1<=max_nodes<=200000
        or type(max_depth) is not int or not 1<=max_depth<=512
        or type(max_cache_rows) is not int or not 0<=max_cache_rows<=8192
        or type(max_seconds) not in (int,float) or not math.isfinite(max_seconds) or not 0<max_seconds<=60):raise ValueError('explicit finite integration limits')
    board=tuple(public_board);prefix=tuple(public_prefix)
    if len(board) not in (0,3,4,5) or len(prefix)>512 or any(type(a) is not int for a in prefix):raise ValueError('public conditioning required')
    if not isinstance(private_law,(list,tuple)) or not 1<=len(private_law)<=8192:raise ValueError('bounded explicit private law')
    law=[];seen=set();mass=F(0)
    for hands,p in private_law:
        holes=tuple(tuple(h) for h in hands);flat=tuple(c for h in holes for c in h)+board
        if len(holes)!=n or any(len(h)!=2 for h in holes) or any(type(c) is not int or not 0<=c<52 for c in flat) or len(set(flat))!=len(flat):raise ValueError('private/public card removal')
        if holes in seen:raise ValueError('duplicate private world')
        seen.add(holes);p=parse(p)
        if p<=0:raise ValueError('strictly positive declared private mass')
        mass=_bounded(mass+p);law.append((holes,p))
    if mass!=1:raise ValueError('exact normalized private law required')
    row_token=getattr(policy.row,'__func__',policy.row)
    def source_pins():
        paths={k:inspect.getsourcefile(fn) for k,fn in dict(observation=observation,config=checked_config,
            history_action=history_action,exact_row=exact_row,rational_text=text,provider=policy.row).items()}
        paths['engine']=__file__
        if any(not v for v in paths.values()):raise ValueError('stable provider/dependency source required')
        return {k:hashlib.sha256(Path(v).read_bytes()).hexdigest() for k,v in paths.items()}
    pins=source_pins()
    identity=dict(dependencies_SHA=pins,game=cfg,policy_digest=expected_digest,public_board=board,public_prefix=prefix,hero=hero,
        private_law_SHA=hashlib.sha256(json.dumps([(h,text(p)) for h,p in law],separators=(',',':')).encode()).hexdigest(),
        native_SHA=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest(),
        source_SHA=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    cpu=time.process_time();wall=time.monotonic();deadline=wall+max_seconds
    terminal=F(0);remaining=F(0);value=F(0);second=F(0);lo=hi=None
    nodes=chance_nodes=terminal_paths=0;stopped=None;cache={}
    def witness():
        if verify_unchanged() is False:raise ValueError('fixed optimizer/policy witness changed')
        cheap()
        if source_pins()!=pins:raise ValueError('provider/dependency source changed')
    def cheap():
        if policy.policy_digest!=expected_digest or getattr(policy.row,'__func__',policy.row) is not row_token:raise ValueError('policy digest/provider changed')
    def stop(depth):
        nonlocal stopped
        cheap()
        if stopped:return True
        if nodes>=max_nodes:stopped='NODE_BUDGET'
        elif time.monotonic()>=deadline:stopped='WALL_BUDGET'
        elif depth>max_depth:stopped='DEPTH_BUDGET'
        return stopped is not None
    def clone(s,holes):
        a=s.audit()
        return _replay(native,game,holes,a['board'],[history_action(h) for h in a['history']])
    def walk(s,holes,p,depth):
        nonlocal terminal,remaining,value,second,lo,hi,nodes,chance_nodes,terminal_paths
        if stop(depth):remaining=_bounded(remaining+p);return
        nodes+=1
        if s.is_terminal():
            returns=s.returns()
            if len(returns)!=n or any(not math.isfinite(v) or int(v)!=v or abs(v)>2**52 for v in returns):raise ValueError('exact native integer cashflow required')
            x=F(int(returns[hero]),cfg['rules']['bb']);terminal=_bounded(terminal+p)
            value=_bounded(value+p*x);second=_bounded(second+p*x*x);terminal_paths+=1
            lo=x if lo is None else min(lo,x);hi=x if hi is None else max(hi,x);return
        actions=tuple(s.legal_actions())
        if s.is_chance_node():
            used=set(c for h in holes for c in h)|set(s.audit()['board'])
            if not actions or len(set(actions))!=len(actions) or set(actions)!=set(range(52))-used:raise ValueError('full remaining-card chance law required')
            rows=[(a,F(1,len(actions))) for a in actions];chance_nodes+=1
        else:
            o=observation(s);key=o.key;cheap()
            if key in cache:probs=cache[key]
            else:
                probs=exact_row(policy,o);cheap()
                if len(cache)<max_cache_rows:cache[key]=probs
            if tuple(o.actions)!=actions or len(probs)!=len(actions):raise ValueError('native row/action identity')
            rows=[(a,w) for a,w in zip(actions,probs) if w]
        rest=F(1)
        for a,w in rows:
            if stop(depth+1):remaining=_bounded(remaining+p*rest);break
            child=clone(s,holes);child.apply_action(a)
            walk(child,holes,_bounded(p*w),depth+1);rest-=w
        else:
            if rest:raise ValueError('normalized positive branch coverage')
    witness()
    try:
        rest=F(1)
        for holes,p in law:
            if stop(0):remaining=_bounded(remaining+rest);break
            walk(_replay(native,game,holes,board,prefix),holes,p,0);rest-=p
        if terminal+remaining!=1:raise ValueError('exact terminal/residual mass partition')
        complete=remaining==0
        variance=_bounded(second-value*value) if complete else None
        if variance is not None and variance<0:raise ValueError('exact variance identity')
        result=dict(schema='deterministic-native-fixed-continuation-v1',identity=identity,
            status='EXACT_COMPLETE' if complete else 'INCOMPLETE_NO_CERTIFICATE',
            terminal_mass=text(terminal),residual_mass=text(remaining),terminal_contribution=text(value),
            EV=text(value) if complete else None,EV_interval=[text(value),text(value)] if complete else None,
            certified_payoff_support=[text(lo),text(hi)] if complete else None,
            exact_payoff_variance=text(variance) if complete else None,
            visited_nodes=nodes,chance_nodes=chance_nodes,terminal_paths=terminal_paths,policy_cache_rows=len(cache),stop_reason=stopped,
            conditional_future_chance_error_upper=0 if complete else None,arithmetic_error_upper=0 if complete else None,
            private_law_error_upper=None,pure_fixed_provider_external_obligation=True,caller_full_source_pin_required=True,full_native_BR_upper=None,full_native_NashConv_upper=None,
            scope='fixed policy; explicit conditional private law; all remaining native chance and positive-policy actions ONLY',
            formal_precision_cells=0,formal_pass=False,learning_updates=0,
            CPU_seconds=time.process_time()-cpu,wall_seconds=time.monotonic()-wall,
            resource_scope='cooperative total traversal limits; caller process watchdog required')
    finally:witness()
    return result
