"""Read-only nine-seat continuation readiness, NOT convergence certification."""
import math
from gto.qualification.compact_native_replay import (
    ARCHIVES,PARENT_ARCHIVES,PARENT_ROOT,decode_archive,load_archive,digest,payload)

def normalized(values):
    if not values or any(not math.isfinite(x) or x<0 for x in values):
        raise ValueError('finite nonnegative optimizer row required')
    z=math.fsum(values)
    return [x/z for x in values] if z else [1/len(values)]*len(values)

def compare(parent,current):
    before=digest(payload(current));common=set(parent['actions'])&set(current['actions'])
    if not common or not set(parent['actions'])<=set(current['actions']):
        raise ValueError('protected parent row coverage missing')
    movement=[];regret=[]
    for k in common:
        if parent['actions'][k]!=current['actions'][k]:raise ValueError('action identity drift')
        a=normalized(parent['A'][k]);b=normalized(current['A'][k])
        movement.append(math.fsum(abs(x-y) for x,y in zip(a,b))/2)
    for k in current['actions']:
        a=normalized(current['A'][k]);r=normalized(current['R'][k])
        regret.append(math.fsum(abs(x-y) for x,y in zip(a,r))/2)
    if digest(payload(current))!=before:raise ValueError('read-only diagnostics mutated state')
    return dict(parent_rows=len(parent['actions']),current_rows=len(current['actions']),common_rows=len(common),
        new_rows=len(current['actions'])-len(common),iteration=current['t'],
        average_strategy_TV_mean=math.fsum(movement)/len(movement),average_strategy_TV_max=max(movement),
        average_vs_current_regret_policy_TV_mean=math.fsum(regret)/len(regret),
        state_unchanged=True,learning_updates=0,convergence_verified=False,formal_pass=False)

def report_all():
    out=[]
    for seed,mode in ARCHIVES:
        size,blob=PARENT_ARCHIVES[seed]
        path=PARENT_ROOT/f'9max-{seed}-iid.json.gz'
        with path.open('rb') as f:raw=f.read(size+1)
        parent=decode_archive(raw,size=size,blob_sha=blob)
        current=load_archive(seed,mode)
        if current['identity']['config']!=parent['identity']['config']:
            raise ValueError('game identity changed')
        out.append(dict(seed=seed,mode=mode,**compare(parent,current)))
    return out
