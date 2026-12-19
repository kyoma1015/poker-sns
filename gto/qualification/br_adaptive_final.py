"""Independent final diagnostic; never selects candidate or updates optimizer."""
import argparse,gc,json,time,random,itertools,hashlib,resource,subprocess
from pathlib import Path
import numpy as np
from gto.abstract import model
from gto.qualification import br_adaptive_study as study,cf_refine_study as previous,cf_refine as cf,br_refine as br,br_support,refine_checkpoint as cp,stream_chance as sc,public_stream_batch as chance,stream_measure as sm,integrated_study as old,integrated_precision as precision,range_ev,terminal_call,support_warm_study,native_tree_bound,fullstreet_solver as fs
from gto.qualification.sparse_study import samples,rb_value,Force
from gto.qualification.action_native import interval
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha,act
from gto.qualification.native_mccfr import betting
from gto.qualification.public_response import observe
from gto.qualification.variance_study import compressed
from gto.native.training import NativeGame
ROOT=study.ROOT

def replay(seed,mode):
 if mode=='warm':
  q,parent,identity,rng,rules,native,m=support_warm_study.restore(seed);return match(seed,mode,q,parent,identity,rules,native,m)
 if mode in ('refined','support'):
  q,parent,identity,rules,native,m=recipe(seed,mode);return match(seed,mode,q,parent,identity,rules,native,m)
 original,parent,meta,rules,native,m=previous.make(seed)
 if mode=='previous':q,identity,_=cp.restore(Path(f'docs/qa/cf-refinement-20261128/{seed}/refined/last'),original);parent.slim();p=cf.Policy(q,parent,identity);expected=json.load(open(f'docs/qa/cf-refinement-20261128/{seed}/independent-final/result.json'))['reports'][2]['digest'];assert p.policy_digest==expected;return q,parent,identity,rules,native,m

 selected=[(r['node'],r['coarse']) for r in json.load(open(ROOT/str(seed)/'ranking.json'))['rows']]
 q=br.reset_only(original,selected,parent) if mode=='reset' else cf.change(original,[],parent);parent.slim();del original;gc.collect();result=json.load(open(ROOT/str(seed)/mode/'result.json'))
 for draw in result['draw_seeds']:
  new=cf.next_bank(q,chance.catalog(q.lib,draw),parent);new.step();q=new;del new;gc.collect()
 for f,h in result['array_hashes'].items():assert hashlib.sha256(getattr(q,f).tobytes()).hexdigest()==h
 identity=dict(seed=seed,mode=mode,recipe_array_hashes=result['array_hashes'],recipe_source_sha=result['source_sha'],formal_pass=False)
 return match(seed,mode,q,parent,identity,rules,native,m)

def recipe(seed,mode):
 """Lossless computational CP encoding; test WITHOUT reading numeric shards.
 Raw failed-candidate shards remain local. Git keeps source/identity/SHA/draw
 recipe; warm candidates retain actual XOR shards as well.
 """
 tick=time.process_time();wall=time.monotonic();folder=ROOT/str(seed)/mode;result=json.load(open(folder/'result.json'));receipt=json.load(open(folder/'last'/'receipt.json'));blob=folder/'last'/'identity.json.zst'
 if sha(blob)!=receipt['identity_sha256']:raise ValueError('recipe identity SHA')
 meta=json.loads(subprocess.check_output(['zstd','-q','-d','-c',str(blob)]))
 for path,h in meta['sources'].items():
  if sha(Path(path))!=h:raise ValueError('recipe source identity')
 original,parent,oldmeta,rules,native,m=previous.make(seed)
 if sha(Path(original.lib._name))!=meta['binary_sha256']:raise ValueError('recipe build identity')
 if mode=='support':q,parent=br_support.expand(original,meta['nodes'],parent);parent.old.slim()
 else:q=cf.change(original,[(r['node'],r['coarse']) for r in json.load(open(ROOT/str(seed)/'ranking.json'))['rows']],parent);parent.slim()
 del original;gc.collect();rng=random.Random(17170201+seed)
 for draw in result['draw_seeds']:
  assert rng.getrandbits(64)==draw
  n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();q=n;del n;gc.collect()
 hashes={f:hashlib.sha256(getattr(q,f).tobytes()).hexdigest() for f in ('R','A','prior','visits')}
 assert hashes==result['array_hashes'];assert hashes=={r['field']:r['sha256'] for r in meta['records']};assert json.loads(json.dumps(rng.getstate()))==meta['rng'];assert q.S==meta['S'] and q.t==meta['t']
 atomic(folder/'recipe-recovery.json',dict(numeric_shards_read=False,all_R_A_prior_visits_SHA_exact=True,next_RNG_state_exact=True,CPU=time.process_time()-tick,wall=time.monotonic()-wall,array_hashes=hashes,scope='research checkpoint reconstruction, not application cache miss latency'))
 return q,parent,meta,rules,native,m

def match(seed,mode,q,parent,identity,rules,native,m):
 target=max(len(json.load(open(ROOT/str(seed)/x/'result.json'))['draw_seeds']) for x in ('warm','support')) if mode in ('warm','support') else max(len(json.load(open(ROOT/str(seed)/x/'result.json'))['draw_seeds']) for x in ('control','reset','refined'))
 result=json.load(open(ROOT/str(seed)/mode/'result.json'));count=len(result['draw_seeds']);rng=random.Random(17170201+seed);draws=[rng.getrandbits(64) for _ in range(target)];assert draws[:count]==result['draw_seeds'];tick=time.process_time()
 for draw in draws[count:]:
  n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();q=n;del n;gc.collect()
 if target>count:
  hashes={f:hashlib.sha256(getattr(q,f).tobytes()).hexdigest() for f in ('R','A','prior','visits')};identity=dict(parent_checkpoint=identity,matched_updates=target,extra_draws=draws[count:],target_array_sha=hashes,source_sha=sha(Path(__file__)))
  atomic(ROOT/str(seed)/mode/'matched-replay.json',dict(updates=target,extra_CPU=time.process_time()-tick,array_hashes=hashes,extra_draws=draws[count:]))
 return q,parent,identity,rules,native,m

def alignment(q,parent):
 if not hasattr(parent,'to_old'):return dict(scope='unchanged public tree')
 old=parent.old.p.q;expected_nodes={k for k,n in enumerate(old.nodes) if n['actor']>=0}
 if set(parent.to_new)!=expected_nodes:raise ValueError('old public histories omitted during expansion')
 for k,j in parent.to_old.items():
  expected=[(c,tuple((parent.to_new[a],f) for a,f in memory)) for c,memory in old.keys[j]]
  if q.keys[k][:len(expected)]!=expected:raise ValueError('common information row prefix changed')
  if not set(old.nodes[j]['native_actions'])<=set(q.nodes[k]['native_actions']):raise ValueError('old legal support omitted')
 return dict(shared_public_nodes=len(expected_nodes),old_history_action_and_key_prefix_exact=True)

def feature_query(p,o):
 b=p.base;k=b.known.get((o.round,tuple(tuple(h[:3]) for h in o.history)))
 if k is None:return dict(new_feature=False,indexed=False,A=False,R=False,CF=False,new_public=False)
 q=b.q;r=o.round
 def code(rr):
  z=(o.own,o.board[:(0,3,4,5)[rr]])
  if z not in b.cache:b.cache[z]=fs.signal(q.lib,*z)
  return (fs.public_code(z[1])>>(3-rr))*(169<<rr)+(b.cache[z]>>(3-rr))
 from gto.qualification import active_chance as ac
 old_splits=p.parent.splits;new_feature=False;memory=[]
 for a in b.ancestors[k]+[k]:
  ra=q.nodes[a]['round']
  if q.nodes[a]['actor']==o.actor and ra and (a,code(ra)) in q.splits:
   memory.append((a,ac.feature(q.lib,o.own,o.board[:(0,3,4,5)[ra]])));new_feature|=(a,code(ra)) not in old_splits
 at=b.lookup[k].get((code(r),tuple(memory)));n=len(q.nodes[k]['children'])
 return dict(new_feature=new_feature,indexed=at is not None,A=at is not None and bool(np.any(q.A[at:at+n]>0)),R=at is not None and bool(np.any(q.R[at:at+n]!=0)),CF=at is not None and bool(np.any(q.visits[at:at+n]>0)),new_public=hasattr(p.parent,'to_old') and k not in p.parent.to_old)

class Observe:
 def __init__(self,p):self.p=p;self.native=p.native;self.rules=p.rules;self.counts={r:dict(queries=0,new_feature_queries=0,new_feature_indexed=0,new_feature_A=0,new_feature_R=0,new_public_queries=0,new_public_A=0,new_public_R=0,new_public_CF=0,child_A=0,child_R=0,child_indexed=0,parent_A=0,parent_R=0,parent_uniform=0) for r in range(4)}
 @property
 def policy_digest(self):return self.p.policy_digest
 def row(self,o,average=False):
  c=self.counts[o.round];c['queries']+=1;v=feature_query(self.p,o)
  c['child_A']+=v['A'];c['child_R']+=v['R'];c['child_indexed']+=v['indexed']
  if v['new_feature']:
   c['new_feature_queries']+=1;c['new_feature_indexed']+=v['indexed'];c['new_feature_A']+=v['A'];c['new_feature_R']+=v['R']
  if v['new_public']:c['new_public_queries']+=1;c['new_public_A']+=v['A'];c['new_public_R']+=v['R'];c['new_public_CF']+=v['CF']
  before=dict(self.p.parent.p.stats[o.round]);row=self.p.row(o,True);after=self.p.parent.p.stats[o.round]
  for key,dst in [('average_updated_row','parent_A'),('regret_changed_row','parent_R'),('new_uniform_prior','parent_uniform')]:c[dst]+=after[key]-before.get(key,0)
  return row

def extra_EV(p,rules,out,seed):
 existing={}
 if out.parent.name=='previous':
  oldfolder=Path(f'docs/qa/cf-refinement-20261128/{seed}/independent-final');oldcert=json.load(open(oldfolder/'169-context-EV.json'));assert oldcert['policy_digest']==p.policy_digest
  for ctx,data in oldcert['contexts'].items():
   for h,row in data['rows'].items():
    if row.get('jam') and row['jam'].get('proposal_precision_pass'):existing[(ctx,h)]=dict(row['jam'],reused_from=str(oldfolder/'169-context-EV.json'))
  extra=json.load(open(oldfolder/'conditional-range-EV.json'));assert extra['policy_digest']==p.policy_digest
  for h,row in extra['rows'].items():
   if row.get('proposal_precision_pass'):existing[('vs_3bet10p5',h)]=dict(row,reused_from=str(oldfolder/'conditional-range-EV.json'))
 archived=ROOT/str(seed)/'previous'/'EV-interrupted-prephase'/'extra-EV.json'
 if out.parent.name=='previous' and archived.exists():
  prior=json.load(open(archived));assert prior['policy_digest']==p.policy_digest
  for ctx,data in prior['contexts'].items():
   for h,row in data['rows'].items():
    if 'EV' in row:existing[(ctx,h)]=dict(row,reused_from=str(archived))
 progress=out/'extra-EV.json';completed={}
 if progress.exists():
  cached=json.load(open(progress));assert cached['policy_digest']==p.policy_digest and cached['source_sha']==sha(Path(__file__));completed=cached['contexts']
 classes=model.classes();cid={tuple(sorted(h)):i for i,g in enumerate(classes) for h in g};rows=dict(completed);delta=.0005/(2*2*169*4*2);labels=('AA','KK','QQ','JJ','TT','AKs','AQs')
 for name,prefix in [('rfi',[]),('vs_open3p5',[9]),('vs_3bet10p5',[8,23]),('call_vs_4bet_jam',[8,23,102])]:
  if name!='call_vs_4bet_jam':b,hero,L,C=precision.tables(p,rules,prefix)
  else:
   b,hero,L,C=terminal_call.tables(p,rules,prefix)
  rr=dict(completed.get(name,{}).get('rows',{}));folds={};start=time.process_time()
  if name=='call_vs_4bet_jam':
   for label,g in zip(model.CLASSES,classes):
    own=g[0];pairs=list(itertools.combinations([c for c in range(52) if c not in own],2));ids=np.asarray([cid[x] for x in pairs]);Z=float(L[ids].sum())
    folds[label]=dict(EV=-b.live[hero]/2,interval=[-b.live[hero]/2]*2,exact=True,action=0,opponent_history_mass=Z/1225) if Z>0 else dict(status='UNKNOWN_ZERO_RANGE',exact=False)
  for label in labels:
   if label in rr:continue
   if (name,label) in existing:rr[label]=existing[(name,label)];continue
   own=list(classes[model.CLASSES.index(label)][0]);pairs=list(itertools.combinations([c for c in range(52) if c not in own],2));ids=np.array([cid[x] for x in pairs]);Z=float(L[ids].sum())
   if Z<=0:rr[label]=dict(status='UNKNOWN_ZERO_RANGE');continue
   tick=time.process_time();rr[label]=range_ev.cell(own,pairs,L[ids]/Z,C[ids],b.live[1-hero]/2,delta=delta,seed=17170501+seed+model.CLASSES.index(label),max_power=26 if name=='call_vs_4bet_jam' else 25);rr[label].update(action=1 if name=='call_vs_4bet_jam' else 102,CPU=time.process_time()-tick)
   rows[name]=dict(prefix=prefix,rows=rr,all169_fold=folds,CPU=time.process_time()-start);atomic(out/'extra-EV.json',dict(policy_digest=p.policy_digest,contexts=rows,delta_per_cell=delta,new_estimates_confidence_family_at_least=.9995,combined_with_reused_cells_at_least=.999,source_sha=sha(Path(__file__)),kernel_sha=sha(Path(range_ev.__file__).with_name('range_ev_core.cc')),range_source_sha=sha(Path(terminal_call.__file__)),kernel_binary_sha=sha(Path(range_ev.build()._name)),rank_source_sha=sha(Path(range_ev.__file__).with_name('public_chance_core.cc')),compiler_flags=['-O3','-fno-fast-math','-ffp-contract=off'],formal_precision_cells=0))

  rows[name]=dict(prefix=prefix,rows=rr,all169_fold=folds,CPU=time.process_time()-start);atomic(out/'extra-EV.json',dict(policy_digest=p.policy_digest,contexts=rows,delta_per_cell=delta,new_estimates_confidence_family_at_least=.9995,combined_with_reused_cells_at_least=.999,source_sha=sha(Path(__file__)),kernel_sha=sha(Path(range_ev.__file__).with_name('range_ev_core.cc')),range_source_sha=sha(Path(terminal_call.__file__)),kernel_binary_sha=sha(Path(range_ev.build()._name)),rank_source_sha=sha(Path(range_ev.__file__).with_name('public_chance_core.cc')),compiler_flags=['-O3','-fno-fast-math','-ffp-contract=off'],formal_precision_cells=0))
  print(json.dumps(dict(seed=seed,mode=out.parent.name,EV_context=name,proposal=sum(x.get('proposal_precision_pass',False) for x in rr.values()),CPU=rows[name]['CPU'])),flush=True)

def run(seed,n,resume=False):
 out=ROOT/str(seed)/'independent-final';source=sha(Path(__file__))
 if out.exists():
  if not resume:raise FileExistsError('preserve final diagnostic; explicit --resume required')
  freeze=json.load(open(out/'freeze.json'))
  if freeze['source_sha']!=source or freeze['n']!=n:raise ValueError('resume source/sample identity')
 else:
  out.mkdir();atomic(out/'freeze.json',dict(native_seed=17170401,catalog_seed=17170301+seed,n=n,models=['previous','control','reset','refined','support','warm'],source_sha=source,selection=False,ordinary_registry_admission=False))
 (out/'phases').mkdir(exist_ok=True)
 names=['previous','control','reset','refined','support','warm'];reports=[];values=[];finite={};timer=time.monotonic();delta=.001/300;kinds=old.KINDS+['open7','open4p5','open9p5'];signs=old.SIGNS+[1,1,1]
 for mode in names:
  phase=out/'phases'/(mode+'.json.gz');complete=out/'phases'/(mode+'.complete.json');q=None;p=None;parent=None
  if phase.exists():
   import gzip
   saved=json.loads(gzip.decompress(phase.read_bytes()))
   if saved['source_sha']!=source or saved['n']!=n:raise ValueError('phase identity')
   report=saved['report'];rows=saved['values'];finite[mode]=saved['finite'];pid=report['digest']
   print(json.dumps(dict(seed=seed,mode=mode,native_phase_reused=True)),flush=True)
  else:
   q,parent,identity,rules,native,m=replay(seed,mode);mapping=alignment(q,parent);p=cf.Policy(q,parent,identity);pid=p.policy_digest;snap=cf.next_bank(q,sc.catalog(q.lib,17170301+seed),parent);finite[mode]=sm.refinement_envelope(snap);del snap;gc.collect();arms=[p,*old.probes(p),Force(p,16),Force(p,11),Force(p,21)];rows=[[] for _ in arms];wrapped=Observe(p)
   for j,(deck,tape) in enumerate(samples(17170401,n)):
    if time.monotonic()-timer>3600:raise RuntimeError('3600s final invocation wall cap')
    if len(p.base.cache)>16384:p.base.cache.clear()
    rows[0].append(rb_value(wrapped,native,NativeGame([100,100]),deck,tape,m))
    for a,arm in enumerate(arms[1:],1):rows[a].append(rb_value(arm,native,NativeGame([100,100]),deck,tape,m))
    if (j+1)%8192==0:print(json.dumps(dict(seed=seed,mode=mode,n=j+1,wall=time.monotonic()-timer)),flush=True)
   assert p.policy_digest==pid
   report=dict(mode=mode,digest=pid,EV=interval(rows[0],-50,50,delta),deviations={k:interval([ss*(a-b) for a,b in zip(v,rows[0])],-100,100,delta) for k,ss,v in zip(kinds,signs,rows[1:])},baseline_features=wrapped.counts,alignment=mapping,root_support=len(q.nodes[0]['native_actions']),full_native_BR_upper=None)
   compressed(phase,dict(n=n,source_sha=source,report=report,values=rows,finite=finite[mode]))
   del arms,wrapped,arm;gc.collect()
  if mode in ('previous','warm') and not complete.exists():
   if p is None:q,parent,identity,rules,native,m=replay(seed,mode);p=cf.Policy(q,parent,identity);assert p.policy_digest==pid
   folder=ROOT/str(seed)/mode/'EV';folder.mkdir(parents=True,exist_ok=True);atomic(folder/'native-tree-proof.json',native_tree_bound.verify(q.nodes,rules))
   if mode=='warm':
    cert=folder/'169-context-EV.json'
    if cert.exists() and len(json.load(open(cert))['contexts'])!=3:
     import shutil
     archive=folder/('partial-certificate-'+str(time.time_ns()));archive.mkdir();shutil.move(str(cert),str(archive/cert.name))
    if not cert.exists():precision.certificate(p,rules,m,folder,seed,context_seconds=20)
   extra_EV(p,rules,folder,seed)
  atomic(complete,dict(digest=pid,source_sha=source,n=n))
  reports.append(report);values.append(rows);del p,q,parent;gc.collect()
 paired=[]
 for a,b in ((3,1),(3,2),(5,4),(5,0),(5,1)):
  paired.append(dict(candidate=names[a],control=names[b],EV=interval([x-y for x,y in zip(values[a][0],values[b][0])],-100,100,delta),gains={k:interval([ss*((x-y)-(z-w)) for x,y,z,w in zip(v,values[a][0],vv,values[b][0])],-200,200,delta) for k,ss,v,vv in zip(kinds,signs,values[a][1:],values[b][1:])}))
 compressed(out/'values.json.gz',dict(native_seed=17170401,values=values,digests=[r['digest'] for r in reports]));atomic(out/'result.json',dict(seed=seed,n=n,finite=finite,reports=reports,paired=paired,native_seed=17170401,catalog_seed=17170301+seed,family_confidence=.999,events=300,wall_this_invocation=time.monotonic()-timer,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,source_sha=source,formal_pass=0,full_native_BR_upper=None,selection=False))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);p.add_argument('--n',type=int,default=32768);p.add_argument('--resume',action='store_true');a=p.parse_args();run(a.seed,a.n,a.resume)
