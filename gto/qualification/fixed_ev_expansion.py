"""Fresh fixed-n cells using the already verified pinned evaluator.

Disjoint from earlier v1/v2/v3 KK cells. Four fixed shards; each seed uses
the existing v3 per-cell confidence allocation, no adaptive cell selection.
Print aggregate evidence only; no policy exports or saved checkpoints.
"""
import json,sys,time
from gto.qualification import archived_fixed_ev as fixed

SHARDS=(
 ('QQ','TT','99','88','77','66','55','44'),
 ('33','22','AKs','AJs','ATs','A9s','KQs','KJs'),
)

def run(seed,shard):
    if seed not in fixed.source.PINS or type(shard) is not int or not 0<=shard<len(SHARDS):
        raise ValueError('predeclared seed/shard only')
    labels=SHARDS[shard]
    if len(set(labels))!=len(labels) or set(labels)&(fixed.EXCLUDED|{'KK'}):
        raise ValueError('no repeat cells')
    start=time.monotonic()
    report=fixed.evaluate(seed,labels=labels,max_total_samples=len(labels)*fixed.N)
    rows=[report['rows'][k] for k in labels]
    if report['evaluated_classes']!=len(labels) or report['formal_pass']:
        raise ValueError('incomplete fixed evaluation')
    if any(not x['proposal_precision_pass'] or x['formal_precision_pass'] for x in rows):
        raise ValueError('fixed precision target unmet')
    out=dict(seed=seed,shard=shard,cells=len(labels),samples=report['total_samples'],
             precision=report['proposal_precision_cells'],min_halfwidth=min(x['halfwidth'] for x in rows),
             max_halfwidth=max(x['halfwidth'] for x in rows),wall_seconds=time.monotonic()-start,
             formal_precision_cells=0,learning_updates=0)
    print('FIXED_EXPANSION_QA',json.dumps(out,sort_keys=True),flush=True)
    return out

if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]))
