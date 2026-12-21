"""Exact posterior-mass-preserving chunks into the bee continuation kernel.
No private subset is silently renormalized into a full-target certificate.
"""
from fractions import Fraction as F
import hashlib,time,math
from pathlib import Path
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.residual_eval.deterministic_continuation import integrate
from gto.qualification.residual_eval.rational_wire import parse,text


def evaluate(native,game,policy,posterior,*,hero,own,public_prefix,public_board,expected_digest,verify,
             max_worlds=16384,max_nodes=200000,seconds=20,chunk_size=1024):
    if (not callable(verify) or type(max_worlds) is not int or not 1<=max_worlds<=16384
        or type(max_nodes) is not int or not 1<=max_nodes<=200000 or type(chunk_size) is not int or not 1<=chunk_size<=1024
        or type(seconds) not in (int,float) or not math.isfinite(seconds) or not 0<seconds<=60):raise ValueError('bounded posterior continuation')
    cfg=checked_config(game);ident=posterior.identity;prefix=tuple(public_prefix);board=tuple(public_board)
    if (ident['game']!=cfg or ident['policy_digest']!=expected_digest or ident['native_sha256']!=hashlib.sha256(Path(native.__file__).read_bytes()).hexdigest()
        or tuple(v for k,v in ident['events'] if k=='card')!=board or tuple(v for k,v in ident['events'] if k=='action')!=prefix):raise ValueError('posterior/native/public identity mismatch')
    pin=posterior.fingerprint();start=time.monotonic();deadline=start+seconds
    def check():
        if time.monotonic()>=deadline:raise TimeoutError('posterior continuation cooperative deadline')
        if policy.policy_digest!=expected_digest:raise ValueError('fixed policy changed')
        return True
    def witness():
        if verify() is False or posterior.fingerprint()!=pin:raise ValueError('posterior/optimizer changed')
        check()
    def frame(status,**values):return dict(schema='posterior-deterministic-continuation-v1',status=status,posterior_sha256=pin,policy_digest=expected_digest,
        serving_execution_error_upper=None,full_native_BR_upper=None,full_native_NashConv_upper=None,formal_precision_cells=0,formal_pass=False,
        scope='exact supplied actual/interventional public posterior; NOT unconditioned preflop EV or strategic BR',**values)
    witness()
    try:
        z=posterior.conditional_mass(hero,own)
        if not z:return frame('ZERO_ACTUAL_REACH',EV=None,EV_interval=None)
        iterator=iter(posterior.iter_joint(hero,own));covered=resolved=contribution=second=F(0);lo=hi=None
        worlds=nodes=chunks=0;done=False;reason=None
        while worlds<max_worlds and nodes<max_nodes:
            check();part=[];mass=F(0)
            for _ in range(min(chunk_size,max_worlds-worlds)):
                try:hands,p=next(iterator)
                except StopIteration:done=True;break
                check();p=parse(p)
                if p<=0:raise ValueError('positive exact posterior world mass')
                part.append((hands,p));mass=parse(mass+p)
            if not part:break
            local=[(hands,parse(p/mass)) for hands,p in part]
            result=integrate(native,game,policy,local,public_board=board,public_prefix=prefix,hero=hero,expected_digest=expected_digest,
                verify_unchanged=check,max_nodes=max_nodes-nodes,max_seconds=max(.001,deadline-time.monotonic()))
            worlds+=len(part);nodes+=result['visited_nodes'];chunks+=1;covered=parse(covered+mass)
            resolved=parse(resolved+mass*parse(result['terminal_mass']));contribution=parse(contribution+mass*parse(result['terminal_contribution']))
            if covered>1 or resolved>covered:raise ValueError('posterior mass accounting')
            if result['status']!='EXACT_COMPLETE':reason=result['stop_reason'];break
            mean=parse(result['EV']);second=parse(second+mass*(parse(result['exact_payoff_variance'])+mean*mean))
            a,b=map(parse,result['certified_payoff_support']);lo=a if lo is None else min(lo,a);hi=b if hi is None else max(hi,b)
            if covered==1:done=True;break
        residual=parse(1-resolved);complete=done and covered==1 and residual==0
        if resolved+residual!=1:raise ValueError('exact conditional partition')
        return frame('EXACT_COMPLETE' if complete else 'INCOMPLETE_NO_CERTIFICATE',EV=text(contribution) if complete else None,
            EV_interval=[text(contribution)]*2 if complete else None,certified_payoff_support=[text(lo),text(hi)] if complete else None,
            exact_payoff_variance=text(parse(second-contribution*contribution)) if complete else None,
            resolved_mass=text(resolved),residual_mass=text(residual),terminal_contribution=text(contribution),
            covered_private_mass=text(covered),unprocessed_private_mass=text(1-covered),private_worlds=worlds,chunks=chunks,visited_nodes=nodes,
            stop_reason=None if complete else reason or 'PRIVATE_OR_NODE_BUDGET',wall_seconds=time.monotonic()-start)
    finally:witness()
