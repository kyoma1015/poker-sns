import json,gzip,time
from pathlib import Path
from gto.qualification import shared_snapshot as sharing,reach_study as old
from gto.qualification.build import load
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha
_,native=load('/tmp/native-qualification');rows=[]
for n in (3,6,9):
 for seed in (17124101,17124102):
  path=old.ROOT/f'{n}max-{seed}'/'control.json.gz';t=time.process_time();raw=json.loads(gzip.decompress(path.read_bytes()));loadCPU=time.process_time()-t
  t=time.process_time();shared=sharing.load(path);sharedCPU=time.process_time()-t;assert raw==shared
  q=old.make(native,n,seed,'control');r=old.make(native,n,seed,'control');q.restore(raw);r.restore(shared)
  assert q.state()==r.state();start=time.process_time()
  try:q.step();r.step();assert q.state()==r.state();result='all_R_A_visits_RNG_nextstep_exact'
  except ValueError:
   assert q.state()==raw and r.state()==shared;result='same_safe_cap_rollback'
  row=dict(players=n,seed=seed,rows=len(raw['R']),raw_referenced_bytes=sharing.size(raw),shared_referenced_bytes=sharing.size(shared),raw_load_CPU=loadCPU,shared_load_CPU=sharedCPU,nextstep_comparison_CPU=time.process_time()-start,restore_digest_exact=True,result=result,original_checkpoint_sha=sha(path),row_cap_unchanged=20000,no_quality_claim=True)
  rows.append(row);atomic(Path('docs/qa/storage-bound-20261205/multiplayer-sharing.json'),dict(rows=rows,source_sha=sha(Path(__file__)),formal_pass=0,full_native_BR_upper=None));print(json.dumps(row),flush=True)
