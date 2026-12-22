import argparse,gc,json,time,resource
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from gto.qualification import warm_response as w,stream_numeric as s,cf_refine as cf,public_stream_batch as chance,river_frontier as river
from gto.qualification.evaluate import atomic
from gto.qualification.policy import sha
A=argparse.ArgumentParser();A.add_argument('--seed',type=int,required=True);seed=A.parse_args().seed
out=Path('docs/qa/storage-bound-20261205')/str(seed);out.mkdir(exist_ok=True);t=time.monotonic();q,parent,rng,rules,native,m,state=w.restore(seed,'best');setup=time.monotonic()-t
assert {f:s.array_sha(getattr(q,f)) for f in s.FIELDS}==state['best']['array_hashes'];print(json.dumps({'seed':seed,'selected_restored':True,'setup':setup}),flush=True)
if seed==17120102 and not (out/'existing-numeric-replay.json').exists():
 zero=SimpleNamespace(lib=q.lib,nodes=q.nodes,keys=[None if n['actor']<0 else [] for n in q.nodes],base=[0]*len(q.nodes),R=np.zeros(0),A=np.zeros(0),prior=np.zeros(0),visits=np.zeros(0,dtype=np.uint16))
 folder=Path(f'docs/qa/release-path-20261203/{seed}/final/batch-numeric');t=time.monotonic();actual,meta,rr=s.restore(folder,zero);restore_wall=time.monotonic()-t
 cp=json.load(open(f'docs/qa/release-path-20261203/{seed}/batch/checkpoint.json'));assert {f:s.array_sha(getattr(actual,f)) for f in s.FIELDS}==cp['array_hashes'];expected=json.load(open(f'docs/qa/release-path-20261203/{seed}/final/batch.json'));draw=rr.getrandbits(64);assert draw==expected['next_draw'];n=cf.next_bank(actual,chance.catalog(actual.lib,draw),parent);n.step();assert {f:s.array_sha(getattr(n,f)) for f in s.FIELDS}==expected['next_array_hashes'];del n,actual,zero;gc.collect()
 atomic(out/'existing-numeric-replay.json',dict(seed=seed,source_actual_numeric_shards=str(folder),actual_original_bytes_LOCAL_only=True,array_t=meta['t'],selected_checkpoint_t=q.t,not_the_same_checkpoint=True,selected_recipe_SHA_match=True,all4_existing_numeric_SHA_match=True,nextstep_all4_and_RNG_exact=True,restore_wall=restore_wall,setup_wall=setup,new_numeric_not_saved='32MiB safety reserve would be violated; no large learning',formal_pass=0))
 print(json.dumps({'seed':seed,'original_LOCAL_numeric_nextstep_exact':True,'restore_wall':restore_wall}),flush=True)
# Actual conditional native frontier, not initial-deal chance/action closure.
p=w.policy(q,parent,seed,state['best']['draws'],state['best']['mode']);board=[0,5,10,15,20];g=river.River(rules,native,board);t=time.process_time();tables,ranges,Q=g.policy(p,1024,prior_mode='intervened')
rows=[]
for owner in (0,1):
 curve=[g.bound(tables,ranges,Q,owner,g.nodes[0]['children']),g.bound(tables,ranges,Q,owner)]
 assert curve[0]['BR_interval'][0]<=curve[1]['BR_interval'][0]+1e-12 and curve[0]['BR_interval'][1]>=curve[1]['BR_interval'][1]-1e-12
 rows.append(dict(owner=owner,curve=curve))
transfer=g.transfer(ranges)
for row in rows:
 owner=row['owner'];full=row['curve'][-1];row['original_counterfactual_BR_upper']=river.upper_sum([full['BR_interval'][1],transfer['original_BR_transfer_error_upper'][owner]])
payload=dict(range_law='explicit do(prefix): uniform private pairs conditioned only on public board; NOT actual history conditional EV',board=board,private_hands=g.hands,integer_ranges=ranges,policy_counts=tables,Q=Q,history=g.root.history,original_digest=p.policy_digest)
from gto.qualification.variance_study import compressed
compressed(out/'counterfactual-game.json.gz',payload)
atomic(out/'counterfactual-BR.json',dict(seed=seed,source_sha=sha(Path(__file__)),game_payload_sha=sha(out/'counterfactual-game.json.gz'),original_policy_digest=p.policy_digest,quantized_conditional_game_digest=river.digest(payload),declared_policy='exact integer counts/Q; explicitly intervened prefix, uniform private pairs conditional on board; NOT actual history conditional EV',nodes=len(g.nodes),hands=g.H,legal_private_pairs=g.H*990,owner_results=rows,CPU=time.process_time()-t,transfer=transfer,original_counterfactual_NC_upper=river.upper_sum(row['original_counterfactual_BR_upper'] for row in rows),river_source_sha=sha(Path(river.__file__)),full_root_native_BR_upper=None,full_root_error_factors={k:None for k in ['root_chance','omitted84raises','abstract_continuation','quantization_transfer']},formal_pass=0,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024))
print(json.dumps({'seed':seed,'conditional_fulllegal_BR':[x['curve'][-1]['BR_interval'] for x in rows],'CPU':time.process_time()-t}),flush=True)
