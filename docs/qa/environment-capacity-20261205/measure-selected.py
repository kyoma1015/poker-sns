"""No learning, snapshot writes or external transfer. One selected seed at a time."""
import argparse,gc,json,resource,shutil,sys,time
from pathlib import Path
import numpy as np
from gto.qualification import warm_response as w,stream_numeric as stream,standalone_numeric as standalone
from gto.qualification.policy import sha

seed=int(sys.argv[1]);start=time.monotonic();cpu=time.process_time()
q,parent,rng,rules,native,m,state=w.restore(seed,'best')
setup=dict(wall=time.monotonic()-start,cpu=time.process_time()-cpu)
hashes={f:stream.array_sha(getattr(q,f)) for f in stream.FIELDS}
assert hashes==state['best']['array_hashes']
print(json.dumps(dict(seed=seed,restored=True,setup=setup)),flush=True)
def components(g):
    arrays={k:v.nbytes for k,v in vars(g).items() if isinstance(v,np.ndarray)}
    keys={id(row):row for row in getattr(g,'keys',[]) if row is not None}
    chunks=getattr(g,'chunks',[])
    # These are references / shallow container sizes, NOT an RSS allocation sum.
    return dict(type=type(g).__name__,S=getattr(g,'S',None),t=getattr(g,'t',None),top_level_ndarray_bytes=arrays,keysets=len(keys),
        key_rows=sum(len(row) for row in keys.values()),
        key_list_shallow_bytes=sum(sys.getsizeof(row) for row in keys.values()),
        chunk_count=len(chunks),chunk_mappings_bytes=sum(mapping.nbytes for _,mapping,_ in chunks),
        chunks_static_bytes=sum(sum(v.nbytes for v in vars(c).values() if isinstance(v,np.ndarray)) for c,_,_ in chunks))
parts=components(q);parentparts=components(parent)
measure={};cpu=time.process_time();wall=time.monotonic()
for field in stream.FIELDS:
    array=getattr(q,field);view=array.view(np.uint8);total=0
    for offset in range(0,len(view),1048576):
        total+=standalone.compressed_size((memoryview(view[offset:offset+1048576]),))
    measure[field]=dict(logical_bytes=array.nbytes,compressed_shard_bytes=total,sha256=hashes[field])
receipt=dict(seed=seed,selection=state['best'],t=q.t,setup=setup,components=parts,parent_components=parentparts,
    standalone_array_size_measurement=measure,measurement_cpu=time.process_time()-cpu,measurement_wall=time.monotonic()-wall,
    selected_SHA_exact=True,parent_required_for_measurement=True,standalone_snapshot_saved=False,learning_updates=0,
    peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,disk_free=shutil.disk_usage('.').free,
    source_sha=sha(Path(__file__)))
path=Path('docs/qa/environment-capacity-20261205')/f'selected-{seed}.json';path.write_text(json.dumps(receipt,indent=2,sort_keys=True)+'\n')
print(json.dumps(receipt),flush=True)
