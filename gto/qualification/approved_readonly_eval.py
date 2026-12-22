"""Dormant read-only adapter for the existing approved Draft transport.

NOT activated by isolated CI. Requires a separate explicit read SHA approval
on the existing dedicated branch and same-workflow all-asset privacy proof.
No POST, PUT, upload, release edit, training or artifact publication.
"""
import json,os,shutil,subprocess,sys,tempfile
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from gto.qualification import draft_storage_gate as gate, snapshot_worker as old
from gto.qualification.latest_frozen_receipt import LATEST
from gto.qualification import readonly_privacy_audit as privacy
from gto.qualification.frozen_original_eval import PLAN

def authorize(env):
    sha=env.get('GITHUB_SHA','')
    if (env.get('GITHUB_REPOSITORY')!=gate.REPO or env.get('GITHUB_EVENT_NAME')!='push'
        or env.get('GITHUB_REF')!='refs/heads/codex/c-native-hand169-bridge-20261023'
        or len(sha)!=40 or any(c not in '0123456789abcdef' for c in sha)
        or env.get('GTO_PR120_APPROVED_READ_SHA')!=sha
        or env.get('GTO_PR120_APPROVED_LEARNING_SHA')==sha):
        raise gate.Blocked('exact dedicated-branch read-only SHA approval required')
    if not env.get('GH_TOKEN'):
        raise gate.Blocked('existing authorized read credential required')

from gto.qualification.exact_draft_get import ExactDraftGET

class ReadOnlyTransport(ExactDraftGET):
    def __init__(self):
        authorize(os.environ)
        pin,_,_=privacy.pinned()
        super().__init__(pin['assets'])

def inputs(seed):
    if seed not in gate.SEEDS:raise gate.Blocked('approved seed only')
    plan=json.loads(PLAN.read_text())
    if plan['draft_release_ID']!=old.RID or plan['release_draft'] is not True:
        raise gate.Blocked('exact draft restore plan')
    row=next(x for x in plan['seeds'] if x['seed']==seed)
    result=[]
    for r in row['numeric_restore_order']+[row['policy_creator_source']]:
        result.append(dict(id=r['id'],size=r['size'],digest=r['digest'],filename=r['name'],expected_name=r['name']))
    r=row['report_asset'];result.append(dict(id=r['id'],size=r['bytes'],digest='sha256:'+r['SHA'],filename=str(r['id'])+'.json'))
    for kind,(rid,size,sha) in LATEST[seed].items():
        suffix='.py' if kind=='source' else '.json'
        result.append(dict(id=rid,size=size,digest='sha256:'+sha,filename=str(rid)+suffix))
    if len({r['id'] for r in result})!=len(result) or sum(r['size'] for r in result)>gate.PER_SEED:
        raise gate.Blocked('bounded unique read inputs')
    return result

def inventory_guard(meta,env,seed):
    gate.release(meta,approved_id=old.RID,target=old.TARGET)
    receipts=[json.loads(env[f'READONLY_PRIVACY_RECEIPTS_{i}']) for i in range(gate.SHARDS)]
    combined=privacy.combined(receipts,meta['assets'])
    by_id={a['id']:a for a in meta['assets']}
    if len(combined)!=len(by_id) or len(by_id)!=len(meta['assets']):
        raise gate.Blocked('all current privacy receipts required')
    totals={s:sum(a['size'] for a in meta['assets'] if a['name'].startswith(f'seed-{s}-')) for s in gate.SEEDS}
    if max(totals.values())>gate.PER_SEED or sum(a['size'] for a in meta['assets'])>gate.TOTAL:
        raise gate.Blocked('owner storage caps')
    plan=inputs(seed)
    for r in plan:
        a=by_id.get(r['id'])
        if (a is None or any(a[k]!=r[k] for k in ('id','size','digest'))
            or not a['name'].startswith(f'seed-{seed}-')
            or ('expected_name' in r and a['name']!=r['expected_name'])
            or a['url']!=f'https://api.github.com/repos/{gate.REPO}/releases/assets/{a["id"]}'):
            raise gate.Blocked('exact approved asset identity')
    return [(r,by_id[r['id']]) for r in plan]

def run(seed,context):
    authorize(os.environ)
    from gto.qualification.fixed_eval_plan import unit
    # Retire the completed initial evaluation from the remote entrypoint.
    # This approved program accepts only the new finite disjoint task set.
    unit(seed,context)
    if shutil.disk_usage(tempfile.gettempdir()).free<4*1024**3:
        raise gate.Blocked('temporary read/restore workspace')
    client=ReadOnlyTransport();meta=client.metadata()
    planned=inventory_guard(meta,os.environ,seed)
    # First re-read only the existing harmless probe, never create one.
    proof=next(a for a in meta['assets'] if a['id']==839072629)
    fd=os.memfd_create('read-only-existing-probe',os.MFD_CLOEXEC)
    try:
        if client.download(proof,fd)!='227c800350da4a82c5b92bda3bef83a0dbd515cebc31e68d544d4a35a13c7215':
            raise gate.Blocked('existing probe readback SHA')
    finally:os.close(fd)
    print('READONLY_LIVE_INVENTORY='+json.dumps(dict(count=len(meta['assets']),
        bytes=sum(a['size'] for a in meta['assets']),probe_SHA_exact=True,
        all_asset_privacy_exact=True),sort_keys=True),flush=True)
    with tempfile.TemporaryDirectory(prefix='gto-approved-read-') as tmp:
        folder=Path(tmp)
        for record,asset in planned:
            with (folder/record['filename']).open('xb+') as out:
                client.download(asset,out.fileno())
        # Existing credential is not passed to evaluation. Only a fixed
        # aggregate receipt appears in logs. No checkpoint is republished.
        env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
        subprocess.run([sys.executable,'-I',str(Path(__file__).resolve()),'--offline',tmp,str(seed),context],
                       env=env,check=True)
        inventory_guard(client.metadata(),os.environ,seed)

def offline(folder,seed,context):
    from gto.qualification.latest_frozen_receipt import evaluate
    if any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN')):
        raise gate.Blocked('credential-free evaluation process')
    def audit(event,args):
        if event.startswith('socket.') and event!='socket.__new__':
            raise PermissionError('evaluation network disabled')
    sys.addaudithook(audit)
    from gto.qualification.fixed_eval_plan import unit
    expected=unit(seed,context)
    report=evaluate(folder,seed,context='all',labels=(),n=0,max_paths=0,fixed_task=context)
    ev=report['evaluation'];receipt=ev['fixed_unit']
    if (receipt['seed']!=seed or receipt['task']!=context or receipt['policy_digest']!=expected['policy_digest']
        or ev['optimizer_unchanged'] is not True or report['latest']['actual_restore_verified'] is not True):
        raise gate.Blocked('fixed unit restore and identity proof')
    print('APPROVED_FIXED_UNIT='+json.dumps(dict(receipt,actual_restore_verified=True,
        arrays_RNG_unchanged=True,uploaded_assets=0),sort_keys=True,allow_nan=False),flush=True)

if __name__=='__main__':
    # Isolated Python -I removes the checkout from import path. The guarded
    # child entrypoint is invoked via an explicit absolute script location.
    if len(sys.argv)==5 and sys.argv[1]=='--offline':
        offline(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif len(sys.argv)==3:
        run(int(sys.argv[1]),sys.argv[2])
    else:raise SystemExit('explicit seed/context required')
