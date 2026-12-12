"""Small post-audit nonterminal-only pilot; no asset IO or automatic execution.

A restored authorized caller supplies native/game/frozen policy and an actual
arrays/RNG unchanged verifier. This does NOT add tasks to the completed52-unit
plan or change its successful Jam/Fold receipts.
"""
import hashlib,json
from fractions import Fraction as F
from gto.qualification import nonterminal_ev as e

DIGESTS={17120101:'257d273b275a4a70f79d4a29dc03bdbc26dd30236128d3b210aff79d2bbab3ee',
         17120102:'ee82e5d9e541076d09c1fbe1a95898c5b5bc8b98437a9168957a0a6037ee9074'}
CONTEXTS={'rfi':((),(1,23)), 'vs_open3p5':((9,),(1,14)), 'vs_3bet10p5':((8,23),(1,38))}
LABELS=('AA','AKs','72o','K7s')
BUDGET=dict(max_nodes=8,max_edges=128,max_response_rows=12000,max_seconds=20)

def units(seed):
    if type(seed) is not int or seed not in DIGESTS:raise ValueError('explicit frozen seed')
    return [dict(seed=seed,context=name,prefix=list(prefix),action=a,labels=list(LABELS),target='actual',
                 policy_digest=DIGESTS[seed],**BUDGET) for name,(prefix,actions) in CONTEXTS.items() for a in actions]

def identity():
    return hashlib.sha256(json.dumps([u for seed in DIGESTS for u in units(seed)],sort_keys=True,separators=(',',':')).encode()).hexdigest()

def validate(native,game):
    from gto.qualification.multiplayer_scope import checked_config
    cfg=checked_config(game)
    if cfg['stacks']!=[100,100] or cfg['rules']['bb']!=2 or cfg['rules']['bba'] or F(cfg['rules']['rake_rate']):
        raise ValueError('isolated HU50 zero ante/rake pilot only')
    for prefix,actions in CONTEXTS.values():
        s=e.base.prepare_state(native,game,list(range(52)),prefix);legal=s.legal_actions()
        if any(a not in legal or a==0 or a==max(legal) for a in actions):raise ValueError('new non-Fold/non-Jam native actions required')
    return dict(plan_SHA=identity(),units=12,requested_actual_class_action_cells=48,Jam_cells=0,Fold_cells=0,
        board_samples=0,learning_updates=0,cooperative_requested_seconds_per_seed=120,
        wall_limit_scope='six cooperative20s callbacks; restored caller must enforce subprocess timeout',
        protected_reads='NONE implemented; requires separately authorized restored caller',
        formal_precision_cells=0,formal_pass=False)

def run(native,game,policy,seed,verify_unchanged):
    validate(native,game)
    if not callable(verify_unchanged) or policy.policy_digest!=DIGESTS.get(seed):raise ValueError('matching frozen policy and actual unchanged verifier required')
    reports=[];verify_unchanged()
    for u in units(seed):
        try:
            q=e.decompose(native,game,policy,u['prefix'],u['action'],expected_digest=u['policy_digest'],
                          labels=tuple(u['labels']),target=u['target'],**BUDGET)
            report=q.enclose()
        except TimeoutError:
            report=dict(status='RESOURCE_STOP_BEFORE_NORMALIZATION',rows=None,formal_precision_cells=0)
        verify_unchanged()
        if policy.policy_digest!=DIGESTS[seed]:raise ValueError('policy changed during pilot')
        reports.append(dict(unit=u,result=report))
    return dict(plan_SHA=identity(),seed=seed,policy_digest=DIGESTS[seed],reports=reports,
                board_samples=0,learning_updates=0,Jam_cells_recomputed=0,Fold_cells_recomputed=0,
                formal_precision_cells=0,full_native_BR_upper=None,formal_pass=False)
