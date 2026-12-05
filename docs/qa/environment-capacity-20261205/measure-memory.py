"""Selected HU checkpoint barrier: count storage, trim free pages, exact hashes."""
import json,resource,time
from pathlib import Path
from gto.qualification import warm_response as w,compact_memory as m,stream_numeric as s
from gto.qualification.policy import sha
seed=17120101;start=time.process_time();q,parent,rng,_,_,_,state=w.restore(seed,'best');setup=time.process_time()-start
before={f:s.array_sha(getattr(q,f)) for f in s.FIELDS};assert before==state['best']['array_hashes'];rngstate=rng.getstate();t=q.t
live_before=m.rss_bytes();objects=m.inventory(q,parent);release=m.trim()
after={f:s.array_sha(getattr(q,f)) for f in s.FIELDS};assert before==after and t==q.t and rngstate==rng.getstate()
report=dict(seed=seed,setup_CPU=setup,source_sha=sha(Path(__file__)),selected_all4_SHA_exact=True,RNG_exact=True,t_exact=True,
            inventory=objects,rss_before_inventory=live_before,release=release,
            peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,learning_updates=0,
            largest_whole_RSS_component_proven=False,standalone_snapshot_saved=False)
Path('docs/qa/environment-capacity-20261205/selected-memory.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report),flush=True)
