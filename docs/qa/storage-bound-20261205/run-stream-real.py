import argparse,gc,json,time,resource,shutil,random,subprocess
from pathlib import Path
import numpy as np
from gto.qualification import warm_response as w,stream_numeric as s,cf_refine as cf,public_stream_batch as chance,stream_chance as sc,stream_measure as sm
from gto.qualification.policy import sha
from gto.qualification.evaluate import atomic
A=argparse.ArgumentParser();A.add_argument('--seed',type=int,required=True);seed=A.parse_args().seed
out=Path('docs/qa/storage-bound-20261205')/str(seed);out.mkdir(exist_ok=True)
times={};t=time.monotonic();q,parent,rng,rules,native,m,state=w.restore(seed,'best');times['setup_wall']=time.monotonic()-t
print(json.dumps({'restored_seed':seed,'setup_wall':times['setup_wall']}),flush=True)
oldhash={f:s.array_sha(getattr(q,f)) for f in s.FIELDS};expected=state['best']['array_hashes'];assert oldhash==expected
newrng=random.Random(17250101+seed);draw=newrng.getrandbits(64);t=time.process_time();n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();times['pure_learning_CPU']=time.process_time()-t
# Exact encoded-size estimate, bounded <=1MiB raw per subprocess, no raw temp.
t=time.monotonic();estimate=0
for field in s.FIELDS:
 data=getattr(n,field).view(np.uint8);base=getattr(q,field).view(np.uint8);segments=list(s.ranges(n,q,field))
 for i in range(0,len(data),1048576):
  end=min(i+1048576,len(data));delta=np.zeros(end-i,dtype=np.uint8)
  for dst,src,length in segments:
   lo,hi=max(i,dst),min(end,dst+length)
   if lo<hi:delta[lo-i:hi-i]=base[src+lo-dst:src+hi-dst]
  delta^=data[i:end];estimate+=len(subprocess.check_output(['zstd','-q','-1','-c'],input=delta.tobytes()))
 del delta
estimate+=4*1048576;times['estimate_wall']=time.monotonic()-t
atomic(out/'capacity-estimate.json',dict(estimated_including_metadata_allowance=estimate,free=shutil.disk_usage('.').free,reserve=33554432,pure_learning_CPU=times['pure_learning_CPU'],old_array_SHA_exact=True,not_saved_yet=True))
print(json.dumps({'seed':seed,'estimated_bytes':estimate,'free':shutil.disk_usage('.').free}),flush=True)
s.capacity(out,int(estimate*1.1),33554432)
identity=dict(nodes=n.nodes,splits=sorted(n.splits),sources={str(Path(s.__file__)):sha(Path(s.__file__)),str(Path(w.__file__)):sha(Path(w.__file__))},binary_sha256=sha(Path(n.lib._name)),basis='verified selected computational checkpoint; NOT standalone',basis_recipe=f'docs/qa/release-path-20261203/{seed}/warm-response/checkpoint.json',basis_recipe_sha=sha(Path(f'docs/qa/release-path-20261203/{seed}/warm-response/checkpoint.json')),basis_arrays_sha=oldhash,draw=draw,formal_pass=False)
t=time.monotonic();receipt=s.save(n,q,out/'numeric',identity,newrng);times['save_wall']=time.monotonic()-t
h={f:s.array_sha(getattr(n,f)) for f in s.FIELDS};del n;gc.collect()
t=time.monotonic();r,meta,rr=s.restore(out/'numeric',q);times['restore_wall']=time.monotonic()-t
assert h=={f:s.array_sha(getattr(r,f)) for f in s.FIELDS};assert rr.getstate()==newrng.getstate()
# Same next update recomputed twice sequentially, release each temporary Game.
draw2=rr.getrandbits(64);assert draw2==newrng.getrandbits(64)
t=time.process_time();a=cf.next_bank(r,chance.catalog(r.lib,draw2),parent);a.step();nextSHA={f:s.array_sha(getattr(a,f)) for f in s.FIELDS};del a;gc.collect()
b,_,r2=s.restore(out/'numeric',q);assert r2.getrandbits(64)==draw2;del r;gc.collect();b2=cf.next_bank(b,chance.catalog(b.lib,draw2),parent);b2.step();assert nextSHA=={f:s.array_sha(getattr(b2,f)) for f in s.FIELDS};del b2,b;gc.collect();times['nextstep_validation_CPU']=time.process_time()-t
atomic(out/'numeric-replay.json',dict(seed=seed,actual_numeric_delta=True,standalone=False,parent_computational_checkpoint=identity['basis_recipe'],original_selected_CP_all4_SHA_exact=True,all4_restored_SHA_exact=True,RNG_exact=True,nextstep_all4_SHA_exact=True,array_SHA=h,nextstep_SHA=nextSHA,times=times,receipt=receipt,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,free_after=shutil.disk_usage('.').free,formal_pass=0,source_sha=sha(Path(__file__))))
print(json.dumps({'seed':seed,'actual_delta_restore_and_nextstep_PASS':True,'times':times}),flush=True)
