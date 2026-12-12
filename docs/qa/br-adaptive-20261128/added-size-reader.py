"""Read-only lazy extraction of NEW preflop rows from frozen warm XOR CPs.
Basis is exactly zero ONLY for histories absent from the immutable parent.
No cross-profile/stack strategy reuse, solving, public registry or app latency claim.
"""
import json,subprocess,time,resource,hashlib
from pathlib import Path
import numpy as np
from gto.qualification.policy import sha,act,legal
from gto.qualification.native_mccfr import betting
from gto.qualification.build import load
from gto.abstract import model
class Reader:
 def __init__(self,seed):
  self.seed=seed;self.folder=Path(f'docs/qa/br-adaptive-20261128/{seed}/warm/last');self.bytes=0;self.cache={};self.meta=self.metadata(self.folder);self.parent=self.metadata(Path(self.meta['parent_checkpoint']))
  if self.meta.get('delta_basis')!='support_warm.basis from immutable parent' or self.meta['binary_sha256']!=self.parent['binary_sha256']:raise ValueError('known exact warm basis only')
  for p,h in self.meta['sources'].items():
   if sha(Path(p))!=h:raise ValueError('warm source identity')
  self.old={(n['round'],n['actor'],tuple(map(tuple,n['native_prefix']))) for n in self.parent['nodes'] if n['actor']>=0};self.bases=[];S=0
  for k,n in enumerate(self.meta['nodes']):
   self.bases.append(S)
   if n['actor']>=0:S+=len(self.keys(k))*len(n['children'])
  if S!=self.meta['S']:raise ValueError('sparse layout')
  self.rules,_=load('/tmp/native-qualification')
 def metadata(self,folder):
  receipt=json.loads((folder/'receipt.json').read_text());p=folder/'identity.json.zst'
  if sha(p)!=receipt['identity_sha256']:raise ValueError('identity SHA')
  self.bytes+=p.stat().st_size;return json.loads(subprocess.check_output(['zstd','-q','-d','-c',str(p)]))
 def keys(self,k):return self.meta['layout']['keysets'][self.meta['layout']['node_keyset'][k]]
 def field(self,k,field):
  rec=next(r for r in self.meta['records'] if r['field']==field);dtype=np.dtype(rec['dtype']);start=self.bases[k]*dtype.itemsize;count=len(self.keys(k))*len(self.meta['nodes'][k]['children']);end=start+count*dtype.itemsize;out=bytearray(end-start)
  for part in rec['parts']:
   a=part['offset'];b=a+4000000
   if a>=end or b<=start:continue
   p=self.folder/part['path'];key=(str(p),part['sha256'])
   if key not in self.cache:
    if sha(p)!=part['sha256']:raise ValueError('delta shard SHA')
    self.bytes+=p.stat().st_size;self.cache[key]=subprocess.check_output(['zstd','-q','-d','-c',str(p)])
   raw=self.cache[key];hi=min(end,a+len(raw));lo=max(start,a);out[lo-start:hi-start]=raw[lo-a:hi-a]
  value=np.frombuffer(out,dtype=dtype).copy().reshape(len(self.keys(k)),-1)
  if not np.all(np.isfinite(value)) or np.min(value)<0:raise ValueError('nonnegative finite new-row arrays')
  return value
 def rows(self,prefix):
  b=betting(self.rules)
  for action in prefix:act(b,action)
  history=tuple(tuple(h[:3]) for h in b.history);tag=(b.round,b.actor,history)
  if b.round!=0 or tag in self.old:raise ValueError('zero-basis NEW preflop history only')
  k=next(k for k,n in enumerate(self.meta['nodes']) if n['actor']>=0 and (n['round'],n['actor'],tuple(map(tuple,n['native_prefix'])))==tag);node=self.meta['nodes'][k];actions=node['native_actions']
  if not set(actions)<=set(legal(b)):raise ValueError('native legal response support')
  keys=self.keys(k)
  if len(keys)!=169 or any(memory for code,memory in keys) or {code for code,memory in keys}!=set(range(169)):raise ValueError('complete169 causal preflop keys')
  A=self.field(k,'A');R=self.field(k,'R');visits=self.field(k,'visits');out={}
  for j,(code,memory) in enumerate(keys):
   row=A[j]/A[j].sum() if A[j].sum()>0 else np.ones(len(actions))/len(actions)
   out[model.CLASSES[code]]=dict(actions=actions,frequency=row.tolist(),average_updated=bool(A[j].sum()>0),regret_updated=bool(np.any(R[j]!=0)),CF_visited=bool(np.any(visits[j]>0)))
  return out
if __name__=='__main__':
 import argparse
 p=argparse.ArgumentParser();p.add_argument('--seed',type=int,required=True);a=p.parse_args();start=time.monotonic();q=Reader(a.seed);rows={'vs_open4p5':q.rows([11]),'vs_3bet10p5_after4p5':q.rows([11,23])};cold=time.monotonic()-start;t=time.monotonic();again={'vs_open4p5':q.rows([11]),'vs_3bet10p5_after4p5':q.rows([11,23])};assert rows==again
 out=Path(f'docs/qa/br-adaptive-20261128/{a.seed}/warm/added-size-169.json');out.write_text(json.dumps(dict(seed=a.seed,contexts=rows,compressed_bytes_read=q.bytes,cold_lookup_wall=cold,cached_lookup_wall=time.monotonic()-t,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,scope='research checkpoint row extraction only; not application response or fresh solve time',source_sha=sha(Path(__file__)),formal_pass=0),indent=2));print(a.seed,cold,q.bytes,flush=True)
