"""Explicit source/native/array/nextstep witness for actual priorLOCAL9max states.

The old semantic reference receives a larger ONE-STEP oracle storage bound only;
this is verification, never adopted learning or a claim that cap increase solves
training. New active solver keeps its original20000row cap. All original bytes
are read-only. No old source/build mismatch is silently rebound.
"""
import copy,gzip,hashlib,importlib.util,json,subprocess,sys,time
from pathlib import Path
import numpy as np
from gto.qualification.build import load
from gto.qualification.multiplayer_joint import SparseJoint,digest
from gto.native.training import NativeGame

def run(build,out):
 _,native=load(build);native_SHA=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest()
 source_commit='ed3b1b80dd035037138435b0be476aefaea9bf4f'
 old_bytes=subprocess.check_output(['git','show',source_commit+':gto/qualification/multiplayer_joint.py'])
 old_SHA=hashlib.sha256(old_bytes).hexdigest();old_path=Path('/tmp/multiplayer-rebind-ef33.py')
 if old_path.exists() and old_path.read_bytes()!=old_bytes:raise ValueError('old source path collision')
 if not old_path.exists():old_path.write_bytes(old_bytes)
 spec=importlib.util.spec_from_file_location('verified_sparse_prior_ef33',old_path);old=importlib.util.module_from_spec(spec);sys.modules[spec.name]=old;spec.loader.exec_module(old)
 receipts=[]
 for seed in (17124101,17124102):
  path=Path(f'/tmp/capacity-9max-{seed}.json.gz');state=json.loads(gzip.decompress(path.read_bytes()))
  if state['identity']['source_sha256']!=old_SHA or state['identity']['native_binary_sha256']!=native_SHA:raise ValueError('actual old source/native bytes not matched')
  game=NativeGame([100-20*(p%3) for p in range(9)],bba=2,rake_num=1,rake_den=20)
  reference=old.SparseJoint(native,game,seed=seed,average_mode='lazy',max_infosets=100000,max_seconds=30);reference.restore(state)
  candidate=SparseJoint(native,game,seed=seed,average_mode='lazy',active_rows=True,max_infosets=20000,max_seconds=30)
  permitted={'source_sha256','active_rows'}
  if {k:v for k,v in reference.identity.items() if k not in permitted}!={k:v for k,v in candidate.identity.items() if k not in permitted}:raise ValueError('same game/chance/proposal/average/seat identity required')
  rebound=copy.deepcopy(state);rebound['identity']=candidate.identity;rebound['digest']=digest({k:v for k,v in rebound.items() if k!='digest'});candidate.restore(rebound)
  initial=candidate.state()
  if {k:v for k,v in initial.items() if k not in ('identity','digest')}!={k:v for k,v in state.items() if k not in ('identity','digest')}:raise ValueError('migration altered actual arrays/history/visits/RNG')
  tick=time.process_time();reference.step();candidate.step();max_error=0.;maxA=0.
  if reference.rng.getstate()!=candidate.rng.getstate():raise ValueError('nextstep RNG differs')
  for key in candidate.R:
   np.testing.assert_array_equal(candidate.R[key],reference.R[key]);maxA=max(maxA,float(np.max(np.abs(candidate.A[key]-reference.A[key]))))
  for average in (False,True):
   a=reference.policy(average);b=candidate.policy(average)
   for key,row in a.items():max_error=max(max_error,float(np.max(np.abs(row-b.get(key,np.ones(len(row))/len(row))))))
  if max_error>1e-12 or maxA>1e-10:raise ValueError('nextstep policy/average witness failed')
  candidate.restore(initial)
  receipts.append(dict(seed=seed,old_actual_LOCAL=str(path),old_compressed_SHA=hashlib.sha256(path.read_bytes()).hexdigest(),old_state_digest=state['digest'],old_source_commit=source_commit,old_source_SHA=old_SHA,new_source_SHA=candidate.identity['source_sha256'],native_SHA=native_SHA,all_arrays_visits_history_rng_before_exact=True,initial_updates=state['t'],initial_rows=len(state['actions']),new_active_cap=20000,legacy_oracle_only_cap=100000,nextstep_policy_error_max=max_error,nextstep_average_absolute_error_max=maxA,nextstep_common_R_exact=True,nextstep_RNG_exact=True,nextstep_old_rows=len(reference.actions),nextstep_active_rows=len(candidate.actions),candidate_restored_original_step=True,one_step_witness_CPU=time.process_time()-tick,scope='actual priorLOCAL9max compressed bytes, not oldpublished6/9 snapshots whose oldnative SHA190f is unavailable'))
  print(json.dumps(receipts[-1]),flush=True)
 Path(out).write_text(json.dumps(dict(receipts=receipts),indent=2)+'\n')
if __name__=='__main__':run('/tmp/native-qualification','/tmp/multi-active-rebind.json')
