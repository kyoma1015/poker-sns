"""Actual causal posterior -> complete conditional native BR, opt-in only.
Predecessor history is fixed. This is NOT an unconditional preflop BR bound.
No sampling, learning, snapshot IO or activation of an existing remote plan.
"""
import itertools,hashlib,json,time,math
from pathlib import Path
from fractions import Fraction as F
from gto.qualification.multiplayer_joint import Joint
from gto.qualification.public_response import Observation
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.frozen_all_action_ev import exact_row
from gto.qualification.rational_policy_envelope import all_owners
from gto.qualification.residual_eval.rational_wire import parse,text


def evaluate(native,game,policy,posterior,*,hero,own,public_prefix,public_board,expected_digest,verify,
             max_worlds=16384,max_world_nodes=200000,max_nodes=10000,seconds=20):
    cfg=checked_config(game);start=time.monotonic()
    if (not 2<=game.num_players()<=9 or type(hero) is not int or not 0<=hero<game.num_players() or not callable(verify)
        or type(max_worlds) is not int or not 1<=max_worlds<=16384 or type(max_world_nodes) is not int or not 1<=max_world_nodes<=200000
        or type(max_nodes) is not int or not 1<=max_nodes<=100000 or type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=60):raise ValueError('bounded two-to-nine-player conditional native unilateral BR')
    deadline=start+seconds
    board=tuple(public_board);prefix=tuple(public_prefix)
    if len(board) not in (3,4,5):raise ValueError('known public subgame board required')
    ident=posterior.identity
    if (ident['game']!=cfg or ident['policy_digest']!=expected_digest or ident['native_sha256']!=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest()
        or tuple(v for k,v in ident['events'] if k=='card')!=board or tuple(v for k,v in ident['events'] if k=='action')!=prefix):raise ValueError('actual posterior/native/public identity mismatch')
    before=posterior.fingerprint();token=getattr(policy.row,'__func__',policy.row)
    def check():
        if time.monotonic()>=deadline:raise TimeoutError('conditional BR cooperative deadline')
        if policy.policy_digest!=expected_digest or getattr(policy.row,'__func__',policy.row) is not token:raise ValueError('fixed provider changed')
    def witness():
        if verify() is False or posterior.fingerprint()!=before:raise ValueError('posterior/optimizer changed')
        check()
    def report(status,**values):return dict(schema='posterior-native-conditional-br-v1',status=status,posterior_sha256=before,policy_digest=expected_digest,
        hero=hero,hero_private_support_conditioned=(own is not None),opponent_information_scope='all-owner rows concern this conditioned private-support game; not original unconditioned opponent BR',public_prefix=list(prefix),public_board=list(board),scope='actual conditional posterior after fixed predecessor history; all legal future actions only',
        full_native_BR_upper=None,full_native_NashConv_upper=None,formal_pass=False,formal_precision_cells=0,learning_updates=0,**values)
    witness()
    try:
        z=posterior.conditional_mass(hero,own)
        if not z:return report('ZERO_ACTUAL_REACH',owners=None,conditional_gain_sum_interval=None)
        decks=[];wanted=[]
        for hands,p in posterior.iter_joint(hero,own):
            check();private=tuple(c for hand in hands for c in hand);remaining=tuple(c for c in range(52) if c not in private and c not in board)
            future=5-len(board);den=math.perm(len(remaining),future)
            for runout in itertools.permutations(remaining,future):
                check()
                if len(decks)>=max_worlds:return report('PRIVATE_CHANCE_LAW_LIMIT',owners=None,conditional_gain_sum_interval=None,enumerated_worlds=len(decks),max_worlds=max_worlds)
                first=private+board+runout;decks.append(list(first)+[c for c in remaining if c not in runout]);wanted.append(parse(p/den))
        if not wanted or sum(wanted,F(0))!=1:raise ValueError('complete exact conditional joint law required')
        limit=min(max_nodes,max_world_nodes//len(decks))
        if limit<1:return report('WORLD_NODE_LIMIT',owners=None,conditional_gain_sum_interval=None)
        # Keep every positive desired world, including probabilities below float
        # range. The exact desired-vs-binary TV is corrected by the bound engine.
        weights=[max(float(p),math.ulp(0.0)) for p in wanted];total=math.fsum(weights);weights=[w/total for w in weights]
        try:q=Joint(native,game,decks,weights,action_scope='native',public_prefix=prefix,public_board=board,max_nodes=limit,max_seconds=min(30,max(.001,deadline-time.monotonic())))
        except ValueError as e:
            if str(e).startswith('finite tree/time cap;'):return report('NATIVE_TREE_LIMIT',owners=None,conditional_gain_sum_interval=None,worlds=len(decks),node_cap=limit)
            raise
        pi={}
        for key in q.actions:
            check();r=json.loads(key)
            for k in ('own','board','remaining','street','live','dead','folded','actions'):r[k]=tuple(r[k])
            r['history']=tuple(tuple(h) for h in r['history']);o=Observation(**r)
            pi[key]=exact_row(policy,o);check()
        result=all_owners(q,pi,desired_chance=wanted);check()
        keep=('BR_interval','EV_interval','gain_interval','target_identity_sha256','proof_source_SHA256','row_conversion_error','chance_TV','BR_conversion_error','EV_conversion_error')
        return report('COMPLETE_CONDITIONAL_NATIVE_BOUND',owners=[{k:r[k] for k in keep} for r in result['owners']],
            conditional_gain_sum_interval=result['finite_unilateral_gain_sum_interval'],target_identity_sha256=result['target_identity_sha256'],
            worlds=len(decks),nodes=len(q.nodes),policy_rows=len(pi),exact_private_and_future_mass='1',
            posterior_private_scope=ident['private_scope'],wall_seconds=time.monotonic()-start)
    finally:witness()
