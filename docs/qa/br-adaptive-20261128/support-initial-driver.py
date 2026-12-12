import json,gc,time
from pathlib import Path
from gto.qualification import cf_refine_study as old,cf_refine as cf,br_support as support,adaptive_support
from gto.qualification.sparse_study import samples,rb_value
from gto.native.training import NativeGame
from gto.qualification.evaluate import atomic
for seed in (17120101,17120102):
 original,parent,meta,rules,native,m=old.make(seed);base=parent.p;res=json.load(open(f'docs/qa/br-adaptive-20261128/{seed}/size-selection.json'))['residuals'];nodes,receipt=adaptive_support.expand(rules,original.nodes[0]['native_actions'],res,max_new=1,max_nodes=6000,downstream=(23,));q,teacher=support.expand(original,nodes,parent);p=cf.Policy(q,teacher,dict(stage='initial'));parent.slim();del original;gc.collect();diff=[]
 for deck,tape in samples(17170251,128):diff.append(rb_value(p,native,NativeGame([100,100]),deck,tape,m)-rb_value(base,native,NativeGame([100,100]),deck,tape,m))
 assert max(map(abs,diff))<1e-10
 atomic(Path(f'docs/qa/br-adaptive-20261128/{seed}/support-initial-native.json'),dict(n=128,seed=17170251,max_absolute_EV_difference=max(map(abs,diff)),initial_onpolicy_native_equal=True,support=receipt,scope='on-policy equality only; counterfactual new branches intentionally have explicit unlearned uniform priors, not safety evidence'));print(seed,'initial PASS',flush=True);del q,parent,p,base,teacher;gc.collect()
