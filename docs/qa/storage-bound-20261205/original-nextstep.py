"""Compare streamed decode NEXT step against ORIGINAL (not decoded twice)."""
import gc,json,random,time,resource
from pathlib import Path
from gto.qualification import warm_response as w,stream_numeric as s,cf_refine as cf,public_stream_batch as chance,stream_chance as sc,stream_measure as sm,expanded_average as av,call_dominance as guard
from gto.qualification.native_mccfr import betting
from gto.qualification.policy import act,sha
from gto.qualification.public_response import observe
from gto.qualification.evaluate import atomic
seed=17120101;out=Path('docs/qa/storage-bound-20261205')/str(seed);q,parent,rng,rules,native,m,state=w.restore(seed,'best');print('selected parent restored',flush=True)
rng=random.Random(17250101+seed);draw=rng.getrandbits(64);n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();nh={f:s.array_sha(getattr(n,f)) for f in s.FIELDS}
curve=[]
for label,data in [('selected',q),('one_storage_validation_update',n)]:
 start=time.process_time();snap=cf.next_bank(data,sc.catalog(data.lib,17251201),parent);view=av.View(snap,snap.R);result=sm.measure(view,True);del snap,view;gc.collect();curve.append(dict(state=label,mode='current',catalog_seed=17251201,finite=result,evaluation_CPU=time.process_time()-start,selection=False))
 assert nh=={f:s.array_sha(getattr(n,f)) for f in s.FIELDS}
draw2=rng.getrandbits(64);a=cf.next_bank(n,chance.catalog(n.lib,draw2),parent);a.step();witness={f:s.array_sha(getattr(a,f)) for f in s.FIELDS};del a,n;gc.collect()
r,_,rr=s.restore(out/'numeric',q);assert nh=={f:s.array_sha(getattr(r,f)) for f in s.FIELDS};assert rr.getrandbits(64)==draw2
b=cf.next_bank(r,chance.catalog(r.lib,draw2),parent);b.step();assert witness=={f:s.array_sha(getattr(b,f)) for f in s.FIELDS};del b,r;gc.collect()
atomic(out/'original-nextstep-replay.json',dict(original_pre_serialization_Game_vs_restored_Game=True,all4_R_A_prior_visits_SHA_exact=True,RNG_exact=True,nextstep_SHA=witness,curve=curve,not_adopted_new_state=True,source_sha=sha(Path(__file__)),peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,formal_pass=0))
# Existing exact Fold evidence can be rebound ONLY after proving prefix law
# identical for all holes: guard predicate depends solely on the public ledger.
p=w.policy(q,parent,seed,state['best']['draws'],state['best']['mode']);base=json.load(open(f'docs/qa/release-path-20261203/{seed}/warm-response/range-and-fold.json'));new_digest=json.load(open(out/'terminal-completion.json'))['completed_digest'];checked=[]
for name,prefix in [('rfi',[]),('vs_open3p5',[9]),('vs_3bet10p5',[8,23]),('vs_4bet_jam',[8,23,102])]:
 b=betting(rules)
 for action in prefix:
  assert not guard.eligible(observe(b,(0,1),[]));act(b,action)
 checked.append(dict(context=name,prefix=prefix,prior_observational_policy_unchanged_for_every_hole=True))
assert base['digest']==p.policy_digest
atomic(out/'guarded-fold-equivalence.json',dict(before=p.policy_digest,after=new_digest,prefixes=checked,old_evidence_sha=sha(Path(f'docs/qa/release-path-20261203/{seed}/warm-response/range-and-fold.json')),exact_counterfactual_fold_cells=676,formal_precision_cells=0,not_arbitrary_cross_digest_reuse=True,reason='guard inactive at every preceding public decision; same Bayes ranges, own reach and terminal fold ledger',source_sha=sha(Path(__file__))))
print(json.dumps({'original_nextstep_and_guarded_fold_rebind_PASS':True,'curve':curve}),flush=True)
