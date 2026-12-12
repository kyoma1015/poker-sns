"""Approved same-Draft materialize/readback/isolated-restore worker.

Model graph is explicit; credential-bearing Transport is never passed to the
encoder. Child restore receives no job credential and rejects original repo IO,
network or compiler subprocesses. Original Cloud files are untouched.
"""
if __name__=='__main__':
    import sys
    from pathlib import Path
    sys.path.insert(0,str(Path(__file__).absolute().parents[2]))
import gc,hashlib,io,json,os,random,resource,shutil,subprocess,sys,time,urllib.request,urllib.error,urllib.parse
from pathlib import Path
import numpy as np
from gto.qualification import draft_storage_gate as gate,frozen_snapshot as bundle,stream_numeric as numeric
from gto.qualification.policy import sha
RID=470806129
TARGET='262f0ee5a16c292c8efd1dbd02ac2f2efc544ddf'

def emit(phase,**data):print('SNAPSHOT_PHASE='+json.dumps(dict(phase=phase,**data),sort_keys=True),flush=True)

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

class Transport:
    def __init__(self):
        if os.environ.get('GITHUB_REPOSITORY')!=gate.REPO or os.environ.get('GITHUB_EVENT_NAME')!='push' or os.environ.get('GITHUB_REF')!='refs/heads/codex/c-native-hand169-bridge-20261023':raise gate.Blocked('approved dedicated push runner only')
        self.token=os.environ['GH_TOKEN'];self.opener=urllib.request.build_opener(NoRedirect())
    def request(self,url,*,method='GET',data=None,length=None,accept='application/vnd.github+json'):
        parsed=urllib.parse.urlparse(url)
        allowed=(parsed.scheme=='https' and parsed.hostname in ('api.github.com','uploads.github.com') and parsed.path.startswith('/repos/'+gate.REPO+'/releases/'))
        if not allowed or method not in ('GET','POST'):raise gate.Blocked('approved release-only transport')
        headers={'Authorization':'Bearer '+self.token,'Accept':accept,'User-Agent':'Poker-ID-PR120-approved-snapshot'}
        if data is not None:headers.update({'Content-Type':'application/octet-stream','Content-Length':str(length)})
        try:return self.opener.open(urllib.request.Request(url,data=data,headers=headers,method=method),timeout=120)
        except urllib.error.HTTPError as error:
            if method=='GET' and error.code in (301,302,303,307,308):
                location=error.headers.get('Location','');p=urllib.parse.urlparse(location)
                if p.scheme!='https' or p.hostname not in ('release-assets.githubusercontent.com','objects.githubusercontent.com'):raise gate.Blocked('unexpected asset redirect') from None
                # Do not forward the bearer token to the signed asset URL.
                try:return urllib.request.urlopen(urllib.request.Request(location,headers={'User-Agent':'Poker-ID-PR120-approved-snapshot'}),timeout=120)
                except Exception:raise gate.Blocked('signed asset download failed; URL/credential not logged') from None
            raise gate.Blocked('approved release transport HTTP '+str(error.code)) from None
    def metadata(self):
        with self.request(f'https://api.github.com/repos/{gate.REPO}/releases/{RID}') as response:m=json.load(response)
        gate.release(m,approved_id=RID,target=TARGET);return m
    def download(self,asset,fd):
        h=hashlib.sha256();size=0
        with self.request(asset['url'],accept='application/octet-stream') as response:
            if response.status!=200:raise gate.Blocked('asset download status')
            while block:=response.read(1048576):
                size+=len(block)
                if size>asset['size'] or size>gate.PER_SEED:raise gate.Blocked('download byte cap')
                bundle.write_all(fd,block);h.update(block)
        if size!=asset['size'] or asset.get('digest')!='sha256:'+h.hexdigest():raise gate.Blocked('download exact SHA/length')
        os.lseek(fd,0,0);return h.hexdigest()
    def upload(self,seed,name,fd,receipt):
        m=self.metadata();totals={s:0 for s in gate.SEEDS};common=0
        for asset in m['assets']:
            owners=[s for s in gate.SEEDS if asset['name'].startswith('seed-'+str(s)+'-')]
            if owners:totals[owners[0]]+=asset['size']
            elif asset['name']=='access-probe-20261206.json':common+=asset['size']
            else:raise gate.Blocked('unrecognized asset; no mutation')
        if any(a['name']==name for a in m['assets']):raise gate.Blocked('immutable existing asset; use download/resume')
        gate.budget(existing_by_seed=totals,incoming_seed=seed,incoming_bytes=receipt['bytes'],common_bytes=common)
        url=f'https://uploads.github.com/repos/{gate.REPO}/releases/{RID}/assets?name='+urllib.parse.quote(name)
        os.lseek(fd,0,0)
        with os.fdopen(os.dup(fd),'rb') as stream:
            with self.request(url,method='POST',data=stream,length=receipt['bytes']) as response:
                if response.status!=201:raise gate.Blocked('asset upload status')
                asset=json.load(response)
        if asset['size']!=receipt['bytes'] or asset.get('digest')!='sha256:'+receipt['sha256']:raise gate.Blocked('server upload SHA/length')
        return asset

def observe_probe(client):
    m=client.metadata();a=next(a for a in m['assets'] if a['id']==839072629)
    fd=os.memfd_create('known-access-probe',os.MFD_CLOEXEC)
    try:digest=client.download(a,fd)
    finally:os.close(fd)
    if a['size']!=148 or digest!='227c800350da4a82c5b92bda3bef83a0dbd515cebc31e68d544d4a35a13c7215':raise gate.Blocked('known harmless probe')
    evidence=json.loads(os.environ['TRUSTED_PROBE_EVIDENCE']);gate.anonymous(evidence,require_asset=True)
    if evidence.get('probe_asset_id')!=a['id'] or evidence.get('probe_sha256')!=digest or evidence.get('readback_SHA_exact') is not True:raise gate.Blocked('same-workflow independent probe evidence missing')
    emit('current_probe_verified',evidence=evidence,authenticated_SHA_exact=True)

def witnesses(policy,rules,native):
    from gto.abstract import model
    from gto.qualification.native_mccfr import betting
    from gto.qualification.public_response import observe,Observation
    from gto.qualification.policy import act
    rows=[];groups=model.classes()
    def record(o):
        values=tuple(vars(o).values());prob=policy.row(o,True);rows.append((values,prob))
    for history in ([],[9],[8,23]):
        for group in groups:
            b=betting(rules)
            for a in history:act(b,a)
            record(observe(b,group[0],[]))
    # Every native root raise size has an opponent response; no projection.
    b=betting(rules)
    for a in b.legal_actions() if hasattr(b,'legal_actions') else __import__('gto.qualification.policy',fromlist=['legal']).legal(b):
        if a<=1:continue
        for j in (0,12,25,70,100,168):
            child=betting(rules);act(child,a)
            if not child.done:record(observe(child,groups[j][0],[]))
    rng=random.Random(17310101)
    from gto.native.training import NativeGame
    for world in range(64):
        deck=rng.sample(range(52),52);s=native.NativeState(NativeGame([100,100]))
        for c in deck[:4]:s.apply_action(c)
        decisions=0
        while not s.is_terminal():
            d=s.audit()
            if s.is_chance_node():s.apply_action(deck[4+len(d['board'])]);continue
            p=s.current_player();o=Observation(p,tuple(sorted(d['holes'][p])),tuple(d['board']),d['round'],d['price'],d['last_full'],tuple(d['remaining']),tuple(d['street']),tuple(d['live']),tuple(d['dead']),tuple(d['folded']),tuple(tuple(h) for h in d['history']),tuple(s.legal_actions()))
            record(o);prob=rows[-1][1];u=rng.random();z=0;chosen=o.actions[-1]
            for action,weight in zip(o.actions,prob):
                z+=weight
                if u<z:chosen=action;break
            s.apply_action(chosen);decisions+=1
            if decisions>100:raise RuntimeError('finite native witness budget')
    return rows

def create(seed,client,name):
    from gto.qualification import warm_response as warm,nut_completion
    from gto.native.training import NativeGame
    pins=json.loads(Path(__file__).with_name('snapshot_build_pins.json').read_text());selected=json.loads(Path(__file__).with_name('snapshot_selected_pins.json').read_text())[str(seed)]
    start=time.monotonic();cpu=time.process_time()
    with bundle.capture_sparse_constructors() as constructors:q,parent,rng,rules,native,m,state=warm.restore(seed,'best')
    emit('selected_materialized',seed=seed,wall=time.monotonic()-start,CPU=time.process_time()-cpu,t=q.t,selected=state['best']['mode'],all4_SHA_exact=True)
    p=nut_completion.Policy(warm.policy(q,parent,seed,state['best']['draws'],state['best']['mode']),NativeGame([100,100]),native=native)
    if p.policy_digest!=selected['full_policy_digest']:raise ValueError('protected full policy digest changed')
    rows=witnesses(p,rules,native);witness_path=Path(f'docs/qa/release-path-20261203/{seed}/warm-response/best-final.json')
    expected=json.loads(witness_path.read_text())['next_step'];clone=random.Random();clone.setstate(rng.getstate())
    if clone.getrandbits(64)!=expected['draw']:raise ValueError('selected RNG mismatch')
    graph=dict(policy=p,parent=parent,selected_aux={k:getattr(q,k) for k in ('initial_average','initial_regret')},
        expected_rows=rows,expected_policy=p.policy_digest,next_draw=str(expected['draw']),next_SHA=expected['array_hashes'],
        seed=seed,selection_mode=state['best']['mode'],source_build_exact=True,original_array_SHA=state['best']['array_hashes'])
    fd=os.memfd_create('complete-frozen-snapshot',os.MFD_CLOEXEC);start=time.monotonic();cpu=time.process_time()
    try:
        with os.fdopen(os.dup(fd),'wb') as output:receipt=bundle.export(q,graph,rng,constructors,output,root=Path.cwd(),pins=pins)
        emit('full_bundle_encoded',seed=seed,bytes=receipt['bytes'],sha256=receipt['sha256'],wall=time.monotonic()-start,CPU=time.process_time()-cpu,arrays=len(receipt['manifest']['arrays']),cores=len(receipt['manifest']['cores']),fallback_rows=len(rows))
        asset=client.upload(seed,name,fd,receipt);emit('snapshot_uploaded_not_yet_PASS',seed=seed,asset_id=asset['id'],bytes=asset['size'],digest=asset['digest'])
        return asset
    finally:os.close(fd)

def verify(folder,report_file,forbid):
    """Executed from bundled sources in a new credential-free isolated process."""
    folder=Path(folder).resolve();os.chdir(folder);denied=[];original=Path(forbid).resolve()
    def audit(event,args):
        if event=='open' and isinstance(args[0],(str,bytes)):
            path=Path(os.fsdecode(args[0])).resolve()
            if path.is_relative_to(original):denied.append(str(path));raise PermissionError('original repository read prohibited')
        if event=='socket.connect':denied.append('network');raise PermissionError('network prohibited in isolated restore')
        if event=='subprocess.Popen' and Path(os.fsdecode(args[0])).name!='zstd':denied.append('compiler/other subprocess');raise PermissionError('only bounded decompression allowed')
    sys.addaudithook(audit)
    manifest=json.loads((folder/'manifest.json').read_text());start=time.monotonic();cpu=time.process_time();q,graph,rng=bundle.Loader(folder,manifest).restore()
    from gto.qualification.public_response import Observation
    from gto.qualification.public_stream_study import freeze
    for values,expected in graph['expected_rows']:
        actual=graph['policy'].row(Observation(*freeze(list(values))),True)
        if actual!=expected:raise ValueError('frozen fallback/known response differs')
    if graph['policy'].policy_digest!=graph['expected_policy']:raise ValueError('policy identity')
    if {f:numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}!=graph['original_array_SHA']:raise ValueError('selected all arrays')
    draw=rng.getrandbits(64)
    if str(draw)!=graph['next_draw']:raise ValueError('RNG next draw')
    from gto.qualification import cf_refine as cf,public_stream_batch as chance
    nxt=cf.next_bank(q,chance.catalog(q.lib,draw),graph['parent']);nxt.step()
    if {f:numeric.array_sha(getattr(nxt,f)) for f in bundle.FIELDS}!=graph['next_SHA']:raise ValueError('independent fresh-bank nextstep')
    receipt=dict(seed=graph['seed'],all_arrays_exact=True,frozen_fallback_responses_exact=True,RNG_exact=True,nextstep_exact=True,
        source_build_exact=True,isolated_restore=True,parent_recompute_not_used=True,original_LOCAL_shards_not_used=True,
        denied_original_or_network_attempts=denied,full_policy_digest=graph['expected_policy'],frozen_response_count=len(graph['expected_rows']),
        wall=time.monotonic()-start,CPU=time.process_time()-cpu,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
        adopted_learning_updates=0,validation_updates=1,formal_pass=0,full_native_BR_upper=None)
    if denied:raise ValueError('isolation violation')
    Path(report_file).write_text(json.dumps(receipt,indent=2)+'\n');emit('independent_restore_PASS',**receipt)

def run(seed):
    from gto.qualification import snapshot_build_preflight
    if seed not in gate.SEEDS:raise ValueError('approved seed')
    snapshot_build_preflight.run()
    if shutil.disk_usage('.').free<2*1024**3:raise MemoryError('actual runner workspace reserve')
    client=Transport();observe_probe(client);name=f'seed-{seed}-t91-independent-v1.tar'
    existing=[a for a in client.metadata()['assets'] if a['name']==name]
    asset=existing[0] if existing else create(seed,client,name)
    gc.collect()
    from gto.qualification.compact_memory import trim
    trim();fd=os.memfd_create('actual-asset-readback',os.MFD_CLOEXEC);start=time.monotonic()
    try:
        digest=client.download(asset,fd);emit('actual_snapshot_readback_SHA',seed=seed,asset_id=asset['id'],bytes=asset['size'],sha256=digest,wall=time.monotonic()-start)
        directory=Path('/tmp')/f'isolated-snapshot-{seed}'
        with os.fdopen(os.dup(fd),'rb') as archive:bundle.extract(archive,directory,digest)
    finally:os.close(fd)
    # Actual asset anonymous verification is a separate neutral host job after
    # these restore receipts. Container shared-IP rate limiting is not privacy.
    client.metadata()
    report=directory/'verified.json';script=directory/'sources/gto/qualification/snapshot_worker.py'
    command=[sys.executable,'-I',str(script),'--verify',str(directory),str(report),str(Path.cwd().resolve())]
    subprocess.run(command,env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'},check=True)
    result=json.loads(report.read_text());result['readback_SHA_exact']=True;gate.complete(result)
    emit('independent_restore_PASS_asset_privacy_pending',asset_id=asset['id'],asset_bytes=asset['size'],actual_asset_SHA=digest,**result)
    result.update(asset_id=asset['id'],asset_bytes=asset['size'],actual_asset_SHA=digest,browser_url=asset['browser_download_url'])
    with open(os.environ['GITHUB_OUTPUT'],'a') as output:output.write('receipt='+json.dumps(result,separators=(',',':'))+'\n')
    return directory,result,asset

def verify_existing_learning(seed,client,prefix,assets):
    """Explicit recovery: actual remote bytes only, no candidate reselection."""
    byname={a['name']:a for a in assets}
    report_asset=byname.get(prefix+'report-v1.json')
    if report_asset is None or prefix+'frequencies-v1.json' not in byname:raise gate.Blocked('partial saved learning state; explicit recovery required')
    directory,restored,baseline=run(seed)
    def read(asset,path):
        with path.open('xb+') as output:client.download(asset,output.fileno())
    report=directory/'learning-report.json';read(report_asset,report);saved=json.loads(report.read_text())
    if saved['seed']!=seed or saved['baseline_asset']!=baseline['id'] or saved['baseline_SHA']!=baseline['digest']:raise gate.Blocked('saved baseline identity')
    if saved.get('new_numeric_asset'):
        numeric_asset=byname.get(prefix+'selected-numeric-v1.tar')
        if numeric_asset is None or saved['selected_numeric_asset']['id']!=numeric_asset['id'] or saved['new_numeric_asset']['sha256']!=numeric_asset['digest'].removeprefix('sha256:'):raise gate.Blocked('saved numerical asset identity')
        read(numeric_asset,directory/'selected-learning-numeric.tar')
        source_name=prefix+'source-v1.py';source_asset=byname.get(source_name)
        if source_asset is None:
            source=Path(__file__).with_name('snapshot_learning.py')
            if sha(source)!=saved['source_sha']:raise gate.Blocked('original learning source required; no fingerprint substitution')
            with source.open('rb') as inp:source_asset=client.upload(seed,source_name,inp.fileno(),dict(bytes=source.stat().st_size,sha256=sha(source)))
        if source_asset['digest']!='sha256:'+saved['source_sha']:raise gate.Blocked('saved source SHA')
        learner=directory/'runtime-learning.py';read(source_asset,learner)
        before=resource.getrusage(resource.RUSAGE_CHILDREN);tick=time.monotonic()
        subprocess.run([sys.executable,'-I',str(learner),'--verify-numeric',str(directory),str(Path.cwd().resolve())],
            env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'},check=True)
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        emit('remote_selected_all4_RNG_nextstep_and_source_PASS',seed=seed,numeric_asset=numeric_asset['id'],
             source_asset=source_asset['id'],report_asset=report_asset['id'],baseline_asset=baseline['id'],
             selected_policy_digest=saved['digest'],learning_updates_performed=0,independent_recovery=True,
             replay_wall_seconds=time.monotonic()-tick,replay_process_tree_CPU_seconds=(after.ru_utime+after.ru_stime)-(before.ru_utime+before.ru_stime),
             maximum_completed_child_RSS_bytes=after.ru_maxrss*1024)
    else:emit('unchanged_baseline_saved_report_verified',seed=seed,learning_updates_performed=0)


def continue_learning(seed):
    client=Transport();meta=client.metadata();prefix=f'seed-{seed}-learning-xor-v2-'
    if json.loads(os.environ['TRUSTED_PROBE_EVIDENCE']).get('baseline_assets_anonymous_verified') is not True:raise gate.Blocked('both actual baseline anonymous proofs required before learning')
    def metadata_output():
        records=[{k:a[k] for k in ('id','name','size','digest','browser_download_url')} for a in client.metadata()['assets'] if a['name'].startswith(f'seed-{seed}-')]
        with open(os.environ['GITHUB_OUTPUT'],'a') as output:output.write(f'assets_{seed}='+json.dumps(records,separators=(',',':'))+'\n')
    existing=[a for a in meta['assets'] if a['name'].startswith(prefix)]
    if existing:
        verify_existing_learning(seed,client,prefix,existing)
        emit('IMMUTABLE_SAVED_STATE_RECOVERED_NO_RESELECTION',seed=seed,asset_ids=[a['id'] for a in existing],automatic_reselection_forbidden=True);metadata_output();return
    directory,restored,baseline=run(seed)
    meta=client.metadata();used=sum(a['size'] for a in meta['assets'] if a['name'].startswith(f'seed-{seed}-'))
    remaining=min(gate.PER_SEED-used,gate.TOTAL-sum(a['size'] for a in meta['assets']))
    config=dict(seed=seed,remaining_bytes=remaining,baseline_asset=baseline['id'],baseline_SHA=baseline['digest'])
    config_file=directory/'learning-config.json';config_file.write_text(json.dumps(config))
    learner=directory/'runtime-learning.py';shutil.copyfile(Path(__file__).with_name('snapshot_learning.py'),learner)
    env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
    child=subprocess.run([sys.executable,'-I',str(learner),str(directory),str(config_file)],env=env,check=False)
    report=directory/'learning-report.json'
    if not report.exists():raise subprocess.CalledProcessError(child.returncode or 1,child.args)
    result=json.loads(report.read_text())
    if child.returncode:
        # Preserve complete checkpoint bytes after successful independent replay,
        # but retain a failing job status instead of hiding the child exception.
        if not all(k in result for k in ('digest','native','curve','pure_learning_CPU')):raise subprocess.CalledProcessError(child.returncode,child.args)
        result['child_exit_code']=child.returncode;emit('completed_report_preserved_despite_child_error',seed=seed,code=child.returncode)
    if result.get('new_numeric_asset'):
        subprocess.run([sys.executable,'-I',str(learner),'--verify-numeric',str(directory),str(Path.cwd().resolve())],env=env,check=True)
        path=directory/'selected-learning-numeric.tar';record=result['new_numeric_asset']
        with path.open('rb') as data:asset=client.upload(seed,prefix+'selected-numeric-v1.tar',data.fileno(),record)
        fd=os.memfd_create('learning-readback',os.MFD_CLOEXEC)
        try:client.download(asset,fd)
        finally:os.close(fd)
        result['selected_numeric_asset']=dict(id=asset['id'],bytes=asset['size'],SHA=asset['digest'],all4_RNG_nextstep_readback=True,fallback_actual_asset=baseline['id'])
    # Actual receipt/frequency bytes remain within the SAME approved owner cap.
    report.write_text(json.dumps(result,indent=2)+'\n')
    for kind,path in [('report',report),('frequencies',directory/'learning-frequencies.json')]:
        if not path.exists():continue
        with path.open('rb') as data:asset=client.upload(seed,prefix+kind+'-v1.json',data.fileno(),dict(bytes=path.stat().st_size,sha256=sha(path)))
        fd=os.memfd_create('learning-receipt-readback',os.MFD_CLOEXEC)
        try:client.download(asset,fd)
        finally:os.close(fd)
        emit('learning_evidence_uploaded_SHA_exact_privacy_pending',seed=seed,kind=kind,asset_id=asset['id'],bytes=asset['size'])
    metadata_output()
    if child.returncode:raise subprocess.CalledProcessError(child.returncode,child.args)


def quality_continuation(seed,study="capacity"):
    """New study from saved latest values; no repeat of old recovery witnesses."""
    import tarfile
    client=Transport();observe_probe(client);meta=client.metadata()
    from gto.qualification.acceleration import settings
    options=settings(study)
    prefix=f"seed-{seed}-{options['prefix']}-"
    existing=[a for a in meta['assets'] if a['name'].startswith(prefix)]
    evaluation_only=bool(existing)
    def outputs():
        records=[{k:a[k] for k in ('id','name','size','digest','browser_download_url')} for a in client.metadata()['assets'] if a['name'].startswith(f'seed-{seed}-')]
        with open(os.environ['GITHUB_OUTPUT'],'a') as out:out.write(f'assets_{seed}='+json.dumps(records,separators=(',',':'))+'\n')
    if existing:
        if not any(a['name']==prefix+'report-v1.json' for a in existing):raise gate.Blocked('partial quality publication; explicit recovery required')
        if any(a['name']==prefix+'conditional-EV-v1.json' for a in existing):
            emit('QUALITY_AND_EV_ALREADY_SAVED_NO_REPEAT',seed=seed,asset_ids=[a['id'] for a in existing]);outputs();return
    if shutil.disk_usage('.').free<3*1024**3:raise gate.Blocked('runner workspace reserve')
    directory=Path('/tmp')/f"{options['prefix']}-{seed}";directory.mkdir()
    byid={a['id']:a for a in meta['assets']}
    def fetch(record,path):
        asset=byid.get(record['id'])
        if asset is None or any(asset[k]!=record[k] for k in ('name','size','digest')):
            raise gate.Blocked('pinned restore input identity')
        with path.open('xb+') as out:client.download(asset,out.fileno())
        return asset
    plan=json.loads(Path(__file__).with_name(options['plan']).read_text())
    if plan['draft_release_ID']!=RID:raise gate.Blocked('pinned restore release')
    selected=next(s for s in plan['seeds'] if s['seed']==seed)
    chain=selected['numeric_restore_order']
    if len(chain)!=1+selected['actual_XOR_depth'] or not 2<=len(chain)<=4:
        raise gate.Blocked('pinned restore depth')
    full=directory/'full.tar';baseline=fetch(chain[0],full)
    root=directory/'restore'
    with full.open('rb') as inp:bundle.extract(inp,root,baseline['digest'].removeprefix('sha256:'))
    steps=[]
    for index,record in enumerate(chain[1:]):
        archive=root/f'parent-{index}.tar';delta=fetch(record,archive)
        dest=root/f'parent-{index}';dest.mkdir()
        with tarfile.open(archive,'r|') as tar:
            for member in tar:
                if not member.isfile() or Path(member.name).name!=member.name or member.size>16777216:raise gate.Blocked('bounded previous numeric member')
                with (dest/member.name).open('xb') as out:shutil.copyfileobj(tar.extractfile(member),out,65536)
        steps.append(dict(directory=dest.name,id=delta['id'],SHA=delta['digest']))
    source=fetch(selected['policy_creator_source'],root/'previous-source.py')
    report_record=selected['report_asset'];report_meta=byid[report_record['id']]
    if report_meta['size']!=report_record['bytes'] or report_meta['digest']!='sha256:'+report_record['SHA']:
        raise gate.Blocked('pinned report identity')
    # Seed2's latest report records unchanged adoption; use its actual prior optimizer report.
    direct=selected.get('selected_numeric_report',False)
    numeric_report=(report_meta if direct or seed==17120101 else
                    next(a for a in meta['assets'] if a['name']==f'seed-{seed}-learning-xor-v2-report-v1.json'))
    if seed==17120102 and not direct:
        fetch(report_meta,root/'unchanged-report.json')
        unchanged=json.loads((root/'unchanged-report.json').read_text())
        if unchanged['digest']!=selected['policy_digest'] or unchanged['adopted_updates']!=0:raise gate.Blocked('unchanged seed identity')
    fetch(numeric_report,root/'previous-report.json')
    previous=json.loads((root/'previous-report.json').read_text())
    if (previous['digest']!=selected['policy_digest'] or previous['mode']!=selected['mode']
        or source['digest']!='sha256:'+previous['source_sha']
        or delta['id']!=previous['selected_numeric_asset']['id']
        or delta['digest']!='sha256:'+previous['new_numeric_asset']['sha256']):
        raise gate.Blocked('selected checkpoint/source/digest mismatch')
    if evaluation_only:
        saved_meta=next(a for a in existing if a['name']==prefix+'report-v1.json')
        fetch(saved_meta,root/'saved-study-report.json');saved=json.loads((root/'saved-study-report.json').read_text())
        if saved.get('new_numeric_asset'):
            new_delta=byid[saved['selected_numeric_asset']['id']]
            if new_delta['digest']!='sha256:'+saved['new_numeric_asset']['sha256']:raise gate.Blocked('saved selected delta identity')
            index=len(steps);archive=root/f'parent-{index}.tar';fetch(new_delta,archive);dest=root/f'parent-{index}';dest.mkdir()
            with tarfile.open(archive,'r|') as tar:
                for member in tar:
                    if not member.isfile() or Path(member.name).name!=member.name or member.size>16777216:raise gate.Blocked('bounded selected numeric member')
                    with (dest/member.name).open('xb') as out:shutil.copyfileobj(tar.extractfile(member),out,65536)
            steps.append(dict(directory=dest.name,id=new_delta['id'],SHA=new_delta['digest']));delta=new_delta
            (root/'previous-report.json').rename(root/'initial-report.json')
            fetch(saved_meta,root/'previous-report.json')
            creator=next(a for a in existing if a['name']==prefix+'source-v1.py')
            if creator['digest']!='sha256:'+saved['source_sha']:raise gate.Blocked('saved creator source identity')
            fetch(creator,root/'saved-creator.py')
        elif saved['digest']!=selected['policy_digest']:raise gate.Blocked('unchanged saved policy identity')
    used=sum(a['size'] for a in meta['assets'] if a['name'].startswith(f'seed-{seed}-'))
    remaining=min(gate.PER_SEED-used,gate.TOTAL-sum(a['size'] for a in meta['assets']))
    resource_info=dict(cpu_count=os.cpu_count(),affinity_count=len(os.sched_getaffinity(0)),disk_free_bytes=shutil.disk_usage('.').free,
        memory_total=next(line.strip() for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith('MemTotal:')),
        cpu_max=Path('/sys/fs/cgroup/cpu.max').read_text().strip() if Path('/sys/fs/cgroup/cpu.max').exists() else None,
        remaining_seed_bytes=remaining,parent_XOR_depth=len(steps),last_delta_bytes=delta['size'],job_timeout_minutes=95 if study=="acceleration" else 35,runner_temporary=True)
    emit('QUALITY_RESOURCE_PREFLIGHT',seed=seed,**resource_info)
    config=dict(seed=seed,remaining_bytes=remaining,baseline_asset=baseline['id'],baseline_SHA=baseline['digest'],
        resume_numeric=True,runtime_root=str(Path.cwd()),completed_evaluation=True,fixed_attacks=True,data_namespace=options["namespace"],
        restore_steps=steps,last_delta_bytes=delta['size'],pure_CPU_targets=options["targets"],wall_budget=options["wall"],final_wall_reserve=options["final_reserve"],acceleration=(study=="acceleration"),previous_delta_asset=delta['id'],previous_delta_SHA=delta['digest'])
    config.update(evaluate_only=evaluation_only,evaluation_catalog_seed=202612120200+seed)
    (root/'learning-config.json').write_text(json.dumps(config))
    learner=root/'runtime-learning.py';shutil.copyfile(Path(__file__).with_name('snapshot_learning.py'),learner)
    env={'PATH':os.environ['PATH'],'OPENBLAS_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
    subprocess.run([sys.executable,'-I',str(learner),str(root),str(root/'learning-config.json')],env=env,check=True)
    if evaluation_only:
        path=root/'action-ev.json'
        with path.open('rb') as inp:asset=client.upload(seed,prefix+'conditional-EV-v1.json',inp.fileno(),dict(bytes=path.stat().st_size,sha256=sha(path)))
        fd=os.memfd_create('conditional-EV-readback',os.MFD_CLOEXEC)
        try:client.download(asset,fd)
        finally:os.close(fd)
        emit('conditional_EV_asset_saved',seed=seed,asset_id=asset['id'],bytes=asset['size'],learning_updates=0);outputs();return
    report=root/'learning-report.json';result=json.loads(report.read_text());result['resources']=resource_info
    if result.get('blocked'):
        emit('RESOURCE_BLOCK_NO_TRAINING',seed=seed,reason=result['blocked']);outputs();return
    result['previous_delta_asset']=delta['id'];result['chain_length']=len(steps)+int(bool(result.get('new_numeric_asset')))
    evpath=root/'action-ev.json'
    evpath.write_text(json.dumps(dict(seed=seed,policy_digest=result['digest'],result=result['independent_final_fine'],formal_precision_cells=0,learning_updates=0),indent=2)+'\n')
    # Reserve the complete publication, not just the numeric tar. Old assets
    # remain untouched if the complete set cannot fit under either owner cap.
    current=client.metadata();totals={s:sum(a['size'] for a in current['assets'] if a['name'].startswith(f'seed-{s}-')) for s in gate.SEEDS}
    publication=(result.get('new_numeric_asset') or {}).get('bytes',0)+len(json.dumps(result,indent=2).encode())+learner.stat().st_size+(root/'learning-frequencies.json').stat().st_size+evpath.stat().st_size+8192
    gate.budget(existing_by_seed=totals,incoming_seed=seed,incoming_bytes=publication,common_bytes=148)
    if result.get('new_numeric_asset'):
        subprocess.run([sys.executable,'-I',str(learner),'--verify-numeric',str(root),str(Path.cwd())],env=env,check=True)
        path=root/'selected-learning-numeric.tar'
        with path.open('rb') as inp:asset=client.upload(seed,prefix+'selected-numeric-v1.tar',inp.fileno(),result['new_numeric_asset'])
        fd=os.memfd_create('quality-readback',os.MFD_CLOEXEC)
        try:client.download(asset,fd)
        finally:os.close(fd)
        result['selected_numeric_asset']=dict(id=asset['id'],bytes=asset['size'],SHA=asset['digest'],all4_RNG_nextstep_readback=True)
    report.write_text(json.dumps(result,indent=2)+'\n')
    for kind,path in [('source',learner),('report',report),('frequencies',root/'learning-frequencies.json')]:
        suffix='py' if kind=='source' else 'json'
        with path.open('rb') as inp:asset=client.upload(seed,prefix+kind+'-v1.'+suffix,inp.fileno(),dict(bytes=path.stat().st_size,sha256=sha(path)))
        fd=os.memfd_create('quality-evidence-readback',os.MFD_CLOEXEC)
        try:client.download(asset,fd)
        finally:os.close(fd)
        emit('quality_evidence_saved',seed=seed,kind=kind,asset_id=asset['id'],bytes=asset['size'])
    with evpath.open('rb') as inp:asset=client.upload(seed,prefix+'conditional-EV-v1.json',inp.fileno(),dict(bytes=evpath.stat().st_size,sha256=sha(evpath)))
    fd=os.memfd_create('conditional-EV-publication-readback',os.MFD_CLOEXEC)
    try:client.download(asset,fd)
    finally:os.close(fd)
    emit('conditional_EV_asset_saved',seed=seed,asset_id=asset['id'],bytes=asset['size'],learning_updates=0)
    outputs()


def cli():
    if len(sys.argv)>1 and sys.argv[1]=='--verify':verify(*sys.argv[2:5])
    elif len(sys.argv)>1 and sys.argv[1]=='--learn':continue_learning(int(sys.argv[2]))
    elif len(sys.argv)>1 and sys.argv[1]=='--accelerate':quality_continuation(int(sys.argv[2]),'acceleration')
    elif len(sys.argv)>1 and sys.argv[1]=='--quality':quality_continuation(int(sys.argv[2]))
    else:run(int(sys.argv[1]))

if __name__=='__main__':
    from gto.qualification import snapshot_worker as actual
    actual.cli()
