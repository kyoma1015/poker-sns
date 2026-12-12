"""One validation update, never adopted; compare saved old native-nextstep SHA."""
import json,resource,shutil,sys,time
from pathlib import Path
from gto.qualification import warm_response as w,compact_memory as mem,stream_numeric as numeric,cf_refine as cf,public_stream_batch as chance
from gto.qualification.policy import sha
seed=int(sys.argv[1]);resource.setrlimit(resource.RLIMIT_CPU,(450,450));start=time.process_time()
q,parent,rng,_,_,_,state=w.restore(seed,'best');setup=time.process_time()-start
old=Path(f'docs/qa/release-path-20261203/{seed}/warm-response/best-final.json');witness=json.loads(old.read_text())['next_step']
assert {f:numeric.array_sha(getattr(q,f)) for f in numeric.FIELDS}==state['best']['array_hashes']
release=mem.trim();draw=rng.getrandbits(64);assert draw==witness['draw']
headroom=int(Path('/sys/fs/cgroup/memory.max').read_text())-int(Path('/sys/fs/cgroup/memory.current').read_text())
if headroom<2*1024**3:raise MemoryError('validation needs 2GiB measured headroom; old state intact')
start=time.process_time();n=cf.next_bank(q,chance.catalog(q.lib,draw),parent);n.step();validation=time.process_time()-start
hashes={f:numeric.array_sha(getattr(n,f)) for f in numeric.FIELDS};assert hashes==witness['array_hashes']
report=dict(seed=seed,selected_t=q.t,selected_mode=state['best']['mode'],setup_CPU=setup,release=release,
    next_draw=draw,nextstep_SHA=hashes,old_witness_sha=sha(old),nextstep_exact=True,
    validation_CPU=validation,validation_updates=1,adopted_learning_updates=0,
    peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
    current_RSS_bytes=mem.rss_bytes(),disk_free=shutil.disk_usage('.').free,
    source_sha=sha(Path(__file__)),numeric_checkpoint_saved=False,full_policy_snapshot_saved=False)
Path(f'docs/qa/environment-capacity-20261205/trim-nextstep-{seed}.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
