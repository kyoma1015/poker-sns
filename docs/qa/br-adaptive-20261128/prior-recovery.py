"""Restore all requested old numerical CP arrays and RNG with source/build/SHA.
No solver step or old quality study is repeated. Prior real next-step replay
receipts are preserved as prior evidence, not reported as new executions.
"""
import json,subprocess,io,hashlib,random,gc
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from gto.qualification.policy import sha
from gto.qualification import public_stream_study as store,refine_checkpoint as cp
root=Path('docs/qa/br-adaptive-20261128');records=[]
def meta(folder):
 receipt=json.load(open(folder/'receipt.json'));blob=folder/'identity.json.zst';assert sha(blob)==receipt['identity_sha256'];m=json.loads(subprocess.check_output(['zstd','-q','-d','-c',str(blob)]))
 for p,h in m['sources'].items():assert sha(Path(p))==h,p
 return m

def stub(m):
 keys=[[store.freeze(k) for k in row] for row in m['layout']['keysets']];keys=[None if j<0 else keys[j] for j in m['layout']['node_keyset']];base=[];rows=[];S=0
 for k,n in enumerate(m['nodes']):
  base.append(S)
  if n['actor']>=0:count=len(n['children']);rows.append((S,len(keys[k]),count,k));S+=len(keys[k])*count
 assert S==m['S'];return SimpleNamespace(S=S,keys=keys,base=base,rows=rows,nodes=m['nodes'],R=np.zeros(S),A=np.zeros(S),prior=np.zeros(S),visits=np.zeros(S,dtype=np.uint16))
for seed in (17120101,17120102):
 folder=Path(f'docs/qa/public-stream-final-20261127/{seed}/t64');m=meta(folder);binary=Path(f'/tmp/public-stream-resume-{seed}/active_chance.so');assert sha(binary)==m['binary_sha256'];assert any(sha(p)==m['feature_binary_sha256'] for p in Path('/tmp').glob('stream-features-*/features.so'));parent=stub(m)
 for part in m['arrays']:
  p=folder/part['path'];assert sha(p)==part['sha256'];a=np.load(io.BytesIO(subprocess.check_output(['zstd','-q','-d','-c',str(p)])),allow_pickle=False);dest=getattr(parent,part['field']);dest[part['offset']:part['offset']+len(a)]=a
 assert hashlib.sha256(parent.A.tobytes()).hexdigest()==json.load(open(folder/'receipt.json'))['policy_A_sha256'];rng=random.Random();rng.setstate(store.freeze(m['rng']));records.append(dict(seed=seed,mode='parent_t64',all_source_build_shard_SHA_and_RNG_restored=True,live_game_step_executed=False))
 for mode in ('control','refined','matched-control'):
  folder=Path(f'docs/qa/cf-refinement-20261128/{seed}/{mode}/last');m=meta(folder);assert sha(binary)==m['binary_sha256'];q=stub(m);cp.decode(q,parent,folder,m);rng=random.Random();rng.setstate(store.freeze(m['rng']));receipt=json.load(open(folder.parent/'replay.json'));draw=rng.getrandbits(64)
  if 'draw_seed' in receipt:assert draw==receipt['draw_seed']
  records.append(dict(seed=seed,mode=mode,all_source_build_and_array_SHA_exact=True,RNG_restored=True,next64=draw,prior_next_step_receipt=receipt,new_solver_step_executed=False));del q;gc.collect();print(seed,mode,'numeric recovery PASS',flush=True)
 del parent;gc.collect()
(root/'prior-recovery.json').write_text(json.dumps(dict(records=records,scope='actual numeric arrays/RNG restored; prior next-step facts retained, not rerun; no original ZIP or research DB recovery claim'),indent=2))
