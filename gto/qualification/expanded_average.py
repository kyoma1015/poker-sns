"""New-game linear average, preserving ALL inherited R/A optimizer arrays.

Capture the existing kernel's raw own-reach average BEFORE global-t scaling.
Training regret, historical average and chance/RNG are unchanged. A separate
local-t accumulator is the average of strategies actually played in the expanded
game, rather than treating old-game average mass as new-action observations.
"""
from types import SimpleNamespace
import numpy as np
from gto.qualification import cf_refine as cf, refine_checkpoint as cp


def step(q,parent,blocks,fresh,local_t):
    if type(local_t) is not int or local_t<1:raise ValueError('positive new-game time')
    n=cf.next_bank(q,blocks,parent)
    if fresh is None:average=np.zeros(n.S)
    else:
        basis=SimpleNamespace(nodes=q.nodes,keys=q.keys,base=q.base,A=fresh)
        average=cp.aligned(n,basis,'A')
    original=n.evaluate_owner
    def capture(pi,owner):
        value=original(pi,owner)
        for st,t,count,k in n.rows:
            if n.nodes[k]['actor']==owner:
                average[st:st+t*count]+=local_t*n.avg[st:st+t*count]
        return value
    n.evaluate_owner=capture
    try:n.step()
    finally:del n.evaluate_owner
    return n,average


class View:
    def __init__(self,q,average):
        if average.shape!=(q.S,) or np.any(average<0) or not np.all(np.isfinite(average)):raise ValueError('finite local average')
        self.original=q;self.A=average
    def __getattr__(self,name):return getattr(self.original,name)
    def policy(self,average=True):
        # Reuse the exact existing normalization/prior implementation.
        return self.original.policy.__func__(self,average)


def reconstruct(seed):
    """Recompute the expanded game trajectory; compare all inherited arrays."""
    import importlib.util,json
    from gto.qualification import batch_release as study, support_warm_study as warm, public_stream_batch as chance
    from gto.qualification.policy import sha
    folder=study.ROOT/str(seed)/'batch';r=json.load(open(folder/'checkpoint.json'));source=folder/'source.py'
    if sha(source)!=r['source_sha']:raise ValueError('frozen expansion controller')
    spec=importlib.util.spec_from_file_location('frozen_average_basis',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    q,parent,identity,_,rules,native,m=warm.restore(seed);average=None;t=0
    for event in r['events']:
        if 'add' in event:
            if t:raise ValueError('one declared expanded game required')
            q,parent,_=module.expand(q,parent,identity,rules,event['add'])
        else:t+=1;q,average=step(q,parent,chance.catalog(q.lib,event['draw']),average,t)
    if study.hashes(q)!=r['array_hashes']:raise ValueError('average observer changed historical R/A trajectory')
    return q,parent,average,t,rules,native,m


def measure(q,parent,average,seed):
    import gc
    from gto.qualification import stream_chance as sc, stream_measure as sm
    snap=cf.next_bank(q,sc.catalog(q.lib,seed),parent)
    a=cp.aligned(snap,SimpleNamespace(nodes=q.nodes,keys=q.keys,base=q.base,A=average),'A')
    result={name:dict(coarse=sm.measure(view),fine=sm.measure(view,True)) for name,view in [('historical',snap),('new_game',View(snap,a)),('current',View(snap,snap.R))]}
    del snap;gc.collect();return result


def restore(seed):
    import json,hashlib,random
    from pathlib import Path
    from gto.qualification import batch_release as study,public_stream_batch as chance,public_stream_study as serial
    from gto.qualification.policy import sha
    r=json.load(open(study.ROOT/str(seed)/'new-game-average'/'checkpoint.json'))
    if r['source_sha']!=sha(Path(__file__)):raise ValueError('local-average source')
    q,parent,average,t,rules,native,m=reconstruct(seed)
    if sha(Path(q.lib._name))!=r['build_sha']:raise ValueError('local-average build')
    for draw in r['additional_draws']:t+=1;q,average=step(q,parent,chance.catalog(q.lib,draw),average,t)
    if study.hashes(q)!=r['array_hashes'] or hashlib.sha256(average.tobytes()).hexdigest()!=r['fresh_average_sha'] or t!=r['local_t']:raise ValueError('all5 numerical recipe hashes')
    rng=random.Random();rng.setstate(serial.freeze(r['rng']));return q,parent,average,t,rng,rules,native,m


def native_measure(q,parent,average,rules,native,m,seed,out):
    from gto.qualification.sparse_study import samples,rb_value,Force
    from gto.qualification import integrated_study as probes,br_adaptive_final as audit
    from gto.qualification.action_native import interval
    from gto.qualification.evaluate import atomic
    from gto.qualification.variance_study import compressed
    from gto.qualification.policy import sha
    from gto.native.training import NativeGame
    rows=[];reports=[];names=['base','open3p5','open4p5','open8','threebet10p5','river_jam','river_nuts','open49','open49p5'];signs=[1,1,1,-1,-1,-1,1,1];delta=.001/200
    for name,view in [('historical',q),('new_game',View(q,average))]:
        p=cf.Policy(view,parent,dict(average_mode=name,source=sha(__import__('pathlib').Path(__file__)),checkpoint_sha=sha(out/'checkpoint.json')));base=audit.Observe(p)
        pp=probes.probes(p);policies=[base,pp[0],Force(p,11),pp[1],pp[2],pp[3],pp[4],Force(p,100),Force(p,101)];v=[[] for _ in policies]
        for deck,tape in samples(17182801,4096):
            for policy,row in zip(policies,v):row.append(rb_value(policy,native,NativeGame([100,100]),deck,tape,m))
        rows.append(v);reports.append(dict(mode=name,digest=p.policy_digest,EV=interval(v[0],-50,50,delta),gains={k:interval([s*(a-b) for a,b in zip(x,v[0])],-100,100,delta) for k,s,x in zip(names[1:],signs,v[1:])},baseline_coverage=base.counts))
        atomic(out/f'{name}-native.json',reports[-1])
    paired=dict(EV=interval([a-b for a,b in zip(rows[1][0],rows[0][0])],-100,100,delta),gains={k:interval([s*((a-b)-(c-d)) for a,b,c,d in zip(x,rows[1][0],y,rows[0][0])],-200,200,delta) for k,s,x,y in zip(names[1:],signs,rows[1][1:],rows[0][1:])})
    compressed(out/'native-values.json.gz',dict(seed=17182801,n=4096,values=rows,digests=[r['digest'] for r in reports]))
    atomic(out/'native.json',dict(reports=reports,paired=paired,n=4096,world_seed=17182801,family=.999,events=200,full_native_BR_upper=None,formal_pass=0,selection=False))


def run(seed):
    import gc,json,random,time,hashlib,resource
    from pathlib import Path
    from gto.qualification import batch_release as study, public_stream_batch as chance
    from gto.qualification.evaluate import atomic
    from gto.qualification.policy import sha
    out=study.ROOT/str(seed)/'new-game-average'
    if out.exists():raise FileExistsError('immutable average ablation')
    out.mkdir();q,parent,average,t,rules,native,m=reconstruct(seed);source=sha(Path(__file__));curve=[];draws=[];CPU=0.;rng=random.Random(17182501+seed)
    def snapshot():
        return dict(parent_recipe_sha=sha(study.ROOT/str(seed)/'batch'/'checkpoint.json'),source_sha=source,build_sha=sha(Path(q.lib._name)),additional_draws=draws,local_t=t,rng=rng.getstate(),array_hashes=study.hashes(q),fresh_average_sha=hashlib.sha256(average.tobytes()).hexdigest(),CPU=CPU,numeric_encoding='deterministic replay, original warm13 numeric CP retained; no fresh numeric shards',formal_pass=False)
    initial=measure(q,parent,average,17182601+seed);atomic(out/'ablation.json',dict(measure=initial,history_R_A_all4_SHA_preserved=True,scope='same learned R trajectory, same final15-action game/catalog',selection_only=True))
    allow=initial['historical']['fine']['NashConv_bb']-initial['new_game']['fine']['NashConv_bb']>=.1
    last=initial['new_game']['fine']['NashConv_bb']
    for target in ((45,90) if allow else ()):
        while CPU<target:
            tick=time.process_time();draw=rng.getrandbits(64);q,average=step(q,parent,chance.catalog(q.lib,draw),average,t+1);t+=1;draws.append(draw);CPU+=time.process_time()-tick;gc.collect();atomic(out/'checkpoint.json',snapshot())
        measured=measure(q,parent,average,17182601+seed);curve.append(dict(CPU=CPU,local_t=t,measure=measured));atomic(out/'curve.json',dict(rows=curve,selection_only=True))
        current=measured['new_game']['fine']['NashConv_bb']
        if current>=last-.05:break
        last=current
    atomic(out/'checkpoint.json',snapshot())
    final=measure(q,parent,average,17182701+seed)
    native_measure(q,parent,average,rules,native,m,seed,out)
    draw=rng.getrandbits(64);n,a=step(q,parent,chance.catalog(q.lib,draw),average,t+1)
    witness=dict(next_draw=draw,array_hashes=study.hashes(n),fresh_average_sha=hashlib.sha256(a.tobytes()).hexdigest());del n,a;gc.collect()
    atomic(out/'result.json',dict(seed=seed,allow_training=allow,additional_CPU=CPU,additional_updates=len(draws),local_t=t,curve=curve,final=final,final_catalog_seed=17182701+seed,next_step=witness,selection=False,source_sha=source,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,full_native_BR_upper=None,formal_pass=0))


def replay(seed):
    import hashlib,json
    from gto.qualification import batch_release as study,public_stream_batch as chance
    from gto.qualification.evaluate import atomic
    out=study.ROOT/str(seed)/'new-game-average';r=json.load(open(out/'result.json'))['next_step'];q,parent,average,t,rng,*_=restore(seed);draw=rng.getrandbits(64);assert draw==r['next_draw'];n,a=step(q,parent,chance.catalog(q.lib,draw),average,t+1)
    assert study.hashes(n)==r['array_hashes'] and hashlib.sha256(a.tobytes()).hexdigest()==r['fresh_average_sha']
    atomic(out/'replay.json',dict(actual_computational_checkpoint_restore=True,all5_arrays_next_step_and_RNG_exact=True,numeric_shards_saved=False))


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--replay',action='store_true');a=p.parse_args();replay(a.seed) if a.replay else run(a.seed)
