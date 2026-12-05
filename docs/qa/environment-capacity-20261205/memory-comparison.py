"""Separate-process, same-checkpoint comparison; no state mutation or output CP."""
import gzip,json,resource,subprocess,sys,time,types
from pathlib import Path
from gto.qualification import shared_snapshot as new
from gto.qualification.policy import sha
mode,seed=sys.argv[1],int(sys.argv[2])
path=Path(f'docs/qa/release-path-20261203/multiplayer/9max-{seed}/control.json.gz')
if mode=='before':
    source=subprocess.check_output(['git','show','7d5e55f48108328b89b1b3894297b100b9c10fcd:gto/qualification/shared_snapshot.py'])
    module=types.ModuleType('prior_loader');exec(compile(source,'prior_loader','exec'),module.__dict__);loader=module.load
else:loader=new.load
source_sha=__import__('hashlib').sha256(source).hexdigest() if mode=='before' else sha(Path(new.__file__))
before=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024;t=time.process_time();state=loader(path);cpu=time.process_time()-t
peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024
with gzip.open(path,'rt') as f:assert state==json.load(f)
print(json.dumps(dict(mode=mode,seed=seed,checkpoint_sha=sha(path),infosets=len(state['R']),load_CPU=cpu,
    baseline_RSS_bytes=before,peak_load_RSS_bytes=peak,referenced_storage_bytes=new.size(state),
    values_exact=True,numeric_precision_changed=False,loader_source_sha=source_sha,driver_source_sha=sha(Path(__file__)))))
