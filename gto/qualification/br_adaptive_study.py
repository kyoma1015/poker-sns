"""Predeclared BR/reset/support pilot. Fresh development and final seeds only."""
import argparse,gc,json,time,random,resource,hashlib
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from gto.qualification import cf_refine_study as old,cf_refine as cf,br_refine as br,br_support as support,stream_chance as sc,public_stream_batch as chance,stream_measure as sm,adaptive_support as adaptive,refine_checkpoint as cp
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha
ROOT=Path('docs/qa/br-adaptive-20261128')

def rank(seed):
 (ROOT/str(seed)).mkdir(parents=True,exist_ok=True)
 q,parent,meta,rules,native,m=old.make(seed);snapshot=cf.next_bank(q,sc.catalog(q.lib,17170101+seed),parent);tick=time.process_time();scores=br.scores(snapshot);rows=scores[:8]
 atomic(ROOT/str(seed)/'ranking.json',dict(rows=rows,total_candidates=len(scores),CPU=time.process_time()-tick,selection_only=True,catalog=17170101+seed,source_sha=sha(Path(br.__file__))));print(seed,'ranked',len(scores),flush=True)

def run(seed,mode):
 out=ROOT/str(seed)/mode
 if out.exists():raise FileExistsError('immutable experiment')
 out.mkdir(parents=True);q,parent,meta,rules,native,m=old.make(seed);selected=[(r['node'],r['coarse']) for r in json.load(open(out.parent/'ranking.json'))['rows']]
 baseline=SimpleNamespace(**{k:getattr(q,k) for k in ('lib','nodes','base','keys','S','R','A','prior','visits')});init=time.process_time()
 if mode=='refined':q=cf.change(q,selected,parent)
 elif mode=='reset':q=br.reset_only(q,selected,parent)
 elif mode=='control':q=cf.change(q,[],parent)
 elif mode=='support':
  # Fresh native development gains, measured once before support selection.
  ranks=json.load(open(out.parent/'size-selection.json'))['residuals'];ns,receipt=adaptive.expand(rules,q.nodes[0]['native_actions'],ranks,max_new=1,max_nodes=6000,downstream=(23,));atomic(out/'support.json',receipt)
  q,parent=support.expand(q,ns,parent)
 else:raise ValueError(mode)
 reset_rows=getattr(q,'reset_rows',0)
 if mode=='support':baseline=SimpleNamespace(**{k:getattr(q,k) for k in ('lib','nodes','base','keys','S','R','A','prior','visits')})
 setup=time.process_time()-init;parent.old.slim() if mode=='support' else parent.slim();rng=random.Random(17170201+seed);curve=[];CPU=0;draws=[]
 # Four equal-update chance prefixes; quality gates decide any expansion later.
 for stage,count in (('updates',0),('updates',2),('updates',4),('CPU',45)):
  while (len(draws)<count if stage=='updates' else CPU<count):
   tick=time.process_time();draw=rng.getrandbits(64);new=cf.next_bank(q,chance.catalog(q.lib,draw),parent)
   if new.S>10000000:raise MemoryError('10M scalar cap')
   new.step();CPU+=time.process_time()-tick;q=new;del new;draws.append(draw);gc.collect()
  tick=time.process_time();snap=cf.next_bank(q,sc.catalog(q.lib,17170101+seed),parent);fine=sm.measure(snap,True);coarse=sm.measure(snap);del snap;gc.collect();curve.append(dict(stage=stage,updates=len(draws),t=q.t,CPU=CPU,fine=fine,coarse=coarse,cells=q.S));atomic(out/'curve.json',dict(rows=curve));print(json.dumps(dict(seed=seed,mode=mode,stage=stage,updates=len(draws),CPU=CPU,NC=fine['NashConv_bb'])),flush=True)
 identity=dict(seed=seed,mode=mode,nodes=q.nodes,splits=sorted(q.splits),parent_checkpoint=f'docs/qa/public-stream-final-20261127/{seed}/t64',binary_sha256=sha(Path(q.lib._name)),sources={str(p):sha(p) for p in (Path(__file__),Path(br.__file__),Path(support.__file__),Path(cf.__file__),Path(cp.__file__))},formal_pass=False)
 # Persist only refined candidates; controls have exact draw recipes/hashes.
 if mode in ('refined','support'):cp.save(q,baseline,out/'last',identity,rng)
 hashes={f:hashlib.sha256(getattr(q,f).tobytes()).hexdigest() for f in ('R','A','prior','visits')}
 atomic(out/'result.json',dict(seed=seed,mode=mode,curve=curve,draw_seeds=draws,setup_CPU=setup,training_CPU=CPU,reset_rows=reset_rows,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,array_hashes=hashes,source_sha=sha(Path(__file__)),checkpoint_saved=mode in ('refined','support'),full_native_BR_upper=None,formal_pass=0))
 if mode in ('refined','support'):
  draw=rng.getrandbits(64);n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();h=[hashlib.sha256(getattr(n,f).tobytes()).hexdigest() for f in ('R','A','visits')];del n,q;gc.collect();q,_,rr=cp.restore(out/'last',baseline);assert rr.getrandbits(64)==draw;n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();assert h==[hashlib.sha256(getattr(n,f).tobytes()).hexdigest() for f in ('R','A','visits')];atomic(out/'replay.json',dict(next_draw_R_A_visits_exact=True,hashes=h))


def restore(seed,mode):
 """Rebuild exact immutable delta basis; return live policy and RNG."""
 original,parent,meta,rules,native,m=old.make(seed)
 if mode=='support':
  import subprocess
  folder=ROOT/str(seed)/mode/'last';receipt=json.load(open(folder/'receipt.json'));blob=folder/'identity.json.zst'
  if sha(blob)!=receipt['identity_sha256']:raise ValueError('identity SHA')
  layout=json.loads(subprocess.check_output(['zstd','-q','-d','-c',str(blob)]))
  basis,parent=support.expand(original,layout['nodes'],parent)
 else:basis=original
 baseline=SimpleNamespace(**{k:getattr(basis,k) for k in ('lib','nodes','base','keys','S','R','A','prior','visits')})
 q,identity,rng=cp.restore(ROOT/str(seed)/mode/'last',baseline)
 parent.old.slim() if mode=='support' else parent.slim()
 return q,parent,identity,rng,rules,native,m

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--mode',choices=['rank','control','reset','refined','support'],required=True);a=p.parse_args();rank(a.seed) if a.mode=='rank' else run(a.seed,a.mode)
