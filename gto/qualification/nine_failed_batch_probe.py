"""Read-only discovery for two archived batches that hit the row cap.
No optimizer step, no checkpoint output, no new policy or training iteration.
Native traversal computes transient estimators only to reproduce row discovery.
"""
import json, random, time
from gto.qualification.compact_native_replay import restore_pair,digest,payload
from gto.qualification.compact_nine import FrozenRegretView,row_accounting

FAILED_CASES=((17124101,'iid'),(17124102,'stratified'))

def inspect_failed_batch(native,seed,mode):
    if (seed,mode) not in FAILED_CASES:
        raise ValueError('only known cap-stop cases may be inspected')
    _,q,report=restore_pair(native,seed,mode,max_infosets=40000,
                           row_budget_bytes=256*1024**2,allow_rebuilt_native=True)
    before=digest(payload(q.state()))
    rng_state=q.rng.getstate();batch=q.batch
    original_seconds=q.max_seconds
    # Extra wall time is diagnostic only; keep the original node budget.
    q.max_seconds=30
    actions={};infos={};budget=dict(nodes=0,start=time.monotonic())
    try:
        pi=FrozenRegretView(q.R)
        deck=q._draw();seeds=[q.rng.getrandbits(128) for _ in range(q.N)]
        for owner in range(q.N):
            part=q.collect(owner,deck,random.Random(seeds[owner]),pi,budget=budget)
            for k,a in part['actions'].items():
                if k in actions and actions[k]!=a:raise ValueError('diagnostic action identity mismatch')
                if len(a)>1 or k in q.actions:actions[k]=a
            for k,v in part['info'].items():
                if k in infos and infos[k]!=v:raise ValueError('diagnostic ownparent mismatch')
                infos[k]=v
        combined={**q.actions,**actions}
        if set(combined)!=set(q.lazy_info)|set(infos):
            raise ValueError('diagnostic incomplete lazy metadata')
        needed=len(combined)
        charge=row_accounting(combined,q.behavior_history)+sum(128+16*len(a) for a in combined.values())
        result=dict(seed=seed,mode=mode,existing_infosets=len(q.actions),needed_infosets=needed,
                    new_infosets=needed-len(q.actions),legacy_limit=20000,legacy_would_block=needed>20000,
                    candidate_limit=q.max_infosets,candidate_would_admit=needed<=q.max_infosets and charge<=q.row_budget_bytes,
                    accounted_bytes=charge,row_budget_bytes=q.row_budget_bytes,nodes=budget['nodes'],
                    diagnostic_seconds=time.monotonic()-budget['start'],historical_binary_exact=report['native_binary_exact'],
                    historical_source_exact=report['source_exact'],optimizer_updates=0,formal_pass=False)
    finally:
        q.rng.setstate(rng_state);q.batch=batch;q.max_seconds=original_seconds
        if digest(payload(q.state()))!=before:
            raise RuntimeError('read-only diagnostic mutated optimizer state')
    return dict(**result,state_unchanged=True,actual_learning_verified=False)

def main():
    import os
    from gto.qualification.build import load
    _,native=load(os.environ['QUALIFICATION_BUILD'])
    for seed,mode in FAILED_CASES:
        result=inspect_failed_batch(native,seed,mode)
        print('FAILED_BATCH_QA',json.dumps(result,sort_keys=True),flush=True)
        if not result['legacy_would_block'] or not result['candidate_would_admit']:
            raise ValueError('actual discovery did not demonstrate bounded admission beyond old cap')

if __name__=='__main__':main()
