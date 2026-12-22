"""Continue the SAME active CFR+ game; gate pure learning, not setup overhead.
No old arrays reset, no new abstraction, no final-data selection. Current and
historical-average strategies are distinct frozen candidates. Every update has
an explicit computational checkpoint; this process has no auto-restart service.
"""
import argparse,gc,json,random,time,resource
from pathlib import Path
import numpy as np
from gto.qualification import batch_final,batch_release as old,cf_refine as cf,expanded_average as av,aligned_policy as aligned,public_stream_batch as chance,stream_chance as sc,stream_measure as sm,public_stream_study as serial
from gto.qualification.sparse_study import samples,rb_value,Force
from gto.qualification import integrated_study as probes
from gto.qualification.action_native import interval
from gto.qualification.policy import sha,act
from gto.qualification.native_mccfr import betting
from gto.qualification.public_response import observe
from gto.qualification.evaluate import atomic
from gto.qualification.variance_study import compressed
from gto.native.training import NativeGame
ROOT=old.ROOT


def policy(q,parent,seed,draws,mode):
    view=q if mode=='historical' else av.View(q,q.R)
    return aligned.Policy(cf.Policy(view,parent,dict(schema='same-active-response-v1',seed=seed,draws=draws,mode=mode,source=sha(Path(__file__)),parent_recipe=sha(ROOT/str(seed)/'batch'/'checkpoint.json'))))


def restore(seed,which='best'):
    state=json.load(open(ROOT/str(seed)/'warm-response'/'checkpoint.json'))
    if state['source_sha']!=sha(Path(__file__)):raise ValueError('warm response source')
    point=state[which];q,parent,identity,rng,rules,native,m=batch_final.restore(seed,'batch')
    if sha(Path(q.lib._name))!=state['build_sha']:raise ValueError('warm response build')
    for draw in point['draws']:
        n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();q=n;del n;gc.collect()
    if old.hashes(q)!=point['array_hashes']:raise ValueError('checkpoint all4 numerical hashes')
    rng=random.Random();rng.setstate(serial.freeze(point['rng']));return q,parent,rng,rules,native,m,state


def evaluate(q,parent,seed,draws,native,m):
    snap=cf.next_bank(q,sc.catalog(q.lib,17182601+seed),parent);metrics={}
    for mode,view in [('historical',snap),('current',av.View(snap,snap.R))]:metrics[mode]=sm.measure(view,True)
    del snap;gc.collect();rows=[]
    for mode in ('historical','current'):
        p=policy(q,parent,seed,draws,mode);pp=probes.probes(p);policies=[p,pp[0],Force(p,11),pp[1],pp[2],pp[3]];values=[[] for _ in policies]
        for deck,tape in samples(17183101,256):
            for provider,row in zip(policies,values):row.append(rb_value(provider,native,NativeGame([100,100]),deck,tape,m))
        gains=[float(np.mean(sign*(np.array(v)-values[0]))) for sign,v in zip((1,1,1,-1,-1),values[1:])];maximum=max(0,*gains)
        rows.append(dict(mode=mode,fine=metrics[mode],pilot_gains=gains,pilot_max=maximum,score=metrics[mode]['NashConv_bb']+maximum,digest=p.policy_digest))
    return rows


def train(seed,resume=False):
    out=ROOT/str(seed)/'warm-response';source=sha(Path(__file__))
    if out.exists() and not resume:raise FileExistsError('explicit --resume required')
    if resume:
        q,parent,rng,rules,native,m,state=restore(seed,'last');CPU=state['pure_learning_CPU'];draws=list(state['last']['draws']);curve=json.load(open(out/'curve.json'))['rows'];best=state['best'];initial=state['initial']
    else:
        out.mkdir();q,parent,identity,_,rules,native,m=batch_final.restore(seed,'batch');rng=random.Random(17183201+seed);CPU=0.;draws=[];rows=evaluate(q,parent,seed,draws,native,m);selected=min(rows,key=lambda x:x['score']);best=dict(draws=[],rng=rng.getstate(),array_hashes=old.hashes(q),mode=selected['mode'],score=selected['score'],pilot_max=selected['pilot_max']);initial=dict(best);curve=[dict(target=0,CPU=0.,updates=0,metrics=rows)]
    def save():
        atomic(out/'checkpoint.json',dict(source_sha=source,build_sha=sha(Path(q.lib._name)),parent_recipe_sha=sha(ROOT/str(seed)/'batch'/'checkpoint.json'),pure_learning_CPU=CPU,last=dict(draws=draws,rng=rng.getstate(),array_hashes=old.hashes(q)),best=best,initial=initial,numeric_shards_saved=False,encoding='exact deterministic computation from protected numeric parent + immutable expansion/draw recipes',formal_pass=False));atomic(out/'curve.json',dict(rows=curve,selection_only=True))
    save();allow=initial['pilot_max']<2
    for target in (30,90):
        earlier=next((r for r in curve if r['target']==target),None)
        if earlier:
            allow=earlier.get('allow_next',False);continue
        if not allow:break
        before=best['score']
        while CPU<target:
            tick=time.process_time();rstate=rng.getstate();draw=rng.getrandbits(64)
            try:
                n=cf.next_bank(q,chance.catalog(q.lib,draw),parent)
                if n.S>11000000:raise MemoryError('11M scalar cap')
                n.step()
            except Exception:rng.setstate(rstate);raise
            q=n;del n;draws.append(draw);CPU+=time.process_time()-tick;gc.collect();save()
        rows=evaluate(q,parent,seed,draws,native,m);selected=min(rows,key=lambda x:x['score'])
        if selected['score']<best['score'] and selected['pilot_max']<2:best=dict(draws=list(draws),rng=rng.getstate(),array_hashes=old.hashes(q),mode=selected['mode'],score=selected['score'],pilot_max=selected['pilot_max'])
        allow=before-best['score']>=.05 and selected['pilot_max']<2
        curve.append(dict(target=target,CPU=CPU,updates=len(draws),metrics=rows,allow_next=allow));save();print(json.dumps(dict(seed=seed,CPU=CPU,updates=len(draws),best_updates=len(best['draws']),best_mode=best['mode'],best_score=best['score'],allow_next=allow)),flush=True)
    atomic(out/'training.json',dict(seed=seed,source_sha=source,curve=curve,best_updates=len(best['draws']),last_updates=len(draws),pure_learning_CPU=CPU,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,full_native_BR_upper=None,formal_pass=0))


def final(seed,point):
    out=ROOT/str(seed)/'warm-response';path=out/f'{point}-final.json'
    if path.exists():raise FileExistsError('final evidence immutable')
    q,parent,rng,rules,native,m,state=restore(seed,point);r=state[point];p=policy(q,parent,seed,r['draws'],r['mode']);snap=cf.next_bank(q,sc.catalog(q.lib,17183301+seed),parent);finite=sm.measure(snap if r['mode']=='historical' else av.View(snap,snap.R),True);del snap;gc.collect();pp=probes.probes(p);policies=[p,pp[0],Force(p,11),pp[1],pp[2],pp[3],pp[4],Force(p,100),Force(p,101)];names=['open3p5','open4p5','open8','threebet10p5','river_jam','river_nuts','open49','open49p5'];signs=[1,1,1,-1,-1,-1,1,1];values=[[] for _ in policies];start=time.monotonic()
    for j,(deck,tape) in enumerate(samples(17183401,4096)):
        for provider,row in zip(policies,values):row.append(rb_value(provider,native,NativeGame([100,100]),deck,tape,m))
        if (j+1)%512==0:compressed(out/f'{point}-native-progress.json.gz',dict(digest=p.policy_digest,n=4096,completed=j+1,values=values))
    delta=.001/200;freq={}
    for name,prefix in [('rfi',[]),('vs_open3p5',[9]),('vs_3bet10p5',[8,23])]:
        b=betting(rules)
        for a in prefix:act(b,a)
        from gto.abstract import model
        freq[name]={label:dict(actions=(o:=observe(b,g[0],[])).actions,frequency=p.row(o,True)) for label,g in zip(model.CLASSES,model.classes())}
    compressed(out/f'{point}-frequencies.json.gz',dict(digest=p.policy_digest,contexts=freq))
    compressed(out/f'{point}-values.json.gz',dict(digest=p.policy_digest,n=4096,seed=17183401,values=values))
    draw=rng.getrandbits(64);n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();witness=dict(draw=draw,array_hashes=old.hashes(n));del n;gc.collect()
    atomic(path,dict(seed=seed,point=point,mode=r['mode'],updates=len(r['draws']),digest=p.policy_digest,finite=finite,EV=interval(values[0],-50,50,delta),gains={name:interval([s*(a-b) for a,b in zip(v,values[0])],-100,100,delta) for name,s,v in zip(names,signs,values[1:])},next_step=witness,seconds=time.monotonic()-start,n=4096,native_seed=17183401,family=.999,events=200,full_native_BR_upper=None,formal_pass=0,selection=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--resume',action='store_true');p.add_argument('--final',choices=['initial','best']);a=p.parse_args();final(a.seed,a.final) if a.final else train(a.seed,a.resume)
