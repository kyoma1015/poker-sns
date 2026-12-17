"""Fixed candidate raise-action evaluation plan; no IO, dispatch, or training.

RFI 3BB, response 3bet 10.5BB, and response 4bet 18BB native action
IDs are checked against the actual legal tree before any evaluation.
This bounded pilot is not the formal full preflop release scope.
"""
from . import estimator_plan

NAME='raise-actions-v1'
LABELS=('AA','AKs','72o','K7s')
CONTEXTS=(('rfi',(),8),('vs_open3',(8,),23),('vs_3bet10p5',(8,23),38))
FAMILY_CELLS=24
BUDGET=dict(max_nodes=8,max_edges=128,max_response_rows=12000,max_seconds=20)
# Both frozen 4BET units exhausted eight nodes while remaining well below
# 180 seconds. Increase exact preflop expansion only, before sampling.
DEEP_4BET_BUDGET=dict(max_nodes=32,max_edges=128,max_response_rows=24000,max_seconds=45)


def budget_for(plan_name, unit):
    if plan_name is not None and plan_name not in estimator_plan.RAISE_PLANS:
        raise ValueError('explicit raise frontier plan')
    context=unit['context']
    matches=[(prefix,action) for name,prefix,action in CONTEXTS if name==context]
    if len(matches)!=1 or (tuple(unit['prefix']),unit['action'])!=matches[0]:
        raise ValueError('fixed raise frontier unit')
    return dict(DEEP_4BET_BUDGET if estimator_plan.deep_frontier(plan_name) and context=='vs_3bet10p5' else BUDGET)


def budget_manifest(plan_name):
    if not estimator_plan.deep_frontier(plan_name):
        raise ValueError('new explicit budget manifest only')
    return {name:budget_for(plan_name,dict(context=name,prefix=prefix,action=action))
            for name,prefix,action in CONTEXTS}


def units(seed,digests):
    if type(seed) is not int or seed not in digests:raise ValueError('explicit frozen seed')
    return [dict(seed=seed,context=name,prefix=list(prefix),action=action,labels=list(LABELS),
                 target='actual',policy_digest=digests[seed]) for name,prefix,action in CONTEXTS]


def check_frontier(unit,result,sharing,*,plan_name=None):
    budget=budget_for(plan_name,unit)
    expected_preparation=0 if unit['context']=='rfi' else 1326
    own_reads=26 if unit['context']=='vs_3bet10p5' else 0
    if (sharing['preparation_policy_rows']!=expected_preparation
        or not own_reads<=result['response_rows']<=budget['max_response_rows']
        or not 0<=result['expanded_public_nodes']<=budget['max_nodes']
        or not 0<=result['unresolved_leaves']<=budget['max_edges']+1):
        raise ValueError('raise plan public frontier counters')
