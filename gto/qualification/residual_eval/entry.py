"""Dormant exact-SHA residual adapter; no transport or automatic evaluation.

Caller must separately authorize a new commit and supply a verified restored
input folder. This module cannot fetch/write assets or emit APPROVED success.
An authorized outer transport must still validate final live inventory.
"""
import hashlib,json,os,resource,sys
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from gto.qualification import draft_storage_gate as gate
from gto.qualification import latest_frozen_receipt as latest
from gto.qualification import approved_nonterminal_eval as capture
from gto.qualification.nonterminal_eval_plan import DIGESTS
from gto.qualification.residual_eval import failure_diagnostic as diagnostic,wire,estimator_plan

MARKER='RESIDUAL_STAGED='
MAX_SECONDS=900
# Separate fixed-plan experiment. The exact-SHA approval gate below is unchanged.
# Historical baseline receipts must still be validated against their execution SHA.
RESIDUAL_ESTIMATOR=estimator_plan.FRONTIER_RB
RESIDUAL_PLAN=estimator_plan.BOARD_COMPLEMENT

def authorize(env):
    sha=env.get('GITHUB_SHA','')
    if (env.get('GITHUB_REPOSITORY')!=gate.REPO or env.get('GITHUB_REF')!='refs/heads/codex/c-native-hand169-bridge-20261023'
        or env.get('GITHUB_EVENT_NAME') not in ('push','workflow_dispatch')
        or len(sha)!=40 or any(c not in '0123456789abcdef' for c in sha)
        or env.get('GTO_PR120_APPROVED_RESIDUAL_SHA')!=sha
        or any(env.get(k)==sha for k in ('GTO_PR120_APPROVED_NONTERMINAL_SHA','GTO_PR120_APPROVED_READ_SHA','GTO_PR120_APPROVED_LEARNING_SHA'))):
        raise gate.Blocked('new separate exact-SHA residual evaluation approval required')
    return sha

def source_pins():
    root=Path(__file__).resolve().parents[3]
    files=[];seen=set()
    for directory,dirs,names in os.walk(root/'gto',followlinks=True):
        resolved=Path(directory).resolve()
        if resolved in seen:dirs[:]=[];continue
        seen.add(resolved)
        files.extend(Path(directory)/n for n in names if Path(n).suffix in ('.py','.cc','.h'))
    files.sort()
    files.append(root/'gto/qualification/snapshot_build_pins.json')
    return {str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest() for p in files}

def _safe_shape(value):
    forbidden={'R','A','prior','visits','rng','selected_rng','own','opponent','holes','deck','parts','private_pairs','raw_arrays'}
    if isinstance(value,dict):
        if forbidden.intersection(value):raise gate.Blocked('private state cannot appear in residual output')
        for v in value.values():_safe_shape(v)
    elif isinstance(value,list):
        for v in value:_safe_shape(v)

def worker(folder,seed,sha):
    if seed not in DIGESTS or len(sha)!=40 or any(c not in '0123456789abcdef' for c in sha):raise gate.Blocked('explicit frozen seed and execution identity')
    if any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN')):raise gate.Blocked('credential-free residual worker only')
    # One inherited logical CPU for the offline process and its fork/subprocess
    # descendants. With absolute900s wall this bounds scheduled offline CPU by
    # 900 core-seconds (outer transport/controller excluded). No host-wide claim.
    cpus=os.sched_getaffinity(0)
    if not cpus:raise gate.Blocked('offline CPU affinity unavailable')
    os.sched_setaffinity(0,{min(cpus)})
    _,hard=resource.getrlimit(resource.RLIMIT_CPU)
    limit=180 if hard==resource.RLIM_INFINITY else min(180,hard)
    resource.setrlimit(resource.RLIMIT_CPU,(limit,limit))
    def audit(event,args):
        if event.startswith('socket.') and event!='socket.__new__':raise PermissionError('offline residual network disabled')
    sys.addaudithook(audit)
    pins=source_pins()
    report=latest.evaluate(folder,seed,context='all',labels=(),n=0,max_paths=0,residual_only=True,residual_estimator=RESIDUAL_ESTIMATOR,residual_plan=RESIDUAL_PLAN)
    e=report['evaluation'];r=e['residual']
    if not report['latest']['actual_restore_verified'] or not e['optimizer_unchanged'] or e['selected_policy_digest']!=DIGESTS[seed]:raise gate.Blocked('actual selected snapshot witness required')
    if source_pins()!=pins:raise gate.Blocked('residual source changed')
    if len(os.sched_getaffinity(0))!=1:raise gate.Blocked('offline CPU affinity changed')
    _safe_shape(r)
    frame=dict(schema='uncommitted-residual-v1',seed=seed,execution_commit=sha,policy_digest=DIGESTS[seed],
        source_sha256=pins,actual_restore_verified=True,optimizer_unchanged=True,
        final_inventory_verified=False,formal_pass=False,receipt=r)
    print(MARKER+encode_frame(frame),flush=True)

def validate_staged_receipt(receipt,seed,*,expected_provider_source,expected_estimator='raw',expected_plan_name='call-v1'):
    """Restore metrics belong to the wrapper, not the strict live schema."""
    from gto.qualification.residual_eval.live import validate_receipt
    if not isinstance(receipt,dict):raise ValueError('staged receipt object required')
    live_receipt=dict(receipt)
    timings=live_receipt.pop('restore_timings',None)
    scope='pinned source/native/numeric/fallback restore and actual arrays/RNG/digest proof'
    if not isinstance(timings,dict) or set(timings)!={'setup_cpu_seconds','setup_wall_seconds','setup_scope'} or timings['setup_scope']!=scope:
        raise ValueError('exact restore timing aggregate required')
    import math
    for key,limit in (('setup_cpu_seconds',180),('setup_wall_seconds',900)):
        value=timings[key]
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=limit:
            raise ValueError('finite bounded restore timing required')
    return validate_receipt(live_receipt,seed,expected_provider_source=expected_provider_source,expected_estimator=expected_estimator,expected_plan_name=expected_plan_name)


def encode_frame(frame):
    # Reserve room for the independently verified restore line and newline.
    return wire.pack(frame,limit=wire.MAX_WIRE-4096).decode('utf-8')


def decode(data,seed,sha,pins,*,expected_estimator='raw',expected_plan_name='call-v1'):
    if len(data)>wire.MAX_WIRE:raise gate.Blocked('bounded residual aggregate required')
    frames=[];phase="stream"
    try:
        for line in data.decode('utf8').splitlines():
            if line.startswith(MARKER):frames.append(wire.unpack(line[len(MARKER):].encode('utf-8'),limit=wire.MAX_WIRE-4096))
            elif line.startswith('READONLY_STAGE='):
                r=json.loads(line.split('=',1)[1])
                if r!=dict(seed=seed,policy_digest=DIGESTS[seed],stage='restore',array_rng_match=True,learning_updates=0,formal_pass=False):raise ValueError('stage mismatch')
            else:raise ValueError('unexpected residual worker stdout')
        if len(frames)!=1:raise ValueError('one committed frame required')
        r=frames[0];phase="frame_schema"
        if set(r)!={'schema','seed','execution_commit','policy_digest','source_sha256','actual_restore_verified','optimizer_unchanged','final_inventory_verified','formal_pass','receipt'}:raise ValueError('shape')
        phase='identity'
        if (r['schema']!='uncommitted-residual-v1' or r['seed']!=seed or r['execution_commit']!=sha or r['policy_digest']!=DIGESTS[seed]
            or r['source_sha256']!=pins or r['actual_restore_verified'] is not True or r['optimizer_unchanged'] is not True
            or r['final_inventory_verified'] is not False or r['formal_pass'] is not False):raise ValueError('proof')
        phase='receipt_contract'
        _safe_shape(r['receipt'])
        from gto.qualification import nut_completion
        provider=hashlib.sha256(Path(nut_completion.__file__).read_bytes()).hexdigest()
        validate_staged_receipt(r['receipt'],seed,expected_provider_source=provider,expected_estimator=expected_estimator,expected_plan_name=expected_plan_name)
        return r
    except (ValueError,KeyError,TypeError,UnicodeError):raise gate.Blocked('invalid uncommitted residual aggregate: '+phase) from None

def evaluate_folder(folder,seed,env=None):
    env=os.environ if env is None else env;sha=authorize(env)
    if seed not in DIGESTS:raise gate.Blocked('approved seed only')
    pins=source_pins()
    child_env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
    data=capture.offline_process([sys.executable,'-I',str(Path(__file__).resolve()),'--worker',str(folder),str(seed),sha],child_env,seconds=MAX_SECONDS,
        failure_summary=lambda data,code:diagnostic.summarize(data,code,seed=seed,digest=DIGESTS[seed]),max_capture=wire.MAX_WIRE)
    if authorize(env)!=sha or source_pins()!=pins:raise gate.Blocked('residual approval/source changed')
    return decode(data,seed,sha,pins,expected_estimator=RESIDUAL_ESTIMATOR,expected_plan_name=RESIDUAL_PLAN)

if __name__=='__main__':
    if len(sys.argv)==5 and sys.argv[1]=='--worker':
        try:worker(sys.argv[2],int(sys.argv[3]),sys.argv[4])
        except Exception as exc:
            report=exc.diagnostic if isinstance(exc,diagnostic.Failure) else diagnostic.record('restore_or_evaluate',category=diagnostic.kind(exc))
            print(diagnostic.MARKER+json.dumps(diagnostic.validate(report),sort_keys=True),flush=True)
            raise SystemExit(1) from None
    elif len(sys.argv)==4 and sys.argv[1]=='--capture':
        # Return only an uncommitted frame; never an APPROVED/registry receipt.
        print(MARKER+encode_frame(evaluate_folder(sys.argv[2],int(sys.argv[3]))),flush=True)
    else:raise SystemExit('explicit isolated --capture folder seed required; no automatic evaluation')
