"""Immutable bounded HU50 qualification work units.

Historical successful jam and fold cells are excluded. Remaining native
actions receive exact fold EV or blocker-corrected continuation envelopes, never a
precision claim merely because a rollout ran. No external task input beyond
one exact allowlisted seed/task pair. No credentials or remote writes.
"""
from gto.hand169 import CLASSES
from fractions import Fraction as F
import hashlib,json

SEEDS=(17120101,17120102)
DIGESTS={17120101:'257d273b275a4a70f79d4a29dc03bdbc26dd30236128d3b210aff79d2bbab3ee',
         17120102:'ee82e5d9e541076d09c1fbe1a95898c5b5bc8b98437a9168957a0a6037ee9074'}
CONTEXTS={'rfi':(), 'vs_open3p5':(9,), 'vs_3bet10p5':(8,23)}
ACTIONS={'rfi':99,'vs_open3p5':91,'vs_3bet10p5':67}
DONE=('AA','AQs','72o')
# Receipt provenance: run 48629122474/job 149448067703 and
# run 48624415361/job 149431534244. Each 9 jam + 9 exact fold cells.
REMAINING=tuple(x for x in CLASSES if x not in DONE)
SHARDS=4
RESIDUAL_MAX_N=4096
RESIDUAL_PATHS_PER_UNIT=32768
BR_N=128
BR_EXPANSIONS=1200
BR_EDGES=30000
# Fresh nonfold/nonjam action confidence family, distinct from initial n=2.
ACTION_DELTA=F(1,8000)/(2*3*169*103)
BR_DELTA=F(1,8000)/4

def tasks():
    return tuple(f'{kind}-{context}-{i}' for kind in ('jam','action') for context in CONTEXTS for i in range(SHARDS))+('br-0','br-1')

def unit(seed,task):
    if type(seed) is not int or seed not in SEEDS or task not in tasks():
        raise ValueError('exact bounded qualification unit required')
    d=dict(seed=seed,task=task,policy_digest=DIGESTS[seed])
    if task.startswith('br-'):
        return dict(d,kind='br',owner=int(task[-1]),n=BR_N,max_expansions=BR_EXPANSIONS,max_edges=BR_EDGES)
    kind,name,i=task.split('-');i=int(i)
    labels=tuple(CLASSES[i::SHARDS])
    remaining=tuple(x for x in labels if x not in DONE)
    if kind=='jam':
        return dict(d,kind=kind,context=name,jam_labels=remaining,max_samples=len(remaining)*2**25)
    # Partition actions instead of hands: one exact opponent-response table
    # serves all 169 classes with blocker removal. No duplicated row tables.
    indices=tuple(range(i,ACTIONS[name]-2,SHARDS))
    return dict(d,kind=kind,context=name,labels=tuple(CLASSES),
                fold_labels=REMAINING if i==0 else (),action_indices=indices,
                max_residual_n=RESIDUAL_MAX_N,max_paths=RESIDUAL_PATHS_PER_UNIT,
                max_response_rows=1326*len(indices))

def matrix():
    return [dict(seed=s,task=t) for s in SEEDS for t in tasks()]

def identity():
    plan=[unit(x['seed'],x['task']) for x in matrix()]
    return hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()

def validate_coverage():
    for s in SEEDS:
        for name in CONTEXTS:
            for kind,key,expected in [('action','action_indices',tuple(range(ACTIONS[name]-2))),('jam','jam_labels',REMAINING),('action','fold_labels',REMAINING)]:
                rows=[unit(s,f'{kind}-{name}-{i}') for i in range(SHARDS)]
                flat=[x for r in rows for x in r[key]]
                if len(flat)!=len(expected) or set(flat)!=set(expected):
                    raise ValueError('duplicate or missing qualification cell')
    return dict(units=len(matrix()),new_jam_cells=2*3*166,new_fold_cells=2*3*166,
        fresh_nonfold_nonjam_cells=2*169*sum(n-2 for n in ACTIONS.values()),
        max_jam_samples=sum(unit(x['seed'],x['task']).get('max_samples',0) for x in matrix()),
        max_action_paths=sum(unit(x['seed'],x['task']).get('max_paths',0) for x in matrix()),
        max_response_rows=sum(unit(x['seed'],x['task']).get('max_response_rows',0) for x in matrix()),
        br_decks=4*BR_N,plan_sha256=identity())
