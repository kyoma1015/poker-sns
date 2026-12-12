"""Exact cached local BR gate; quantization commutes with a pure-call guard.
Full-source factory binds the same function to actual frozen best checkpoints.
"""
import argparse,json,time
from pathlib import Path
from types import SimpleNamespace
from gto.qualification import river_frontier as r,nut_completion as n
from gto.qualification.build import load
from gto.qualification.native_mccfr import digest
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha
from gto.qualification.public_response import MissingResponse
from gto.native.training import NativeGame
import gzip
A=argparse.ArgumentParser();A.add_argument('--instantiate-full',type=int,choices=[17120101,17120102]);args=A.parse_args();rules,native=load('/tmp/native-qualification');root=Path('docs/qa/storage-bound-20261205')
if args.instantiate_full:
 from gto.qualification import warm_response as w
 seed=args.instantiate_full
 if (root/str(seed)/'nut-full-instantiation.json').exists():raise FileExistsError('immutable full-source verification; choose a new study for recertification')
 t=time.monotonic();q,parent,rng,_,_,_,state=w.restore(seed,'best');base=w.policy(q,parent,seed,state['best']['draws'],state['best']['mode']);policy=n.Policy(base,NativeGame([100,100]),native=native)
 from gto.qualification.native_mccfr import betting
 from gto.qualification.policy import act
 from gto.qualification.public_response import observe
 b=betting(rules);o=observe(b,(48,49),[]);assert policy.row(o)==base.row(o,True)
 g=r.River(rules,native,[0,5,10,15,20]);b=g.nodes[0]['state'];import copy
 b=copy.deepcopy(b);act(b,max(__import__('gto.qualification.policy',fromlist=['legal']).legal(b)));o=observe(b,(16,24),g.board);assert policy.row(o)==[0.,1.]
 expected=json.load(open(root/str(seed)/'nut-completion.json'));assert policy.policy_digest==expected['full_source_recipe_digest']
 atomic(root/str(seed)/'nut-full-instantiation.json',dict(seed=seed,actual_full_frozen_source_instantiated=True,old_source=base.policy_digest,new_full_policy_digest=policy.policy_digest,root_row_exact_delegation=True,nut_terminal_row_pure_Call=True,source_sha=sha(Path(__file__)),module_sha=sha(Path(n.__file__)),native_sha=sha(Path(native.__file__)),wall=time.monotonic()-t,formal_pass=0))
 print(json.dumps(dict(seed=seed,full_instantiation_PASS=True,digest=policy.policy_digest)),flush=True);raise SystemExit
for seed in [17120101,17120102]:
 t=time.process_time();folder=root/str(seed);payload=json.loads(gzip.decompress((folder/'counterfactual-game.json.gz').read_bytes()));old=json.load(open(folder/'counterfactual-BR.json'));g=r.River(rules,native,payload['board']);Q=payload['Q'];tables={int(k):v for k,v in payload['policy_counts'].items()};ranges=payload['integer_ranges'];lookup={tuple(h):i for i,h in enumerate(g.hands)};hist={tuple(tuple(h) for h in v['state'].history):k for k,v in enumerate(g.nodes) if v['actor']>=0}
 class Cached:
  policy_digest=old['quantized_conditional_game_digest']
  def row(self,o,average=False):
   key=tuple(tuple(h) for h in o.history)
   if key not in hist or tuple(o.board)!=tuple(g.board):raise MissingResponse('explicit cached-subgame scope only')
   return [x/Q for x in tables[hist[key]][lookup[tuple(o.own)]]]
 base=Cached();base.rules=rules;completed=n.Policy(base,NativeGame([100,100]),native=native);newtables,_,_=g.policy(completed,Q,prior_mode='intervened');before=[];after=[]
 for owner in [0,1]:before.append(g.bound(tables,ranges,Q,owner));after.append(g.bound(newtables,ranges,Q,owner))
 err=old['transfer']['original_BR_transfer_error_upper'];beforelo=r.down(r.lower_sum(v['BR_interval'][0] for v in before)-r.upper_sum(err));afterhi=r.upper_sum([*(v['BR_interval'][1] for v in after),*err]);gain=r.down(beforelo-afterhi)
 # Full recipe identity only; no claim that this partial cache is a full policy.
 reference=SimpleNamespace(policy_digest=payload['original_digest'],rules=rules)
 identity=n.Policy(reference,NativeGame([100,100]),native=native).policy_digest
 changed=sum(a!=b for k in tables for a,b in zip(tables[k],newtables[k]))
 result=dict(seed=seed,source_sha=sha(Path(__file__)),module_sha=sha(Path(n.__file__)),native_sha=sha(Path(native.__file__)),source_cached_game_sha=sha(folder/'counterfactual-game.json.gz'),full_source_recipe_digest=identity,full_model_instantiation='separate explicit --instantiate-full; not inferred from partial cache',changed_rows=changed,before=before,after=after,quantized_NC_before=r.upper_sum(v['BR_interval'][1] for v in before),quantized_NC_after=r.upper_sum(v['BR_interval'][1] for v in after),original_counterfactual_NC_after_upper=afterhi,original_counterfactual_NC_before_lower=beforelo,guaranteed_original_local_NC_decrease_lower=gain,transfer_error_reused_upper=err,projection_equivalence='eligible rows become exact pure-call before/after quantization; other rows unchanged, so previous uniform TV bounds remain conservative',global_relative_theorem='terminal dominance for every legal opponent strategy; ideal full HU zero-ante/rake chipEV NashConv nonincrease',full_root_native_BR_upper=None,formal_pass=0,CPU=time.process_time()-t)
 atomic(folder/'nut-completion.json',result);print(json.dumps({k:result[k] for k in ['seed','changed_rows','quantized_NC_before','quantized_NC_after','original_counterfactual_NC_after_upper','guaranteed_original_local_NC_decrease_lower','CPU']}),flush=True)
