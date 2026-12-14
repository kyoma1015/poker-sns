"""Fixed candidate raise-action evaluation plan; no IO, dispatch, or training.

RFI 3BB, response 3bet 10.5BB, and response 4bet 18BB native action
IDs are checked against the actual legal tree before any evaluation.
This bounded pilot is not the formal full preflop release scope.
"""
NAME='raise-actions-v1'
LABELS=('AA','AKs','72o','K7s')
CONTEXTS=(('rfi',(),8),('vs_open3',(8,),23),('vs_3bet10p5',(8,23),38))
FAMILY_CELLS=24
BUDGET=dict(max_nodes=8,max_edges=128,max_response_rows=12000,max_seconds=20)


def units(seed,digests):
    if type(seed) is not int or seed not in digests:raise ValueError('explicit frozen seed')
    return [dict(seed=seed,context=name,prefix=list(prefix),action=action,labels=list(LABELS),
                 target='actual',policy_digest=digests[seed]) for name,prefix,action in CONTEXTS]


def check_frontier(unit,result,sharing):
    expected_preparation=0 if unit['context']=='rfi' else 1326
    own_reads=26 if unit['context']=='vs_3bet10p5' else 0
    if (sharing['preparation_policy_rows']!=expected_preparation
        or not own_reads<=result['response_rows']<=BUDGET['max_response_rows']
        or not 0<=result['expanded_public_nodes']<=BUDGET['max_nodes']
        or not 0<=result['unresolved_leaves']<=BUDGET['max_edges']+1):
        raise ValueError('raise plan public frontier counters')
