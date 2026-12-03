"""Fresh paired native diagnostics; frozen archived controller, explicit resume."""
import argparse, gc, hashlib, importlib.util, json, time, resource
from types import SimpleNamespace
from pathlib import Path
import numpy as np
from gto.abstract import model
from gto.qualification import batch_release as study, support_warm_study as warm, cf_refine as cf, public_stream_batch as chance, integrated_study as old
from gto.qualification import refine_checkpoint as cp
from gto.qualification.sparse_study import samples, rb_value, Force
from gto.qualification.action_native import interval
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha,act
from gto.qualification.native_mccfr import betting
from gto.qualification.public_response import observe
from gto.qualification.variance_study import compressed
from gto.native.training import NativeGame
ROOT=study.ROOT


def restore(seed,mode):
    if mode=='previous':return warm.restore(seed)
    folder=ROOT/str(seed)/mode;receipt=json.load(open(folder/'checkpoint.json'));source=folder/'source.py'
    if sha(source)!=receipt['source_sha']:raise ValueError('archived controller SHA')
    spec=importlib.util.spec_from_file_location('frozen_release_controller',source);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module.restore(seed,mode)


def run(seed,mode,n,resume=False):
    out=ROOT/str(seed)/'final';out.mkdir(exist_ok=True);path=out/f'{mode}.json';progress=out/f'{mode}-progress.json.gz'
    if path.exists():raise FileExistsError('completed final evidence immutable')
    q,parent,identity,rng,rules,native,m=restore(seed,mode)
    if mode=='previous':p=cf.Policy(q,parent,identity)
    else:
        # Policy identity includes the immutable recipe, not final evaluation.
        p=cf.Policy(q,parent,dict(recipe=sha(ROOT/str(seed)/mode/'checkpoint.json')))
        assert p.policy_digest==json.load(open(ROOT/str(seed)/mode/'result.json'))['digest']
    pid=p.policy_digest
    actions=json.load(open(ROOT/str(seed)/'rank.json'))['selected'];names=['base','open3p5','open4p5','open8','threebet10p5','river_jam',*[f'added-{a}' for a in actions]];policies=[p,old.probes(p)[0],Force(p,11),Force(p,18),old.probes(p)[2],old.probes(p)[3],*[Force(p,a) for a in actions]];signs=[1,1,1,-1,-1,1,1]
    values=[[] for _ in names];source=sha(Path(__file__));start=time.monotonic()
    if progress.exists():
        if not resume:raise FileExistsError('partial evidence requires --resume')
        import gzip
        data=json.loads(gzip.decompress(progress.read_bytes()))
        if data['digest']!=pid or data['source_sha']!=source or data['n']!=n:raise ValueError('final resume identity')
        values=data['values']
    for j,(deck,tape) in enumerate(samples(17181701,n)):
        if j<len(values[0]):continue
        for policy,row in zip(policies,values):row.append(rb_value(policy,native,NativeGame([100,100]),deck,tape,m))
        if (j+1)%256==0:
            compressed(progress,dict(digest=pid,source_sha=source,n=n,values=values));print(json.dumps(dict(seed=seed,mode=mode,worlds=j+1,wall=time.monotonic()-start)),flush=True)
        if time.monotonic()-start>300:
            compressed(progress,dict(digest=pid,source_sha=source,n=n,values=values));raise TimeoutError('300s evaluation slice; explicit --resume, no implicit PASS')
    delta=.001/200;stats=dict(EV=interval(values[0],-50,50,delta),gains={name:interval([sign*(v-b) for v,b in zip(row,values[0])],-100,100,delta) for name,sign,row in zip(names[1:],signs,values[1:])})
    frequencies={}
    for name,prefix in [('rfi',[]),('vs_open3p5',[9]),('vs_3bet10p5',[8,23]),('vs_added',[actions[0]])]:
        b=betting(rules)
        for a in prefix:act(b,a)
        frequencies[name]={label:dict(actions=(o:=observe(b,g[0],[])).actions,probabilities=p.row(o,True)) for label,g in zip(model.CLASSES,model.classes())}
    compressed(out/f'{mode}-frequencies.json.gz',dict(digest=pid,contexts=frequencies,formal_pass=False))
    # Persist actual numeric candidate bytes, not only recipe/SHA metadata.
    # A zero-array basis makes these standalone full numeric snapshots; old
    # warm/t64 source/build receipts remain separate protected prerequisites.
    zero=None
    if mode=='batch':
        zero=SimpleNamespace(lib=q.lib,nodes=q.nodes,keys=[None if x['actor']<0 else [] for x in q.nodes],base=[0]*len(q.nodes),R=np.zeros(0),A=np.zeros(0),prior=np.zeros(0),visits=np.zeros(0,dtype=np.uint16))
        numeric=out/'batch-numeric'
        if not numeric.exists():
            cp.save(q,zero,numeric,dict(nodes=q.nodes,splits=sorted(q.splits),binary_sha256=sha(Path(q.lib._name)),sources={str(Path(__file__)):source},encoding='actual numeric full arrays, zero basis, immutable recipe hash '+sha(ROOT/str(seed)/mode/'checkpoint.json'),formal_pass=False),rng)
    # First restored state is proved by all4 recipe SHA hashes. Record a fresh
    # nextstep witness; replay() independently restores/executes it once more.
    draw=rng.getrandbits(64);new=cf.next_bank(q,chance.catalog(q.lib,draw),parent);new.step();next_hashes=study.hashes(new);del new;gc.collect()
    if zero is not None:
        del p,q;gc.collect();q,meta,rr=cp.restore(out/'batch-numeric',zero)
        assert rr.getrandbits(64)==draw
        new=cf.next_bank(q,chance.catalog(q.lib,draw),parent);new.step();assert study.hashes(new)==next_hashes;del new;gc.collect()
        atomic(out/'batch-numeric-replay.json',dict(actual_numeric_shards_restored=True,next_fresh_RNG_R_A_prior_visits_exact=True,draw=draw,bytes=sum(x.stat().st_size for x in (out/'batch-numeric').iterdir())))
    compressed(out/f'{mode}-values.json.gz',dict(digest=pid,source_sha=source,n=n,values=values))
    atomic(path,dict(seed=seed,mode=mode,digest=pid,n=n,world_seed=17181701,family=.999,events=200,statistics=stats,next_draw=draw,next_array_hashes=next_hashes,wall=time.monotonic()-start,source_sha=source,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,full_native_BR_upper=None,formal_pass=0,selection=False))


def replay(seed,mode):
    r=json.load(open(ROOT/str(seed)/'final'/f'{mode}.json'));q,parent,identity,rng,rules,native,m=restore(seed,mode);draw=rng.getrandbits(64)
    if draw!=r['next_draw']:raise ValueError('next RNG mismatch')
    n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step()
    if study.hashes(n)!=r['next_array_hashes']:raise ValueError('next R/A/prior/visits mismatch')
    atomic(ROOT/str(seed)/'final'/f'{mode}-replay.json',dict(actual_independent_restoration=True,next_fresh_RNG_and_all4_arrays_exact=True,draw=draw,source_sha=sha(Path(__file__))))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--mode',choices=['previous','batch','sequential'],required=True);p.add_argument('--n',type=int,default=4096);p.add_argument('--resume',action='store_true');p.add_argument('--replay',action='store_true');a=p.parse_args();replay(a.seed,a.mode) if a.replay else run(a.seed,a.mode,a.n,a.resume)
