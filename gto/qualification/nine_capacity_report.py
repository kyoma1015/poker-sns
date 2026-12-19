"""Read-only actual 9max row accounting; no gradient collection or learning."""
import json
from gto.qualification.compact_native_replay import ARCHIVES,load_archive,digest,payload
from gto.qualification.compact_nine import row_accounting

def report_state(state,*,max_infosets,row_budget_bytes):
    if type(max_infosets) is not int or not 1<=max_infosets<=100000 or type(row_budget_bytes) is not int or row_budget_bytes<=0:
        raise ValueError('explicit bounded capacity')
    actions=state['actions']; history=state['behavior_history']
    if not set(history)<=set(actions):
        raise ValueError('history without infoset')
    rows=len(actions)
    charge=row_accounting(actions,history)
    # Same conservative per-row history reservation as CompactLazyMixin.
    reserve=sum(128+16*len(a) for a in actions.values())
    return dict(infosets=rows,iteration=state['t'],legacy_headroom=20000-rows,
                candidate_row_limit=max_infosets,remaining_rows=max_infosets-rows,
                row_accounting_bytes=charge,reserved_history_bytes=reserve,
                remaining_accounted_bytes=row_budget_bytes-charge-reserve,
                admitted_existing_rows=rows<=max_infosets and charge+reserve<=row_budget_bytes,
                payload_sha256=digest(payload(state)),learning_updates=0,
                actual_next_batch_verified=False,formal_pass=False)

def report_all(*,max_infosets=40000,row_budget_bytes=256*1024**2):
    return [dict(seed=seed,mode=mode,**report_state(load_archive(seed,mode),
                 max_infosets=max_infosets,row_budget_bytes=row_budget_bytes))
            for seed,mode in ARCHIVES]

if __name__=='__main__':
    print(json.dumps(report_all(),sort_keys=True))
