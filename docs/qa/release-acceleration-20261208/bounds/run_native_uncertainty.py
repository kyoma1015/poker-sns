import json,time,hashlib,resource
import numpy as np
from pathlib import Path
from gto.qualification.build import load
from gto.qualification.multiplayer_joint import Joint,path_br
from gto.qualification.native_frontier_intervals import bound,envelopes,uncertainty
from gto.native.training import NativeGame
_,native=load('/tmp/native-qualification')
first=list(range(52));second=first[2:4]+first[:2]+first[4:]
q=Joint(native,NativeGame([5,4]),[first,second],[.25,.75],action_scope='native',max_nodes=10000)
records=[]
for seed in (17120101,17120102):
 rng=np.random.default_rng(seed);pi={k:rng.dirichlet(np.ones(len(a))) for k,a in q.actions.items()}
 digest=hashlib.sha256(json.dumps({k:p.tolist() for k,p in sorted(pi.items())},sort_keys=True).encode()).hexdigest()
 for owner in (0,1):
  t=time.process_time();cuts=q.nodes[0]['children'];initial=bound(q,pi,owner,cuts)
  env=envelopes(q,owner,cuts)
  parts={f'cut-{k}':{j:(env[j][:,1]-env[j][:,0]).tolist() if j==k else [0.]*q.W for j in cuts} for k in cuts}
  u=uncertainty(q,pi,owner,env,parts,priority_cuts=cuts)
  chosen=max((k for k in cuts if q.nodes[k]['actor']>=0),key=lambda k:u['cut_resolution_decrease_intervals'][str(k)][1])
  refined=[k for k in cuts if k!=chosen]+q.nodes[chosen]['children']
  after=bound(q,pi,owner,refined);closed=bound(q,pi,owner,[]);oracle=path_br(q,pi,owner)
  assert initial['BR_interval'][0]<=oracle<=initial['BR_interval'][1]
  assert after['BR_interval'][0]<=oracle<=after['BR_interval'][1]
  assert closed['BR_interval'][0]<=oracle<=closed['BR_interval'][1]
  assert initial['BR_interval'][1]-initial['BR_interval'][0] <= u['frontier_BR_width_upper']+1e-12
  records.append(dict(seed=seed,owner=owner,policy_digest=digest,public_nodes=len(q.nodes),infosets=len(q.actions),
    before_BR_interval=initial['BR_interval'],after_one_expansion_BR_interval=after['BR_interval'],expanded_cut=chosen,
    exact_interval_BR=closed['BR_interval'],independent_path_BR=oracle,uncertainty=u,CPU=time.process_time()-t))
out=dict(source_SHA=hashlib.sha256(Path('gto/qualification/native_frontier_intervals.py').read_bytes()).hexdigest(),native_SHA=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest(),
 records=records,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
 scope='native all-legal action HU [5,4] chips; explicit two complete-deck law only; no HU50/new policy qualification',formal_pass=0,full_native_BR_upper=None,
 missing_obligations=['uniform52chance','HU50 omitted raises and descendants','uniform continuation evidence','abstraction transfer','full source/digest condition-matched arithmetic'])
Path('docs/qa/release-acceleration-20261208/bounds/native-uncertainty.json').write_text(json.dumps(out,indent=2)+'\n')
print([(r['seed'],r['owner'],r['uncertainty']['sum_component_BR_width_uppers'],r['uncertainty']['frontier_BR_width_upper']) for r in records])
