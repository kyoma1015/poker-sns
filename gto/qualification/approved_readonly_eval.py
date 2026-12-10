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

class ReadOnlyTransport(old.Transport):
    def __init__(self):
        authorize(os.environ);super().__init__()
    def request(self,url,*,method='GET',data=None,length=None,accept='application/vnd.github+json'):
        if method!='GET' or data is not None or length is not None or not url.startswith('https://api.github.com/repos/'+gate.REPO+'/releases/'):
            raise gate.Blocked('read-only approved release GET')
        return super().request(url,method='GET',accept=accept)
    def upload(self,*args,**kwargs):
        raise gate.Blocked('read-only worker cannot publish assets')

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
    if context not in ('all','rfi','vs_open3p5','vs_3bet10p5'):
        raise gate.Blocked('bounded declared original policy evaluation')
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
    from gto.qualification.frozen_original_eval import evaluation_contexts
    labels=['AA','AQs','72o'];contexts=evaluation_contexts(context)
    report=evaluate(folder,seed,context=context,labels=labels,n=2,max_paths=3000,
                    jam_n=2**25,jam_max_samples=len(contexts)*len(labels)*2**25,br_n=16,br_expansions=800,br_edges=20000)
    ev=report['evaluation'];jam=ev['jam_ev'];rows=ev['action_ev']['contexts']
    print('APPROVED_READONLY_EVAL='+json.dumps(dict(seed=seed,context=context,latest=report['latest'],
        original_policy_digest=ev['selected_policy_digest'],arrays_RNG_unchanged=ev['optimizer_unchanged'],
        action_cells=sum(len(r['EVs'] or {}) for ctx in rows.values() for r in ctx['rows'].values()),jam_samples=jam['samples'],
        context_counts={name:dict(actions=len(ctx['legal_actions']),evaluated_classes=sum(r['EVs'] is not None for r in ctx['rows'].values()),
            precision_cells=sum(x['proposal_precision_pass'] for r in ctx['rows'].values() for x in (r['EVs'] or {}).values()),
            jam_precision=jam['contexts'][name]['precision_cells'],
            jam_max_halfwidth=max((r['halfwidth'] for r in jam['contexts'][name]['rows'].values() if 'halfwidth' in r),default=None)) for name,ctx in rows.items()},
        jam_precision_cells=jam['precision_cells'],BR_gain_upper=[b['gain_upper'] for b in ev['br']],
        learning_updates=0,uploaded_assets=0,formal_pass=False),sort_keys=True),flush=True)

if __name__=='__main__':
    # Isolated Python -I removes the checkout from import path. The guarded
    # child entrypoint is invoked via an explicit absolute script location.
    if len(sys.argv)==5 and sys.argv[1]=='--offline':
        offline(sys.argv[2],int(sys.argv[3]),sys.argv[4])
    elif len(sys.argv)==3:
        run(int(sys.argv[1]),sys.argv[2])
    else:raise SystemExit('explicit seed/context required')
