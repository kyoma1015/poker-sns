"""Two-size batch vs sequential expansion of the protected warm active kernel.
Fresh development data only; recipes journal every completed update. A recipe
checkpoint is computational encoding, not original numeric-shard recovery.
"""
import argparse, gc, hashlib, json, random, resource, time, shutil
from pathlib import Path
import numpy as np
from gto.qualification import support_warm_study as previous, support_warm, cf_refine as cf, adaptive_support, public_stream_batch as chance, stream_chance as sc, stream_measure as sm
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha
from gto.qualification.sparse_study import samples, rb_value, Force
from gto.native.training import NativeGame
ROOT=Path('docs/qa/release-path-20261203')


class Frozen:
    """Existing serving policy plus the Parent table interface; no policy change."""
    def __init__(self,p):
        self.actual=p;self.native=p.native;self.rules=p.rules;self.stats=p.stats
        self.policy_digest=p.policy_digest;self.fallback=p.base.fallback
        self.pi=p.base.pi;self.lookup=p.base.lookup;self.backoff=p.base.backoff
    @property
    def q(self):return self.actual.base.q
    @q.setter
    def q(self,value):self.actual.base.q=value
    def row(self,o,average=False):return self.actual.row(o,True)


def expand(q,parent,identity,rules,actions):
    frozen=cf.Parent(Frozen(cf.Policy(q,parent,identity)))
    ns,receipt=adaptive_support.expand(rules,q.nodes[0]['native_actions'],
        [dict(action=a,CF_residual=len(actions)-j) for j,a in enumerate(actions)],max_new=len(actions),max_nodes=6500,downstream=(23,))
    if receipt['accepted']!=actions:raise ValueError('predeclared support exceeds node budget')
    n,teacher=support_warm.expand(q,ns,frozen);teacher.old.slim()
    return n,teacher,receipt


def hashes(q):return {f:hashlib.sha256(getattr(q,f).tobytes()).hexdigest() for f in ('R','A','prior','visits')}


def rank(seed):
    out=ROOT/str(seed);out.mkdir(parents=True,exist_ok=True)
    if (out/'rank.json').exists():raise FileExistsError('immutable development ranking')
    q,parent,identity,rng,rules,native,m=previous.restore(seed);p=cf.Policy(q,parent,identity)
    from gto.qualification.native_mccfr import betting
    from gto.qualification.policy import legal
    offered=legal(betting(rules));missing=sorted(set(offered)-set(q.nodes[0]['native_actions']));worlds=samples(17181201,128);game=NativeGame([100,100]);base=[rb_value(p,native,game,d,t,m) for d,t in worlds];rows=[]
    for a in missing:
        gain=np.mean([rb_value(Force(p,a),native,game,d,t,m)-v for (d,t),v in zip(worlds,base)])
        rows.append(dict(action=a,gain_proxy=float(gain)))
    selected=[x['action'] for x in sorted(rows,key=lambda x:(-x['gain_proxy'],x['action']))[:2]]
    atomic(out/'rank.json',dict(seed=seed,n=128,world_seed=17181201,rows=rows,selected=selected,selection_only=True,not_error_bound=True,parent_digest=p.policy_digest))


def restore(seed,mode):
    folder=ROOT/str(seed)/mode;r=json.load(open(folder/'checkpoint.json'))
    if r['source_sha']!=sha(Path(__file__)):raise ValueError('recipe source changed')
    q,parent,identity,rng,rules,native,m=previous.restore(seed)
    if sha(Path(q.lib._name))!=r['build_sha']:raise ValueError('recipe build changed')
    for e in r['events']:
        if 'add' in e:q,parent,_=expand(q,parent,identity,rules,e['add'])
        else:
            n=cf.next_bank(q,chance.catalog(q.lib,e['draw']),parent);n.step();q=n;del n;gc.collect()
    if hashes(q)!=r['array_hashes']:raise ValueError('recipe numerical SHA mismatch')
    rng=random.Random();rng.setstate(__import__('gto.qualification.public_stream_study',fromlist=['freeze']).freeze(r['rng']))
    return q,parent,identity,rng,rules,native,m


def run(seed,mode):
    out=ROOT/str(seed)/mode
    if out.exists():raise FileExistsError('immutable study directory')
    out.mkdir(parents=True);shutil.copyfile(__file__,out/'source.py');q,parent,identity,_,rules,native,m=previous.restore(seed);actions=json.load(open(out.parent/'rank.json'))['selected'];rng=random.Random(17181301+seed)
    events=[];curve=[];CPU=0.;updates=0;start=time.monotonic();build=sha(Path(q.lib._name));source=sha(Path(__file__))
    def save():
        atomic(out/'checkpoint.json',dict(source_sha=source,build_sha=build,seed=seed,mode=mode,events=events,rng=rng.getstate(),array_hashes=hashes(q),t=q.t,S=q.S,CPU=CPU,encoding='exact deterministic computation from protected actual warm13 numeric checkpoint',numeric_shards_saved=False))
    tick=time.process_time();add=actions if mode=='batch' else actions[:1];q,parent,receipt=expand(q,parent,identity,rules,add);CPU+=time.process_time()-tick;events.append(dict(add=add,receipt=receipt));save()
    # Evaluate the SAME final union support even for sequential's initial arm.
    # Temporary expansion is evaluation preparation, excluded from training CPU.
    if mode=='sequential':initial,ip,_=expand(q,parent,identity,rules,actions[1:])
    else:initial,ip=q,parent
    snap=cf.next_bank(initial,sc.catalog(q.lib,17181401+seed),ip);initial_fine=sm.measure(snap,True);del snap,initial,ip;gc.collect()
    atomic(out/'initial-union.json',initial_fine)
    allow90=False
    for target in (45,90):
        if target==90 and not allow90:break
        while CPU<target:
            tick=time.process_time()
            if mode=='sequential' and updates==1:
                q,parent,receipt=expand(q,parent,identity,rules,actions[1:]);events.append(dict(add=actions[1:],receipt=receipt))
            draw=rng.getrandbits(64);n=cf.next_bank(q,chance.catalog(q.lib,draw),parent)
            if n.S>11000000 or resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024>7*1024**3:raise MemoryError('11M scalars/7GiB process guard')
            n.step();q=n;del n;updates+=1;events.append(dict(draw=draw));CPU+=time.process_time()-tick;gc.collect();save()
        snap=cf.next_bank(q,sc.catalog(q.lib,17181401+seed),parent);fine=sm.measure(snap,True);coarse=sm.measure(snap);del snap;gc.collect()
        curve.append(dict(CPU=CPU,updates=updates,nodes=len(q.nodes),root_support=len(q.nodes[0]['children']),cells=q.S,fine=fine,coarse=coarse));atomic(out/'curve.json',dict(rows=curve,selection_only=True));print(json.dumps(dict(seed=seed,mode=mode,**curve[-1])),flush=True)
        # Expand only after improvement in the SAME union-support game/catalog.
        p=cf.Policy(q,parent,dict(recipe=sha(out/'checkpoint.json')));gain=[]
        for d,t in samples(17181501,128):
            v=rb_value(p,native,NativeGame([100,100]),d,t,m);gain.append(rb_value(Force(p,11),native,NativeGame([100,100]),d,t,m)-v)
        allow90=initial_fine['NashConv_bb']-fine['NashConv_bb']>=.05 and float(np.mean(gain))<1
        atomic(out/'pilot.json',dict(n=128,seed=17181501,open4p5_gain_proxy=float(np.mean(gain)),allow90=allow90,selection_only=True,no_precision_claim=True))
    save();p=cf.Policy(q,parent,dict(recipe=sha(out/'checkpoint.json')))
    # Small independent catalog only after immutable checkpoint is frozen.
    final=cf.next_bank(q,sc.catalog(q.lib,17181601+seed),parent);fine=sm.measure(final,True);coarse=sm.measure(final);del final;gc.collect()
    atomic(out/'result.json',dict(seed=seed,mode=mode,curve=curve,CPU=CPU,updates=updates,wall=time.monotonic()-start,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,digest=p.policy_digest,final_fine=fine,final_coarse=coarse,final_catalog_seed=17181601+seed,root_support=q.nodes[0]['native_actions'],full_native_BR_upper=None,formal_pass=0))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--mode',choices=['rank','batch','sequential'],required=True);a=p.parse_args();rank(a.seed) if a.mode=='rank' else run(a.seed,a.mode)
