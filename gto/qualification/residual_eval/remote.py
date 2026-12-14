"""Dormant separately approved residual GET -> offline -> inventory commit.

No old52/new48 dispatch, optimizer, upload, release edit or approval-variable
mutation. A future exact RESIDUAL SHA approval is required before any live GET.
Only the final all-inventory-verified aggregate may emit APPROVED_RESIDUAL.
"""
import hashlib,json,os,shutil,sys,tempfile,urllib.request
from pathlib import Path
if __name__=='__main__':sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from gto.qualification import approved_readonly_eval as previous
from gto.qualification import exact_draft_get as transport,readonly_privacy_audit as privacy
from gto.qualification.residual_eval import entry

MARKER='APPROVED_RESIDUAL='

class ResidualGET(transport.ExactDraftGET):
    """Only new residual approval initializes credentials, never old init gates."""
    def __init__(self):
        entry.authorize(os.environ)
        token=os.environ.get('GH_TOKEN')
        if not token:raise entry.gate.Blocked('authorized Draft GET credential required')
        pin,_,_=privacy.pinned()
        base='https://api.github.com/repos/'+entry.gate.REPO+'/releases/'
        self.metadata_url=base+str(transport.old.RID)
        self.asset_urls={base+'assets/'+str(a['id']) for a in pin['assets']}
        if len(self.asset_urls)!=36:raise entry.gate.Blocked('exact36 pinned GET endpoints required')
        self.token=token;self.opener=urllib.request.build_opener(transport.old.NoRedirect())


def _checked_frame(frame,seed,sha,pins):
    """Same strict unpublished boundary after evaluation AND before final emit."""
    try:data=(entry.MARKER+json.dumps(frame,sort_keys=True,allow_nan=False)+'\n').encode()
    except (TypeError,ValueError,RecursionError):raise entry.gate.Blocked('invalid residual aggregate') from None
    return entry.decode(data,seed,sha,pins,expected_estimator=entry.RESIDUAL_ESTIMATOR,expected_plan_name=entry.RESIDUAL_PLAN)


def run(seed):
    env=os.environ;sha=entry.authorize(env)
    if type(seed) is not int or seed not in entry.DIGESTS:raise entry.gate.Blocked('explicit frozen residual seed only')
    if shutil.disk_usage(tempfile.gettempdir()).free<4*1024**3:raise entry.gate.Blocked('isolated residual restore requires4GiB temporary workspace')
    pins=entry.source_pins();client=ResidualGET()
    first=client.metadata();planned=previous.inventory_guard(first,env,seed)
    manifest=[dict(id=r['id'],size=r['size'],digest=r['digest'],filename=r['filename']) for r,_ in planned]
    with tempfile.TemporaryDirectory(prefix='gto-approved-residual-') as folder:
        for record,asset in planned:
            name=record['filename']
            if not isinstance(name,str) or Path(name).name!=name or name in ('.','..'):raise entry.gate.Blocked('pinned local basename only')
            with (Path(folder)/name).open('xb+') as out:
                if client.download(asset,out.fileno())!=record['digest'].removeprefix('sha256:'):raise entry.gate.Blocked('download readback SHA mismatch')
        # evaluate_folder launches a credential-free -I child with900s/1MiB
        # absolute process-group capture and validates its staged result.
        frame=entry.evaluate_folder(folder,seed,env)
        _checked_frame(frame,seed,sha,pins)
        last=client.metadata();last_planned=previous.inventory_guard(last,env,seed)
        last_manifest=[dict(id=r['id'],size=r['size'],digest=r['digest'],filename=r['filename']) for r,_ in last_planned]
        if last_manifest!=manifest or entry.authorize(env)!=sha or entry.source_pins()!=pins:raise entry.gate.Blocked('final inventory/approval/source identity changed')
        result=_checked_frame(frame,seed,sha,pins)
        result['final_inventory_verified']=True
        result['publication_commit']=dict(input_manifest_sha256=hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
            input_assets=len(manifest),input_bytes=sum(r['size'] for r in manifest),current_inventory_assets=len(last['assets']),
            current_inventory_bytes=sum(a['size'] for a in last['assets']),uploaded_assets=0,learning_updates=0)
        data=json.dumps(result,sort_keys=True,allow_nan=False)
        if len(data.encode())+len(MARKER)+1>entry.capture.MAX_CAPTURE:raise entry.gate.Blocked('final residual aggregate cap')
    print(MARKER+data,flush=True)
    return result


if __name__=='__main__':
    if len(sys.argv)!=2:raise SystemExit('explicit frozen seed only; residual read approval required')
    run(int(sys.argv[1]))
