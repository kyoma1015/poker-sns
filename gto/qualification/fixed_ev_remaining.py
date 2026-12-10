"""Finish fresh terminal-call projection cells in disjoint fixed-n shards.

Prior successful v3 cells and previously sampled v1/v2 labels are excluded.
All 146 remaining labels per seed are predetermined, not chosen by outcomes.
Only non-sensitive class coverage and numeric precision flags enter CI logs.
No optimizer, checkpoint writer, external publication or formal admission.
"""
import json,sys,time
from gto.abstract.model import CLASSES
from gto.qualification import archived_fixed_ev as fixed
from gto.qualification.fixed_ev_expansion import SHARDS as EARLY

EXCLUDED=fixed.EXCLUDED|{'KK'}|{x for group in EARLY for x in group}
FRESH=tuple(k for k in CLASSES if k not in EXCLUDED)
SHARDS=8

def run(seed,shard):
    if seed not in fixed.source.PINS or type(shard) is not int or not 0<=shard<SHARDS:
        raise ValueError('predeclared fresh seed/shard only')
    if len(FRESH)!=146 or len(set(FRESH))!=146 or set(FRESH)&EXCLUDED:
        raise ValueError('fresh coverage identity mismatch')
    labels=FRESH[shard::SHARDS]
    if not 1<=len(labels)<=19:raise ValueError('shard work ceiling')
    start=time.monotonic();done=[];samples=0
    for label in labels:
        r=fixed.evaluate(seed,labels=[label],max_total_samples=fixed.N)
        row=r['rows'][label]
        if r['evaluated_classes']!=1 or row['formal_precision_pass'] or r['formal_pass']:
            raise ValueError('incomplete fresh class '+label)
        samples+=r['total_samples']
        print('FRESH_CELL_QA',json.dumps(dict(seed=seed,shard=shard,label=label,
            n=row['n'],precision_pass=row['proposal_precision_pass']),sort_keys=True),flush=True)
        if not row['proposal_precision_pass']:raise ValueError('target not met '+label)
        done.append(row['halfwidth'])
    out=dict(seed=seed,shard=shard,cells=len(done),samples=samples,precision=len(done),
             min_halfwidth=min(done),max_halfwidth=max(done),wall_seconds=time.monotonic()-start,
             formal_precision_cells=0,learning_updates=0)
    print('FRESH_SHARD_QA',json.dumps(out,sort_keys=True),flush=True)
    return out

if __name__=='__main__':run(int(sys.argv[1]),int(sys.argv[2]))
