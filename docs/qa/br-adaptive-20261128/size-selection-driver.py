import json,time,gc
from pathlib import Path
from gto.qualification import cf_refine_study as study
from gto.qualification.policy import legal
from gto.qualification.native_mccfr import betting
from gto.qualification.sparse_study import samples,rb_value,Force
from gto.qualification.action_native import interval
from gto.native.training import NativeGame
from gto.qualification.evaluate import atomic
for seed in (17120101,17120102):
 q,parent,meta,rules,native,m=study.make(seed);p=parent.p;actions=sorted(set(legal(betting(rules)))-set(q.nodes[0]['native_actions']));rows={a:[] for a in actions};tick=time.process_time()
 for deck,tape in samples(17170151+seed,1024):
  base=rb_value(p,native,NativeGame([100,100]),deck,tape,m)
  for a in actions:rows[a].append(rb_value(Force(p,a),native,NativeGame([100,100]),deck,tape,m)-base)
 table=[dict(action=a,**interval(v,-100,100,.001/(2*99))) for a,v in rows.items()]
 table.sort(key=lambda x:x['mean'],reverse=True)
 atomic(Path(f'docs/qa/br-adaptive-20261128/{seed}/size-selection.json'),dict(selection_only=True,seed=17170151+seed,n=1024,CPU=time.process_time()-tick,root_support=q.nodes[0]['native_actions'],rows=table,residuals=[dict(action=r['action'],CF_residual=max(0,r['mean']),definition='native paired root-deviation gain proxy, NOT exact CF residual or error bound') for r in table],full_native_BR_upper=None));print(seed,table[:3],flush=True);del q,parent,p;gc.collect()
