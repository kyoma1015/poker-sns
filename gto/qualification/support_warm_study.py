"""Warm shared-row correction for the SAME adaptive expanded public game."""
import argparse,json,time,gc,random,hashlib,resource,subprocess
from pathlib import Path
from types import SimpleNamespace
from gto.qualification import cf_refine_study as old,cf_refine as cf,support_warm as warm,br_support,adaptive_support,br_adaptive_study as main,public_stream_batch as chance,stream_chance as sc,stream_measure as sm,refine_checkpoint as cp
from gto.qualification.sparse_study import samples,rb_value,Force
from gto.native.training import NativeGame
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha
ROOT=main.ROOT

def basis(seed,nodes=None):
 original,parent,meta,rules,native,m=old.make(seed)
 if nodes is None:nodes,receipt=adaptive_support.expand(rules,original.nodes[0]['native_actions'],json.load(open(ROOT/str(seed)/'size-selection.json'))['residuals'],max_new=1,max_nodes=6000,downstream=(23,))
 q,teacher=warm.expand(original,nodes,parent);teacher.old.slim();return q,teacher,rules,native,m

def run(seed):
 out=ROOT/str(seed)/'warm'
 if out.exists():raise FileExistsError('preserve warm experiment')
 out.mkdir();q,parent,rules,native,m=basis(seed);base=SimpleNamespace(**{k:getattr(q,k) for k in ('lib','nodes','base','keys','S','R','A','prior','visits')});rng=random.Random(17170201+seed);CPU=0;draws=[];curve=[];pilot=None;allow90=False
 for stage,target in (('updates',0),('updates',4),('CPU',45),('CPU',90)):
  if target==90 and not allow90:break
  while (len(draws)<target if stage=='updates' else CPU<target):
   tick=time.process_time();draw=rng.getrandbits(64);new=cf.next_bank(q,chance.catalog(q.lib,draw),parent)
   if new.S>10000000:raise MemoryError('10M scalar cap')
   new.step();CPU+=time.process_time()-tick;q=new;del new;draws.append(draw);gc.collect()
  snap=cf.next_bank(q,sc.catalog(q.lib,17170101+seed),parent);fine=sm.measure(snap,True);coarse=sm.measure(snap);del snap;gc.collect();curve.append(dict(stage=stage,updates=len(draws),CPU=CPU,fine=fine,coarse=coarse,cells=q.S));print(json.dumps(dict(seed=seed,mode='warm',updates=len(draws),CPU=CPU,NC=fine['NashConv_bb'])),flush=True);atomic(out/'curve.json',dict(rows=curve))
  if stage=='CPU' and target==45:
   p=cf.Policy(q,parent,dict(stage='development-only'));oldp=parent.old.p;diff={'EV':[],'river_jam_gain_delta':[],'open8_gain_delta':[]}
   for deck,tape in samples(17170271,256):
    b=rb_value(oldp,native,NativeGame([100,100]),deck,tape,m);v=rb_value(p,native,NativeGame([100,100]),deck,tape,m);diff['EV'].append(v-b)
    for key,kind,sign in [('river_jam_gain_delta','riverjam',-1),('open8_gain_delta','open8',1)]:
     if kind=='riverjam':
      from gto.qualification.integrated_study import probes
      a=probes(p)[3];c=probes(oldp)[3]
     else:a=Force(p,18);c=Force(oldp,18)
     diff[key].append(sign*((rb_value(a,native,NativeGame([100,100]),deck,tape,m)-v)-(rb_value(c,native,NativeGame([100,100]),deck,tape,m)-b)))
   pilot={k:sum(v)/len(v) for k,v in diff.items()};cold=json.load(open(ROOT/str(seed)/'support'/'result.json'));allow90=cold['curve'][-1]['fine']['NashConv_bb']-fine['NashConv_bb']>=.1 and max(pilot['river_jam_gain_delta'],pilot['open8_gain_delta'])<=1
   atomic(out/'development-gate.json',dict(n=256,seed=17170271,paired_means=pilot,allow90=allow90,selection_only=True,no_precision_or_quality_claim=True));del p;gc.collect()
 identity=dict(seed=seed,mode='warm',nodes=q.nodes,splits=sorted(q.splits),parent_checkpoint=f'docs/qa/public-stream-final-20261127/{seed}/t64',binary_sha256=sha(Path(q.lib._name)),sources={str(p):sha(p) for p in (Path(__file__),Path(warm.__file__),Path(br_support.__file__),Path(cf.__file__),Path(cp.__file__))},delta_basis='support_warm.basis from immutable parent',warm_scope='common-action R/A copied; new action/row history zero; NEW GAME warm init not new-action past regret',formal_pass=False)
 cp.save(q,base,out/'last',identity,rng);atomic(out/'result.json',dict(seed=seed,mode='warm',curve=curve,draw_seeds=draws,training_CPU=CPU,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,array_hashes={f:hashlib.sha256(getattr(q,f).tobytes()).hexdigest() for f in ('R','A','prior','visits')},allow90=allow90,full_native_BR_upper=None,formal_pass=0))
 draw=rng.getrandbits(64);n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();h=[hashlib.sha256(getattr(n,f).tobytes()).hexdigest() for f in ('R','A','visits')];del n,q;gc.collect();q,_,rr=cp.restore(out/'last',base);assert rr.getrandbits(64)==draw;n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();assert h==[hashlib.sha256(getattr(n,f).tobytes()).hexdigest() for f in ('R','A','visits')];atomic(out/'replay.json',dict(next_draw_R_A_visits_exact=True,hashes=h))

def restore(seed):
 folder=ROOT/str(seed)/'warm'/'last';receipt=json.load(open(folder/'receipt.json'));blob=folder/'identity.json.zst'
 if sha(blob)!=receipt['identity_sha256']:raise ValueError('identity SHA')
 meta=json.loads(subprocess.check_output(['zstd','-q','-d','-c',str(blob)]));base,parent,rules,native,m=basis(seed,meta['nodes']);q,identity,rng=cp.restore(folder,base);return q,parent,identity,rng,rules,native,m

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);a=p.parse_args();run(a.seed)
