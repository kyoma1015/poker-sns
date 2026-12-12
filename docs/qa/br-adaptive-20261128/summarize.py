import json,gzip,datetime,hashlib
from pathlib import Path
ROOT=Path('docs/qa/br-adaptive-20261128');rows=[]
for seed in (17120101,17120102):
 final=json.load(open(ROOT/str(seed)/'independent-final/result.json'));entry=dict(seed=seed,training={mode:json.load(open(ROOT/str(seed)/mode/'result.json')) for mode in ('control','reset','refined','support','warm')},final=final,precision={},coverage={})
 for mode in ('previous','warm'):
  report=next(r for r in final['reports'] if r['mode']==mode);pid=report['digest'];base=Path(f'docs/qa/cf-refinement-20261128/{seed}/independent-final') if mode=='previous' else ROOT/str(seed)/mode/'EV';cert=json.load(open(base/'169-context-EV.json'));extra=json.load(open(ROOT/str(seed)/mode/'EV/extra-EV.json'));assert cert['policy_digest']==extra['policy_digest']==pid
  cells={};folds={};undefined={}
  for ctx,data in cert['contexts'].items():
   undefined[ctx]=sum(r.get('status')=='UNKNOWN_ZERO_RANGE' for r in data['rows'].values())
   for h,r in data['rows'].items():
    if r.get('fold') and r['fold'].get('exact'):folds[(ctx,h,0)]=r['fold']
    if r.get('jam') and r['jam'].get('proposal_precision_pass'):cells[(ctx,h,102)]=r['jam']
  if mode=='previous':
   old=json.load(open(base/'conditional-range-EV.json'));assert old['policy_digest']==pid
   for h,r in old['rows'].items():
    if r.get('proposal_precision_pass'):cells[('vs_3bet10p5',h,102)]=r
  for ctx,data in extra['contexts'].items():
   for h,r in data.get('all169_fold',{}).items():
    if r.get('exact'):folds[(ctx,h,0)]=r
   for h,r in data['rows'].items():
    if r.get('proposal_precision_pass'):cells[(ctx,h,r.get('action',1 if ctx=='call_vs_4bet_jam' else 102))]=r
  entry['precision'][mode]=dict(policy_digest=pid,exact_fold_cells=len(folds),proposal_jam_cells=sum(k[2]==102 for k in cells),proposal_call_cells=sum(k[2]==1 for k in cells),nonfold_proposal_union=len(cells),undefined_ranges=undefined,Call_halfwidths={h:r.get('halfwidth') for h,r in extra['contexts']['call_vs_4bet_jam']['rows'].items()},formal_precision_cells=0)
 for report in final['reports']:
  c=report['baseline_features']['3'];n=c['queries'];entry['coverage'][report['mode']]=dict(queries=n,child_average_pct=100*c['child_A']/n,child_regret_pct=100*c['child_R']/n,parent_average_pct=100*c['parent_A']/n,parent_regret_pct=100*c['parent_R']/n,total_average_pct=100*(c['child_A']+c['parent_A'])/n,total_regret_pct=100*(c['child_R']+c['parent_R'])/n,parent_delegations=n-c['child_indexed'],parent_uniform=c['parent_uniform'],new_feature_queries=c['new_feature_queries'],new_feature_average=c['new_feature_A'],new_feature_regret=c['new_feature_R'],new_public_queries=c['new_public_queries'],new_public_average=c['new_public_A'],new_public_regret=c['new_public_R'],new_public_CF=c['new_public_CF'])
 entry['reader']=json.load(open(ROOT/str(seed)/'warm/added-size-169.json'));entry['reader_oracle']=json.load(open(ROOT/str(seed)/'warm/added-size-oracle.json'))
 freqs=json.loads(gzip.decompress((ROOT/str(seed)/'warm/EV/169-frequencies-final.json.gz').read_bytes()));assert freqs['policy_digest']==next(r['digest'] for r in final['reports'] if r['mode']=='warm');rfi=freqs['contexts']['rfi'];entry['new_size_active_RFI_classes']=sum(r['frequency'][r['actions'].index(11)]>0 for r in rfi.values());entry['warm_checkpoint']=json.load(open(ROOT/str(seed)/'warm/last/receipt.json'));rows.append(entry)
report=dict(base='ca4b6075b4ef5b7ec1fef9cc679004793ba88224',timestamp_UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),rows=rows,formal_acceptance=0,previous_formal_acceptance=0,qualified_RFI=0,qualified_3bet=0,root_support=13,root_legal=99,omitted_root_raises=86,public_nodes=4436,full_native_BR_upper=None,full_native_NashConv_upper=None,chance_error_upper=None,abstraction_error_upper=None,continuation_error_full_target=None,omitted_size_error_upper=None,ordinary_registry_admission=False,final_native_seed=17170401,final_worlds_per_seed=32768,independent_from_training_selection=True,final_data_never_selects_future=True)
(ROOT/'summary.json').write_text(json.dumps(report,indent=2))
for r in rows:
 print(r['seed'],'NC',[(k,round(v['fine']['NashConv_bb'],6)) for k,v in r['final']['finite'].items()]);print('EV',r['precision'],'RFI4.5active',r['new_size_active_RFI_classes'])
