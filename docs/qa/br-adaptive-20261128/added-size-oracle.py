import importlib.util,json,time,gc,resource
from pathlib import Path
import numpy as np
from gto.qualification import support_warm_study as warm,cf_refine as cf
from gto.qualification.native_mccfr import betting
from gto.qualification.policy import act,sha
from gto.qualification.public_response import observe
from gto.abstract import model
from gto.qualification.br_adaptive_final import Observe
from gto.qualification.sparse_study import samples,rb_value,Force
from gto.native.training import NativeGame
root=Path('docs/qa/br-adaptive-20261128');spec=importlib.util.spec_from_file_location('lazy_added_rows',root/'added-size-reader.py');reader=importlib.util.module_from_spec(spec);spec.loader.exec_module(reader)
for seed in (17120101,17120102):
 start=time.monotonic();q,parent,identity,rng,rules,native,m=warm.restore(seed);p=cf.Policy(q,parent,identity);restore=time.monotonic()-start;expected=next(r['digest'] for r in json.load(open(root/str(seed)/'independent-final/result.json'))['reports'] if r['mode']=='warm');assert p.policy_digest==expected
 small=reader.Reader(seed);maxerr=0.;count=0
 for name,prefix in [('vs_open4p5',[11]),('vs_3bet10p5_after4p5',[11,23])]:
  rows=small.rows(prefix);b=betting(rules)
  for action in prefix:act(b,action)
  for label,g in zip(model.CLASSES,model.classes()):
   o=observe(b,g[0],[]);actual=p.row(o,True);row=rows[label];table=dict(zip(row['actions'],row['frequency']));err=float(np.max(np.abs(np.asarray(actual)-np.asarray([table.get(a,0.) for a in o.actions]))));maxerr=max(maxerr,err);count+=1
 assert maxerr<1e-14
 wrapper=Observe(p);arm=Force(wrapper,11)
 for deck,tape in samples(17170601,2048):rb_value(arm,native,NativeGame([100,100]),deck,tape,m)
 datafile=root/str(seed)/'warm/added-size-169.json';data=json.loads(datafile.read_text());data['policy_digest']=p.policy_digest;data['full_native_row_oracle_max_error']=maxerr;datafile.write_text(json.dumps(data,indent=2))
 out=root/str(seed)/'warm/added-size-oracle.json';out.write_text(json.dumps(dict(policy_digest=p.policy_digest,rows=count,all169_each_context=True,max_absolute_frequency_error=maxerr,full_solver_restore_wall=restore,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,reader_source_sha=sha(root/'added-size-reader.py'),oracle_source_sha=sha(Path(__file__)),forced4p5_coverage_seed=17170601,forced4p5_coverage_worlds=2048,forced4p5_coverage=wrapper.counts,scope='exact research row extraction vs full native policy; not fresh solving or application E2E latency',formal_pass=0),indent=2));print(seed,count,maxerr,restore,flush=True);del q,parent,p,small;gc.collect()
