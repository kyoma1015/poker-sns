import json,subprocess
from pathlib import Path
root=Path('docs/qa/br-adaptive-20261128');records=[]
def meta(p):return json.loads(subprocess.check_output(['zstd','-q','-d','-c',str(p)]))
def sig(n):return n['round'],n['actor'],tuple(map(tuple,n.get('native_prefix',[])))
for seed in (17120101,17120102):
 old=meta(Path(f'docs/qa/public-stream-final-20261127/{seed}/t64/identity.json.zst'));new=meta(root/str(seed)/'warm/last/identity.json.zst');by={sig(n):k for k,n in enumerate(new['nodes']) if n['actor']>=0};mapping={j:by[sig(n)] for j,n in enumerate(old['nodes']) if n['actor']>=0};assert len(set(mapping.values()))==len(mapping)
 for j,k in mapping.items():
  keys=old['layout']['keysets'][old['layout']['node_keyset'][j]];target=new['layout']['keysets'][new['layout']['node_keyset'][k]];expected=[[code,[[mapping[a],feature] for a,feature in memory]] for code,memory in keys];assert target[:len(expected)]==expected,(seed,j,k);assert set(old['nodes'][j]['native_actions'])<=set(new['nodes'][k]['native_actions'])
 records.append(dict(seed=seed,shared_nodes=len(mapping),all_old_history_action_and_key_prefix_exact=True,old_nodes=len(old['nodes']),new_nodes=len(new['nodes'])))
(root/'alignment-audit.json').write_text(json.dumps(records,indent=2));print(records)
