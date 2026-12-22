"""Aggregate stage receipts for a verified, credential-free frozen evaluator.
Do not log private rows, optimizer arrays, random state, or any asset content.
A completed stage does not imply completion of later stages or formal acceptance.
"""
import json

def emit(seed,digest,stage,*,action=None,jam=None,br=None):
    if type(seed) is not int or len(digest)!=64 or any(c not in '0123456789abcdef' for c in digest):
        raise ValueError('verified frozen identity required')
    r=dict(seed=seed,policy_digest=digest,stage=stage,array_rng_match=True,
           learning_updates=0,formal_pass=False)
    if stage=='restore':
        if any(x is not None for x in (action,jam,br)):raise ValueError('restore receipt only')
    elif stage=='action':
        if action is None or jam is not None or br is not None:raise ValueError('action receipt only')
        r['contexts']={}
        for name,ctx in action['contexts'].items():
            cells=[x for row in ctx['rows'].values() for x in (row['EVs'] or {}).values()]
            r['contexts'][name]=dict(classes=sum(row['EVs'] is not None for row in ctx['rows'].values()),
              legal_actions=len(ctx['legal_actions']),cells=len(cells),precision=sum(x['proposal_precision_pass'] for x in cells))
        r['paths']=action['paths']
    elif stage=='jam':
        if jam is None or action is not None or br is not None:raise ValueError('jam receipt only')
        r['samples']=jam['samples'];r['precision_cells']=jam['precision_cells'];r['contexts']={}
        for name,part in jam['contexts'].items():
            r['contexts'][name]=dict(samples=part['samples'],precision=part['precision_cells'],
              max_halfwidth=max((row['halfwidth'] for row in part['rows'].values() if 'halfwidth' in row),default=None))
    elif stage=='br':
        if br is None or action is not None or jam is not None:raise ValueError('BR receipt only')
        for k in ('owner','n','BR_relaxed_upper','baseline_EV_lower','gain_upper','confidence'):
            r[k]=br[k]
    else:raise ValueError('unknown evaluation stage')
    print('READONLY_STAGE='+json.dumps(r,sort_keys=True,allow_nan=False),flush=True)
    return r
