"""Separate exact-SHA, GET-only nonterminal pilot, dormant until owner approval.
Uses existing approved snapshot transport scope; cannot run old52 tasks or learn.
"""
import hashlib,json,math,os,select,shutil,subprocess,sys,tempfile,time,resource,signal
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

MAX_CAPTURE=1024*1024
STAGED='NONTERMINAL_STAGED='
SOURCE_FILES=('approved_nonterminal_eval.py','nonterminal_live_eval.py','nonterminal_eval_plan.py',
              'nonterminal_ev.py','nonterminal_cell_contract.py','latest_frozen_receipt.py','frozen_original_eval.py','snapshot_build_pins.json')

def source_pins():
    return {name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest() for name in SOURCE_FILES}

def offline_process(argv,env,*,seconds=1200,failure_summary=None,max_capture=MAX_CAPTURE):
    """Bounded private capture; isolated group deadline INCLUDES cleanup/reap.

    PIPE+nonblocking reads avoid unbounded communicate() memory or disk staging.
    No child output is forwarded, including provisional or failed receipts.
    """
    if isinstance(seconds,bool) or not isinstance(seconds,(int,float)) or not 0.04<=seconds<=1200:
        raise ValueError('bounded offline deadline required')
    if type(max_capture) is not int or max_capture not in (MAX_CAPTURE,4*1024*1024):raise ValueError('explicit bounded offline capture limit')
    deadline=time.monotonic()+seconds;active_deadline=deadline-min(.2,seconds/4)
    child=subprocess.Popen(argv,env=env,start_new_session=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    data=bytearray();stream=child.stdout
    try:
        fd=stream.fileno();os.set_blocking(fd,False);eof=False
        while True:
            remaining=active_deadline-time.monotonic()
            if remaining<=0:raise subprocess.TimeoutExpired(argv,seconds)
            if not eof:
                ready,_,_=select.select([fd],[],[],min(remaining,.1))
                if ready:
                    try:chunk=os.read(fd,65536)
                    except BlockingIOError:continue
                    if not chunk:eof=True
                    else:
                        if len(data)+len(chunk)>max_capture:raise gate.Blocked('bounded offline aggregate capture exceeded')
                        data.extend(chunk)
            else:time.sleep(min(remaining,.01))
            code=child.poll()
            if eof and code is not None:
                if code:
                    if failure_summary is not None:
                        raise gate.Blocked('offline residual evaluation failed: '+failure_summary(bytes(data),code))
                    raise gate.Blocked('offline nonterminal evaluation failed')
                return bytes(data)
    except BaseException:
        # Only the newly created session, never a shared runner process group.
        try:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        try:child.wait(timeout=max(0,deadline-time.monotonic()))
        except subprocess.TimeoutExpired:pass
        raise
    finally:
        if stream is not None:stream.close()

def _without_raw(value):
    forbidden={'R','A','prior','visits','rng','selected_rng','expected_rng','expected_arrays',
               'opponent','own','holes','deck','parts','private_pairs','raw_arrays'}
    if isinstance(value,dict):
        if forbidden.intersection(value):raise gate.Blocked('raw state is forbidden in aggregate receipt')
        for item in value.values():_without_raw(item)
    elif isinstance(value,list):
        for item in value:_without_raw(item)

def _aggregate_shape(receipt):
    top={'seed','plan_SHA','policy_digest','reports','actual_restore_verified','parent_array_rng_verified',
         'learning_updates','Jam_cells_recomputed','Fold_cells_recomputed','formal_precision_cells','formal_pass',
         'unit_status_counts','analyzed_cells','exact_terminal_cells','parent_cpu_seconds','wall_seconds',
         'hard_seconds_per_unit','required_memory_reserve_bytes','child_additive_virtual_cap_bytes',
         'full_native_BR_upper','restore_timings','total_parent_cpu_seconds','total_offline_wall_seconds','parent_peak_RSS_KiB'}
    allowed_result={'status','cells','response_rows','expanded_public_nodes','unresolved_leaves','physical_fallback_used',
                    'inner_status','source_identity','array_rng_verified_in_child','cpu_seconds','verification_cpu_seconds',
                    'evaluation_cpu_seconds','wall_seconds','peak_RSS_KiB','RSS_scope','timeout_stage',
                    'absolute_budget_seconds','cleanup_reserve_seconds'}
    allowed_cell={'status','interval','reach_mass','resolved_mass','residual_mass','mass_partition_verified','interval_width','EV'}
    if not isinstance(receipt,dict) or set(receipt)-top:raise ValueError('unexpected aggregate receipt fields')
    for report in receipt['reports']:
        if set(report)!={'unit','result'} or set(report['result'])-allowed_result:raise ValueError('unexpected unit fields')
        cells=report['result'].get('cells')
        if cells is not None:
            for cell in cells.values():
                if not isinstance(cell,dict) or set(cell)!=allowed_cell:raise ValueError('aggregate cell fields only')
        identity=report['result'].get('source_identity')
        if identity is not None:
            allowed={'policy_digest','source_SHA','native_SHA','game','public_prefix','forced_native_action',
                     'native_legal_actions','work_priority','max_seconds','time_budget_scope'}
            if not isinstance(identity,dict) or set(identity)!=allowed:raise ValueError('public source identity fields only')
            game=identity['game']
            if not isinstance(game,dict) or set(game)!={'schema','stacks','rules','fixture'} or game['schema']!=1 or game['stacks']!=[100,100] or game['fixture'] is not None:raise ValueError('isolated public HU50 game identity')
            rules=game['rules']
            if not isinstance(rules,dict) or any(isinstance(v,(list,dict)) for v in rules.values()):raise ValueError('public scalar rule manifest only')
            if rules['bb']!=2 or rules['bba']!=0 or plan.e.F(rules['rake_rate'])!=0:raise ValueError('HU50 zero ante/rake identity required')
    # Private arrays/RNG cannot hide behind an otherwise allowed top-level key.
    containers={'reports','unit_status_counts','restore_timings'}
    if any(isinstance(v,(dict,list)) for k,v in receipt.items() if k not in containers):raise ValueError('scalar aggregate metadata only')
    if 'unit_status_counts' in receipt and (not isinstance(receipt['unit_status_counts'],dict) or any(type(v) is not int for v in receipt['unit_status_counts'].values())):raise ValueError('scalar unit counts only')
    if 'restore_timings' in receipt:
        q=receipt['restore_timings']
        if not isinstance(q,dict) or set(q)!={'setup_cpu_seconds','setup_wall_seconds','setup_scope'} or not isinstance(q['setup_scope'],str):raise ValueError('restore timing fields only')
        if any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or v<0 for k,v in q.items() if k!='setup_scope'):raise ValueError('finite restore timing metadata')

def staged_receipt(data,seed):
    """Validate unpublished child aggregate, identity and all six unit proofs."""
    from gto.qualification.nonterminal_live_eval import require_publishable
    if type(data) is not bytes or not 0<len(data)<=MAX_CAPTURE:raise gate.Blocked('bounded staged stdout required')
    def decode(text):
        return json.loads(text,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite JSON')))
    staged=[]
    try:
        for line in data.decode('utf-8').splitlines():
            if line.startswith(STAGED):staged.append(decode(line[len(STAGED):]))
            elif line.startswith('READONLY_STAGE='):
                q=decode(line[len('READONLY_STAGE='):])
                if q!=dict(seed=seed,policy_digest=plan.DIGESTS[seed],stage='restore',array_rng_match=True,learning_updates=0,formal_pass=False):raise ValueError('unexpected stage')
            else:raise ValueError('unexpected child stdout')
        if len(staged)!=1:raise ValueError('one complete staged receipt required')
        frame=staged[0];r=frame['receipt'];pins=source_pins()
        if set(frame)!={'schema','source_sha256','receipt'} or frame['schema']!='nonterminal-uncommitted-aggregate-v1' or frame['source_sha256']!=pins:raise ValueError('source identity')
        _without_raw(r);_aggregate_shape(r)
        if (r.get('seed')!=seed or r.get('policy_digest')!=plan.DIGESTS[seed] or r.get('plan_SHA')!=plan.identity()
            or r.get('actual_restore_verified') is not True or r.get('parent_array_rng_verified') is not True
            or r.get('learning_updates')!=0 or r.get('Jam_cells_recomputed')!=0 or r.get('Fold_cells_recomputed')!=0
            or r.get('formal_precision_cells')!=0 or r.get('formal_pass') is not False):raise ValueError('frozen identity/proof')
        require_publishable(r)
        expected=plan.units(seed)
        if [x.get('unit') for x in r['reports']]!=expected:raise ValueError('six exact planned units required')
        native_pin=json.loads(Path(__file__).with_name('snapshot_build_pins.json').read_text())['binaries']['native']
        for report in r['reports']:
            result=report['result'];unit=report['unit']
            if result['status']=='COMPLETED':
                identity=result.get('source_identity')
                if (not isinstance(identity,dict) or identity.get('source_SHA')!=pins['nonterminal_ev.py']
                    or identity.get('native_SHA')!=native_pin or identity.get('policy_digest')!=plan.DIGESTS[seed]
                    or identity.get('public_prefix')!=unit['prefix'] or identity.get('forced_native_action')!=unit['action']
                    or set(result.get('cells') or {})!=set(unit['labels'])
                    or identity.get('work_priority')!='mass_per_cost' or identity.get('max_seconds')!=plan.BUDGET['max_seconds']
                    or not isinstance(identity.get('native_legal_actions'),list)
                    or not 1<=len(identity['native_legal_actions'])<=1024
                    or any(type(a) is not int for a in identity['native_legal_actions'])
                    or unit['action'] not in identity['native_legal_actions']):raise ValueError('unit source/native/plan identity')
        return r,dict(staged_stdout_sha256=hashlib.sha256(data).hexdigest(),staged_stdout_bytes=len(data),source_sha256=pins)
    except (ValueError,KeyError,TypeError,UnicodeError,RecursionError):
        raise gate.Blocked('invalid or incomplete uncommitted nonterminal receipt') from None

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
        data=offline_process([sys.executable,'-I',str(Path(__file__).resolve()),'--offline',tmp,str(seed)],env)
        staged_receipt(data,seed)
        previous.inventory_guard(client.metadata(),os.environ,seed)
        authorize(os.environ)
        receipt,proof=staged_receipt(data,seed)
        proof['execution_commit']=os.environ['GITHUB_SHA']
        receipt.update(inventory_verified_after_evaluation=True,publication_commit=proof)
    print('APPROVED_NONTERMINAL='+json.dumps(receipt,sort_keys=True,allow_nan=False),flush=True)

def offline(folder,seed):
    if any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN')):raise gate.Blocked('credential-free evaluator required')
    def audit(event,args):
        if event.startswith('socket.') and event!='socket.__new__':raise PermissionError('offline evaluator network disabled')
    sys.addaudithook(audit)
    from gto.qualification.latest_frozen_receipt import evaluate
    pins=source_pins();wall=time.monotonic();cpu=time.process_time()
    report=evaluate(folder,seed,context='all',labels=(),n=0,max_paths=0,nonterminal_only=True)
    e=report['evaluation'];receipt=e['nonterminal']
    if (not report['latest']['actual_restore_verified'] or not e['optimizer_unchanged']
        or receipt['policy_digest']!=plan.DIGESTS[seed] or receipt['plan_SHA']!=plan.identity()):
        raise gate.Blocked('actual selected snapshot and new plan identity required')
    from gto.qualification.nonterminal_live_eval import require_publishable
    require_publishable(receipt)
    receipt.update(actual_restore_verified=True,total_parent_cpu_seconds=time.process_time()-cpu,
                   total_offline_wall_seconds=time.monotonic()-wall,parent_peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    if source_pins()!=pins:raise gate.Blocked('source changed during offline evaluation')
    frame=dict(schema='nonterminal-uncommitted-aggregate-v1',source_sha256=pins,receipt=receipt)
    encoded=json.dumps(frame,sort_keys=True,allow_nan=False)
    if len(encoded.encode())+len(STAGED)+1>MAX_CAPTURE:raise gate.Blocked('bounded staged aggregate required')
    print(STAGED+encoded,flush=True)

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
