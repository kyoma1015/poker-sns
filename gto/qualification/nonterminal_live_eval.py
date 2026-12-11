"""Credential-free bounded original-policy nonterminal evaluation.

No download, training, checkpoint, registry or old fixed dispatcher. Forked units
verify their own optimizer witness; a parent-only hash cannot see child mutation.
"""
import json,multiprocessing as mp,resource,time
from gto.qualification import nonterminal_eval_plan as plan

UNIT_SECONDS=60
MAX_REPLY=262144

class SeedEvaluationFailure(ValueError):
    """No successful seed receipt may be emitted after a failed worker."""

class IntegrityFailure(SeedEvaluationFailure):
    def __init__(self,phase):
        allowed={'PRE_EVALUATION','POST_EVALUATION','PARENT_PRE','PARENT_POST','PARENT_RECEIPT','CHILD_RECEIPT','CHILD_UNKNOWN'}
        self.phase=phase if isinstance(phase,str) and phase in allowed else 'CHILD_UNKNOWN'
        super().__init__('frozen arrays/RNG/policy verification failed: '+self.phase)

def checked_integrity(verify,policy,expected_digest,phase):
    try:
        if verify() is False:raise ValueError('verification returned false')
        if policy.policy_digest!=expected_digest:raise ValueError('digest mismatch')
    except Exception:
        raise IntegrityFailure(phase) from None

def aggregate_cells(rows):
    """Only aggregate masses/intervals: never publish individual frontier rows."""
    summary={}
    for label,r in rows.items():
        z=plan.e.F(r['reach_mass']);resolved=r['resolved_mass'];residual=r['residual_mass']
        if z>0:
            if r['status'] in ('ZERO_ACTUAL_REACH','ZERO_COUNTERFACTUAL_MASS'):
                raise ValueError('positive reach cannot be labeled zero')
            if r['mass_partition_verified'] is not True or resolved is None or residual is None:
                raise ValueError('independent mass partition evidence required')
            a,b=plan.e.F(resolved),plan.e.F(residual)
            if a<0 or b<0 or a+b!=1:raise ValueError('normalized terminal/frontier mass sum must equal one')
        elif z!=0 or resolved is not None or residual is not None or r['mass_partition_verified'] is not None or r['status'] not in ('ZERO_ACTUAL_REACH','ZERO_COUNTERFACTUAL_MASS'):
            raise ValueError('undefined zero reach cannot carry normalized mass')
        summary[label]=dict(status=r['status'],interval=r.get('interval'),reach_mass=str(z),resolved_mass=resolved,
             residual_mass=residual,mass_partition_verified=r['mass_partition_verified'],
             interval_width=str(plan.e.F(r['interval'][1])-plan.e.F(r['interval'][0])) if r.get('interval') else None,EV=r.get('EV'))
    return summary

def resource_guard():
    """Linux-only additive virtual-memory cap; never reduce numerical precision."""
    from pathlib import Path
    fields={r.split(':',1)[0]:r.split(':',1)[1].strip() for r in Path('/proc/self/status').read_text().splitlines() if ':' in r}
    size=int(fields['VmSize'].split()[0])*1024
    free=int(next(r.split()[1] for r in Path('/proc/meminfo').read_text().splitlines() if r.startswith('MemAvailable:')))*1024
    cg=Path('/sys/fs/cgroup')
    if (cg/'memory.max').exists() and (cg/'memory.max').read_text().strip()!='max':
        free=min(free,int((cg/'memory.max').read_text())-int((cg/'memory.current').read_text()))
    if free<1024**3:raise MemoryError('one GiB reserve required before fork evaluation')
    return size+512*1024**2

def _child(conn,native,game,policy,unit,verify,virtual_cap):
    start=time.process_time();wall=time.monotonic()
    try:
        _,hard=resource.getrlimit(resource.RLIMIT_AS)
        cap=virtual_cap if hard==resource.RLIM_INFINITY else min(virtual_cap,hard)
        resource.setrlimit(resource.RLIMIT_AS,(cap,cap))
        vstart=time.process_time();checked_integrity(verify,policy,unit['policy_digest'],'PRE_EVALUATION');vcpu=time.process_time()-vstart
        estart=time.process_time()
        try:
            try:
                q=plan.e.decompose(native,game,policy,unit['prefix'],unit['action'],expected_digest=unit['policy_digest'],
                    labels=tuple(unit['labels']),target='actual',**plan.BUDGET)
                report=q.enclose()
            except TimeoutError:
                report=dict(status='RESOURCE_STOP_BEFORE_NORMALIZATION',rows=None,formal_precision_cells=0)
        finally:
            ecpu=time.process_time()-estart
            vstart=time.process_time();checked_integrity(verify,policy,unit['policy_digest'],'POST_EVALUATION');vcpu+=time.process_time()-vstart
        rows=report.get('rows') or {}
        summary=aggregate_cells(rows)
        out=dict(status=report.get('status','COMPLETED'),cells=summary,response_rows=report.get('response_rows'),
                 expanded_public_nodes=report.get('expanded_public_nodes'),unresolved_leaves=report.get('unresolved_leaves'),
                 physical_fallback_used=report.get('physical_fallback_used'),inner_status=report.get('status'),
                 source_identity=report.get('identity'),array_rng_verified_in_child=True,
                 cpu_seconds=time.process_time()-start,verification_cpu_seconds=vcpu,evaluation_cpu_seconds=ecpu,wall_seconds=time.monotonic()-wall,
                 peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                 RSS_scope='Linux fork child peak including inherited restore memory')
        data=json.dumps(out,sort_keys=True,allow_nan=False).encode()
        if len(data)>MAX_REPLY:raise ValueError('bounded aggregate reply required')
        conn.send_bytes(data)
    except IntegrityFailure as error:
        conn.send_bytes(json.dumps(dict(status='INTEGRITY_FAILURE',verification_phase=error.phase,cells=None,
                                       array_rng_verified_in_child=False)).encode())
    except Exception as error:
        # Never log private rows, credentials, traceback or provider data.
        conn.send_bytes(json.dumps(dict(status='UNIT_FAILED',cells=None,array_rng_verified_in_child=False,failure_type=type(error).__name__)).encode())
    finally:conn.close()

def one(native,game,policy,unit,verify,*,seconds=UNIT_SECONDS):
    if not callable(verify) or type(seconds) is not int or not 1<=seconds<=UNIT_SECONDS:
        raise ValueError('bounded verified fork unit required')
    try:virtual_cap=resource_guard()
    except (MemoryError,OSError,ValueError,KeyError):
        return dict(status='MEMORY_RESERVE_STOP',cells=None,array_rng_verified_in_child=False,cpu_seconds=None,peak_RSS_KiB=None)
    ctx=mp.get_context('fork');recv,send=ctx.Pipe(duplex=False)
    process=ctx.Process(target=_child,args=(send,native,game,policy,unit,verify,virtual_cap),daemon=True)
    start=time.monotonic();process.start();send.close()
    try:
        if not recv.poll(seconds):
            process.terminate();process.join(3)
            if process.is_alive():process.kill();process.join()
            return dict(status='HARD_TIMEOUT',cells=None,array_rng_verified_in_child=False,
                        wall_seconds=time.monotonic()-start,cpu_seconds=None,peak_RSS_KiB=None)
        try:r=json.loads(recv.recv_bytes(MAX_REPLY))
        except (EOFError,OSError,ValueError):r=dict(status='INVALID_CHILD_REPLY',cells=None,array_rng_verified_in_child=False)
        process.join(3)
        if process.is_alive():
            process.kill();process.join();raise ValueError('worker did not exit after aggregate')
        if process.exitcode!=0:r=dict(status='CHILD_EXIT_FAILED',cells=None,array_rng_verified_in_child=False)
        return r
    finally:
        recv.close()
        if process.is_alive():process.kill();process.join()
        process.close()

def check_unit_result(result):
    allowed={'COMPLETED','HARD_TIMEOUT','MEMORY_RESERVE_STOP','RESOURCE_STOP_BEFORE_NORMALIZATION'}
    status=result.get('status')
    if status=='INTEGRITY_FAILURE':raise IntegrityFailure(result.get('verification_phase','CHILD_UNKNOWN'))
    if status not in allowed:raise SeedEvaluationFailure('failed worker receipt cannot be published')
    if status in ('COMPLETED','RESOURCE_STOP_BEFORE_NORMALIZATION') and result.get('array_rng_verified_in_child') is not True:
        raise IntegrityFailure('CHILD_RECEIPT')
    if status=='COMPLETED':aggregate_cells(result.get('cells') or {})

def require_publishable(receipt):
    """Defense at the approved-log boundary, not just at the worker loop."""
    if receipt.get('parent_array_rng_verified') is not True:
        raise IntegrityFailure('PARENT_RECEIPT')
    if len(receipt.get('reports',()))!=6:raise SeedEvaluationFailure('incomplete seed receipt')
    for r in receipt['reports']:
        check_unit_result(r['result'])

def hard_evaluate(native,game,policy,seed,verify):
    plan.validate(native,game)
    if policy.policy_digest!=plan.DIGESTS.get(seed) or not callable(verify):raise ValueError('exact frozen provider required')
    checked_integrity(verify,policy,plan.DIGESTS[seed],'PARENT_PRE');start=time.process_time();wall=time.monotonic();reports=[]
    for unit in plan.units(seed):
        result=one(native,game,policy,unit,verify)
        check_unit_result(result)
        reports.append(dict(unit=unit,result=result))
    checked_integrity(verify,policy,plan.DIGESTS[seed],'PARENT_POST')
    statuses={};cells=[]
    for r in reports:
        result=r['result'];statuses[result['status']]=statuses.get(result['status'],0)+1
        cells.extend((result.get('cells') or {}).values())
    return dict(plan_SHA=plan.identity(),seed=seed,policy_digest=policy.policy_digest,reports=reports,
                unit_status_counts=statuses,analyzed_cells=len(cells),exact_terminal_cells=sum(x.get('status')=='EXACT_TERMINAL_SUM' for x in cells),
                parent_array_rng_verified=True,parent_cpu_seconds=time.process_time()-start,
                wall_seconds=time.monotonic()-wall,hard_seconds_per_unit=UNIT_SECONDS,
                required_memory_reserve_bytes=1024**3,child_additive_virtual_cap_bytes=512*1024**2,
                learning_updates=0,Jam_cells_recomputed=0,Fold_cells_recomputed=0,
                formal_precision_cells=0,full_native_BR_upper=None,formal_pass=False)
