"""Separate exact-SHA, GET-only nonterminal pilot, dormant until owner approval.
Uses existing approved snapshot transport scope; cannot run old52 tasks or learn.
"""
import json,os,shutil,subprocess,sys,tempfile,time,resource,signal
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from gto.qualification import approved_readonly_eval as previous,draft_storage_gate as gate,readonly_privacy_audit as privacy
from gto.qualification.exact_draft_get import ExactDraftGET
from gto.qualification import nonterminal_eval_plan as plan

def authorize(env):
    sha=env.get('GITHUB_SHA','')
    if (env.get('GITHUB_REPOSITORY')!=gate.REPO or env.get('GITHUB_EVENT_NAME') not in ('push','workflow_dispatch')
        or env.get('GITHUB_REF')!='refs/heads/codex/c-native-hand169-bridge-20261023'
        or len(sha)!=40 or any(c not in '0123456789abcdef' for c in sha)
        or env.get('GTO_PR120_APPROVED_NONTERMINAL_SHA')!=sha
        or env.get('GTO_PR120_APPROVED_READ_SHA')==sha
        or env.get('GTO_PR120_APPROVED_LEARNING_SHA')==sha or not env.get('GH_TOKEN')):
        raise gate.Blocked('separate exact SHA nonterminal read approval; no old tasks or learning')

class ReadOnlyTransport(ExactDraftGET):
    def __init__(self):
        authorize(os.environ);pin,_,_=privacy.pinned();super().__init__(pin['assets'])

def offline_process(argv,env):
    """Kill this new isolated process GROUP on timeout, including fork units."""
    child=subprocess.Popen(argv,env=env,start_new_session=True)
    try:
        child.communicate(timeout=1200)
        if child.returncode:raise gate.Blocked('offline nonterminal evaluation failed')
    except BaseException:
        # Only the newly created session, never a shared runner process group.
        try:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        child.wait()
        raise

def run(seed):
    authorize(os.environ);plan.units(seed)
    if shutil.disk_usage(tempfile.gettempdir()).free<4*1024**3:raise gate.Blocked('isolated restore workspace >=4GiB required')
    client=ReadOnlyTransport();meta=client.metadata();planned=previous.inventory_guard(meta,os.environ,seed)
    # Same full current-inventory anonymous receipts; no new access/probe assets.
    with tempfile.TemporaryDirectory(prefix='gto-nonterminal-read-') as tmp:
        wall=time.monotonic();cpu=time.process_time()
        for record,asset in planned:
            with (Path(tmp)/record['filename']).open('xb+') as out:client.download(asset,out.fileno())
        print('NONTERMINAL_TRANSPORT='+json.dumps(dict(seed=seed,download_wall_seconds=time.monotonic()-wall,
              download_cpu_seconds=time.process_time()-cpu,bytes=sum(r['size'] for r,_ in planned),
              snapshot_writes=0,uploaded_assets=0)),flush=True)
        env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
        offline_process([sys.executable,'-I',str(Path(__file__).resolve()),'--offline',tmp,str(seed)],env)
        previous.inventory_guard(client.metadata(),os.environ,seed)

def offline(folder,seed):
    if any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN')):raise gate.Blocked('credential-free evaluator required')
    def audit(event,args):
        if event.startswith('socket.') and event!='socket.__new__':raise PermissionError('offline evaluator network disabled')
    sys.addaudithook(audit)
    from gto.qualification.latest_frozen_receipt import evaluate
    wall=time.monotonic();cpu=time.process_time()
    report=evaluate(folder,seed,context='all',labels=(),n=0,max_paths=0,nonterminal_only=True)
    e=report['evaluation'];receipt=e['nonterminal']
    if (not report['latest']['actual_restore_verified'] or not e['optimizer_unchanged']
        or receipt['policy_digest']!=plan.DIGESTS[seed] or receipt['plan_SHA']!=plan.identity()):
        raise gate.Blocked('actual selected snapshot and new plan identity required')
    from gto.qualification.nonterminal_live_eval import require_publishable
    require_publishable(receipt)
    receipt.update(actual_restore_verified=True,total_parent_cpu_seconds=time.process_time()-cpu,
                   total_offline_wall_seconds=time.monotonic()-wall,parent_peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    print('APPROVED_NONTERMINAL='+json.dumps(receipt,sort_keys=True,allow_nan=False),flush=True)

def offline_main(folder,seed):
    from gto.qualification.nonterminal_live_eval import IntegrityFailure
    try:
        offline(folder,seed)
    except IntegrityFailure as error:
        print('NONTERMINAL_ABORT='+json.dumps(dict(seed=seed,status='INTEGRITY_FAILURE',
              verification_phase=error.phase),sort_keys=True),flush=True)
        return 2
    return 0

if __name__=='__main__':
    if len(sys.argv)==4 and sys.argv[1]=='--offline':raise SystemExit(offline_main(sys.argv[2],int(sys.argv[3])))
    elif len(sys.argv)==2:run(int(sys.argv[1]))
    else:raise SystemExit('explicit seed only; old fixed task selector forbidden')
