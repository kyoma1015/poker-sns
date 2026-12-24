"""Fail-closed fork boundary for restored-posterior math. No dispatcher or IO."""
import hashlib,json,math,multiprocessing as mp,os,resource,time
from pathlib import Path
from gto.qualification import nonterminal_live_eval as transport
from . import posterior_math

MAX_AS=12*1024**3


def _child(send,native,game,policy,plan,digest,verify,cap):
    start=time.process_time()
    try:
        _,hard=resource.getrlimit(resource.RLIMIT_AS)
        bound=cap if hard==resource.RLIM_INFINITY else min(cap,hard)
        resource.setrlimit(resource.RLIMIT_AS,(bound,bound))
        cpu=max(1,math.ceil(plan['limits']['seconds']))
        _,hard=resource.getrlimit(resource.RLIMIT_CPU)
        if hard!=resource.RLIM_INFINITY:cpu=min(cpu,hard)
        resource.setrlimit(resource.RLIMIT_CPU,(cpu,cpu))
        transport.checked_integrity(verify,policy,digest,'PRE_EVALUATION')
        report=posterior_math.evaluate(native,game,policy,plan,expected_digest=digest,verify_unchanged=verify)
        transport.checked_integrity(verify,policy,digest,'POST_EVALUATION')
        result=dict(status='COMPLETED',report=report,CPU_seconds=time.process_time()-start,peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,AS_limit_bytes=bound)
        payload=json.dumps(result,separators=(',',':'),allow_nan=False).encode()
        if len(payload)>transport.MAX_REPLY:raise ValueError('aggregate reply limit; split request explicitly')
    except BaseException:
        payload=b'{"status":"FAILED_NO_RESULT"}'
    try:send.send_bytes(payload)
    finally:send.close()


def hard_evaluate(native,game,policy,value,*,expected_digest,verify_unchanged):
    plan=posterior_math.request(value)
    from gto.qualification import three_hand_partition,public_policy_posterior,posterior_native_br,rational_policy_envelope,multiplayer_joint,frozen_all_action_ev
    from . import posterior_continuation,deterministic_continuation
    paths=[Path(m.__file__) for m in (posterior_math,three_hand_partition,public_policy_posterior,posterior_native_br,rational_policy_envelope,multiplayer_joint,frozen_all_action_ev,posterior_continuation,deterministic_continuation)]+[Path(__file__),Path(native.__file__)]
    def sources():return {str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}
    pinned=sources()
    def verify():
        if verify_unchanged() is False or sources()!=pinned:raise ValueError('array/RNG/source/native invariant')
        return True
    transport.checked_integrity(verify,policy,expected_digest,'PARENT_PRE')
    # resource_guard also accounts for cgroup free memory and requires 1 GiB.
    cap=min(MAX_AS,transport.resource_guard())
    fields=dict(r.split(':',1) for r in Path('/proc/self/status').read_text().splitlines() if ':' in r)
    if int(fields['VmSize'].split()[0])*1024+64*1024**2>=cap:raise MemoryError('post-restore virtual reserve')
    if int(fields['VmRSS'].split()[0])*1024>=MAX_AS:raise MemoryError('post-restore RSS ceiling')
    start=time.monotonic();deadline=start+plan['limits']['seconds'];work=deadline-min(.5,plan['limits']['seconds']/4)
    ctx=mp.get_context('fork');recv,send=ctx.Pipe(duplex=False)
    child=ctx.Process(target=_child,args=(send,native,game,policy,plan,expected_digest,verify,cap),daemon=True)
    try:
        child.start();send.close()
        result=json.loads(transport._receive_frame(recv.fileno(),work))
        if time.monotonic()>=work:raise TimeoutError('absolute posterior decode deadline')
        child.join(max(0.,work-time.monotonic()))
        if child.is_alive():raise TimeoutError('absolute posterior exit deadline')
        if child.exitcode!=0:raise ValueError('posterior worker exit failure')
        try:extra=os.read(recv.fileno(),1)
        except BlockingIOError:extra=b'open writer'
        if extra or time.monotonic()>=work:raise ValueError('posterior frame/exit boundary')
        if not isinstance(result,dict) or result.get('status')!='COMPLETED':raise ValueError('posterior worker failed; partial results discarded')
        r=result.get('report')
        if not isinstance(r,dict) or r.get('policy_digest')!=expected_digest or r.get('parent_array_rng_verified') is not True:raise ValueError('posterior child witness')
        result['wall_seconds']=time.monotonic()-start
        result['source_native_sha256']=pinned
        result['parent_array_rng_source_native_verified']=True
    finally:
        send.close();recv.close()
        try:
            if child.pid is not None:
                transport._reap(child,deadline)
                child.close()
        finally:transport.checked_integrity(verify,policy,expected_digest,'PARENT_POST')
    return result
