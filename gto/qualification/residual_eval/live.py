"""Bounded frozen-policy residual evaluation; no restore, asset IO or learning.

The first default plan is a PROPOSED16 requested Call cells across two frozen
seeds, not an approved precision threshold or general all169 evaluation. Parent
and fork-local witnesses are mandatory. Any failed unit discards the seed.
"""
import hashlib,inspect,json,math,multiprocessing as mp,os,resource,time
from fractions import Fraction as F
from pathlib import Path
from gto.qualification import nonterminal_eval_plan as old_plan,nonterminal_live_eval as transport,nonterminal_ev as decomposition
from gto.qualification.multiplayer_scope import checked_config
from . import prefix_shared_transport,residual_pipeline,residual_rollout,residual_confidence,residual_mixture,witness_adapter,fold_rb_weights,raise_plan,blocked_cdf
from .witness_adapter import strict_witness
from . import failure_diagnostic as diagnostic,wire,rational_wire
from . import estimator_plan,nonfold_prepared,nonfold_expectation,nonfold_partition,frontier_fold,frontier_fold_math,forced_runout,board_complement,pair_orbit_credit,pair_complement,rank_population,street_terminal_credit,river_rank_recovery

LABELS=('AA','AKs','72o','K7s')
MAX_AS=12*1024**3
MAX_REPLY=transport.MAX_REPLY

def reply_limit(options):
    return wire.UNIT_WIRE if options.get('plan_name') in estimator_plan.RAISE_PLANS else MAX_REPLY
FOLD_RB_ESTIMATOR=residual_rollout.FOLD_RB_ESTIMATOR
ROUNDING='unbiased-exact-grid-2^-20-BB'

class EvaluationFailure(diagnostic.Failure):
    def __init__(self,message,*,stage='child_protocol',context='none',category='protocol'):
        super().__init__(stage,context,category)
        self.args=(message,)


def units(seed,plan_name='call-v1'):
    if plan_name in estimator_plan.RAISE_PLANS:return raise_plan.units(seed,old_plan.DIGESTS)
    if plan_name!='call-v1':raise ValueError('unknown residual plan')
    if type(seed) is not int or seed not in old_plan.DIGESTS:raise ValueError('explicit frozen seed')
    return [dict(seed=seed,context=name,prefix=list(prefix),action=1,labels=list(LABELS),target='actual',policy_digest=old_plan.DIGESTS[seed])
            for name,prefix in (('vs_open3p5',(9,)),('vs_3bet10p5',(8,23)))]


def _sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def street_manifest(plan):
    return street_terminal_credit.river_manifest() if plan in (estimator_plan.PAIR_RIVER,estimator_plan.PAIR_FAST_RIVER) else street_terminal_credit.manifest()


def street_check(plan,record,samples):
    check=street_terminal_credit.checked_river_stats if plan in (estimator_plan.PAIR_RIVER,estimator_plan.PAIR_FAST_RIVER) else street_terminal_credit.checked_stats
    return check(record,samples)


def identity(native,game,policy):
    provider=inspect.getsourcefile(type(policy))
    if not provider:raise ValueError('provider source identity required')
    modules=(decomposition,decomposition.base,prefix_shared_transport,prefix_shared_transport.hand_model,residual_pipeline,residual_rollout,residual_confidence,residual_mixture,witness_adapter,transport,fold_rb_weights,raise_plan,blocked_cdf,wire,rational_wire,estimator_plan,nonfold_prepared,nonfold_expectation,nonfold_partition,frontier_fold,frontier_fold_math,forced_runout,board_complement,pair_orbit_credit,pair_complement,rank_population,street_terminal_credit,river_rank_recovery)+board_complement.sources()
    return dict(policy_digest=policy.policy_digest,native_SHA=_sha(native.__file__),game=checked_config(game),provider_source_SHA=_sha(provider),
                sources={Path(m.__file__).name:_sha(m.__file__) for m in modules},live_source_SHA=_sha(__file__))


def _check(verify,policy,digest,phase):
    transport.checked_integrity(verify,policy,digest,phase)


def _child(conn,native,game,policy,unit,verify,expected,options,virtual_cap):
    start=time.process_time();wall=time.monotonic();digest=unit['policy_digest']
    work_deadline=options.get('work_deadline',wall+options['unit_seconds']);stage='child_limits'
    def verified():
        _check(verify,policy,digest,'CHILD_UNKNOWN');return True
    try:
        _,hard=resource.getrlimit(resource.RLIMIT_AS);cap=virtual_cap if hard==resource.RLIM_INFINITY else min(virtual_cap,hard)
        resource.setrlimit(resource.RLIMIT_AS,(cap,cap))
        _,hard_cpu=resource.getrlimit(resource.RLIMIT_CPU);cpu=math.ceil(options['unit_seconds'])
        if hard_cpu!=resource.RLIM_INFINITY:cpu=min(cpu,hard_cpu)
        resource.setrlimit(resource.RLIMIT_CPU,(cpu,cpu))
        _check(verify,policy,digest,'PRE_EVALUATION')
        try:
            if identity(native,game,policy)!=expected:raise EvaluationFailure('child source/native identity changed')
            stage='prefix'
            context=prefix_shared_transport.PrefixContext(native,game,policy,unit['prefix'],target='actual',verify_unchanged=verified)
            if options.get('plan_name') in estimator_plan.RAISE_PLANS:
                legal=context.actions
                if unit['action'] not in legal or unit['action']<=1 or unit['action']==max(legal):raise EvaluationFailure('non-Jam raise must be legal')
            is_raise=options.get('plan_name') in estimator_plan.RAISE_PLANS
            stage='decompose'
            budget=raise_plan.budget_for(options.get('plan_name'),unit) if is_raise else old_plan.BUDGET
            if estimator_plan.deep_frontier(options.get('plan_name')) and options.get('frontier_budgets')!=raise_plan.budget_manifest(options['plan_name']):
                raise EvaluationFailure('explicit deep 4BET frontier budget identity')
            unit_looks=estimator_plan.unit_looks(options.get('plan_name'),unit['context'],options['looks'],options.get('looks_by_context'))
            q,sharing=context.decompose(unit['action'],labels=tuple(unit['labels']),**budget)
            base_rows=q.response_rows
            refinement=None
            if estimator_plan.uses_frontier(options.get('plan_name')):
                before=q
                seconds=min(15.,work_deadline-time.monotonic()-8.)
                if seconds<=0:raise TimeoutError('no fold refinement wall reserve')
                q,conditioned,stats=frontier_fold.refine(native,game,policy,q,verify=verified,seconds=seconds)
                refinement=dict(provider_rows=stats['provider_rows'],extracted_leaves=stats['extracted_leaves'],
                    original_unresolved_leaves=len(before.leaves),formal_pass=False,
                    rows={h:dict(resolved_before=rational_wire.text(before.terminal_mass[h]/z),
                                 resolved_after=rational_wire.text(q.terminal_mass[h]/z),
                                 terminal_before=rational_wire.text(before.terminal[h]/z),
                                 terminal_after=rational_wire.text(q.terminal[h]/z)) if z else None
                          for h,z in q.den.items()})
            board_credit=None
            if options.get('plan_name')==estimator_plan.BOARD_COMPLEMENT:
                if options.get('board_policy')!=board_complement.manifest():raise EvaluationFailure('board complement plan identity')
                if unit['context']=='vs_3bet10p5':
                    seconds=min(board_complement.SECONDS,work_deadline-time.monotonic()-8.)
                    if seconds<=0:raise TimeoutError('no board complement wall reserve')
                    board_credit=board_complement.capture(native,game,policy,q,verify=verified,seconds=seconds)
            pair_credit=None;runout_kernel=None
            direct=options.get('plan_name') in estimator_plan.DIRECT_PAIR_PLANS
            population=options.get('plan_name') in estimator_plan.POPULATION_PLANS
            street_plan=options.get('plan_name') in estimator_plan.STREET_PLANS
            street_mode=street_plan and unit['context']==street_terminal_credit.CONTEXT
            if street_plan and options.get('street_policy')!=street_manifest(options.get('plan_name')):raise EvaluationFailure('current-street credit plan identity')
            if options.get('plan_name') in estimator_plan.PAIR_PLANS:
                if options.get('pair_policy')!=pair_orbit_credit.manifest(direct,population):raise EvaluationFailure('private orbit plan identity')
                runout_kernel=pair_orbit_credit.bind(native,policy)
                if population or unit['context']=='vs_3bet10p5':
                    seconds=min(pair_orbit_credit.SECONDS,work_deadline-time.monotonic()-8.)
                    if seconds<=0:raise TimeoutError('no private orbit wall reserve')
                    pair_credit=pair_orbit_credit.capture(native,game,policy,q,verify=verified,seconds=seconds,direct=direct,population=population)
            # New plan only: exact same row selector with a lossless river
            # rank witness shortcut for RFI/3BET. Keep original 4BET route.
            rollout_policy=policy
            if options.get('plan_name')==estimator_plan.PAIR_FAST_RIVER:
                if options.get('river_rank_recovery')!=river_rank_recovery.manifest():raise EvaluationFailure('river rank recovery plan identity')
                if unit['context'] in river_rank_recovery.CONTEXTS:
                    rollout_policy=river_rank_recovery.bind(native,policy)
            cells={};runout_counts={};flop_counts={};street_stats={}
            for index,label in enumerate(unit['labels']):
                if not q.den[label]:
                    runout_counts[label]=0;flop_counts[label]=0
                    street_stats[label]=street_terminal_credit.empty_stats()
                    cells[label]=dict(status='ZERO_ACTUAL_REACH',interval=None,EV=None,reach_mass='0',samples=0,formal_precision_cells=0)
                    continue
                # Cache only the exact conversion of the actual causal policy row.
                # Per-decision provider calls, RNG tape and raw estimator remain unchanged.
                # The cache is batch-local; full source SHA still binds the receipt.
                stage='prepare'
                estimator=options.get('estimator','raw')
                if estimator==FOLD_RB_ESTIMATOR:
                    prepared=residual_rollout.PreparedRB(native,game,policy,q,label,expected_digest=digest,verify_unchanged=verified)
                elif estimator==estimator_plan.STRATIFIED:
                    prepared=nonfold_prepared.PreparedNonfoldStratified(native,game,policy,q,label,expected_digest=digest,verify_unchanged=verified)
                elif estimator==estimator_plan.FRONTIER_RB and refinement is not None:
                    factory=board_complement.PreparedBoardComplement if board_credit is not None else frontier_fold.PreparedFrontierFold
                    extra={} if board_credit is None else dict(board_credit=board_credit)
                    if pair_credit is not None:
                        factory=pair_orbit_credit.PreparedDirectPairCredit if direct else pair_orbit_credit.PreparedPairCredit;extra=dict(pair_credit=pair_credit)
                        if street_mode:factory=pair_orbit_credit.PreparedRiverCredit if options.get('plan_name') in (estimator_plan.PAIR_RIVER,estimator_plan.PAIR_FAST_RIVER) else pair_orbit_credit.PreparedStreetCredit
                        if direct:extra.update(prepare_check=lambda:time.monotonic()<work_deadline-2.,population=population)
                    prepared=factory(native,game,rollout_policy,q,label,**extra,conditioned=conditioned,expected_digest=digest,verify_unchanged=verified,runout_kernel=runout_kernel,max_runouts=990 if runout_kernel is not None else estimator_plan.RUNOUT_LIMIT if estimator_plan.uses_runout(options.get('plan_name')) else 0)
                elif estimator=='raw':
                    prepared=residual_rollout.Prepared(native,game,policy,q,label,expected_digest=digest,verify_unchanged=verified,enable_draw_cache=True)
                else:raise EvaluationFailure('unknown planned estimator')
                token=f"residual-fixed-v1:{options['plan_SHA']}:{unit['seed']}:{unit['context']}:{unit['action']}:{label}"
                draw_seed=int.from_bytes(hashlib.sha256(token.encode()).digest()[:16],'big')
                remaining=sum(bool(q.den[h]) for h in unit['labels'][index:]) if is_raise else 1
                budget=residual_rollout.Budget(max_paths=max(unit_looks),seconds=residual_pipeline.cell_seconds(work_deadline,time.monotonic(),remaining,reserve=2. if is_raise else 0.),max_RSS_bytes=options['max_RSS_bytes'])
                stage='sample'
                report=residual_pipeline.evaluate(prepared,seed=draw_seed,looks=unit_looks,family_delta=options['family_delta'],family_cells=options['family_cells'],
                    half_width_goal=options['half_width_goal'],budget=budget,method=options['method'],estimator=estimator,time_stop=is_raise,
                    **(dict(support_stop=True) if direct else {}))
                runout_counts[label]=getattr(prepared,'runout_integrated',0)
                flop_counts[label]=getattr(prepared,'flop_integrated',0)
                if street_plan:
                    street_stats[label]=prepared.street_stats if street_mode else street_terminal_credit.empty_stats()
                    street_check(options.get('plan_name'),street_stats[label],report['samples'])
                cells[label]=dict(status='EXACT_TERMINAL_SUM' if not prepared.mixture.residual else 'RESIDUAL_SUPPORT_INTERVAL' if report.get('stop_reason')=='deterministic_support' else 'RESIDUAL_STATISTICAL_INTERVAL',
                    reach_mass=rational_wire.text(prepared.mixture.z),terminal_contribution=rational_wire.text(prepared.mixture.terminal/prepared.mixture.z),
                    residual_mass=rational_wire.text(prepared.mixture.residual/prepared.mixture.z),support=list(map(str,prepared.support)),report=report,formal_precision_cells=0)
            stage='post_witness'
            if identity(native,game,policy)!=expected:raise EvaluationFailure('post-evaluation source/native identity changed')
        finally:_check(verify,policy,digest,'POST_EVALUATION')
        result=dict(status='COMPLETED',cells=cells,source_identity=expected,array_rng_verified_in_child=True,
            prefix_sharing=sharing,response_rows=base_rows,expanded_public_nodes=q.expanded,unresolved_leaves=len(q.leaves),
            cpu_seconds=time.process_time()-start,wall_seconds=time.monotonic()-wall,peak_RSS_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            child_RLIMIT_AS_bytes=cap,child_RLIMIT_CPU_seconds=cpu,formal_precision_cells=0,full_native_BR_upper=None)
        if refinement is not None:
            if pair_credit is not None:
                pair_orbit_credit.verify_aggregate(pair_credit[0],refinement,cells,len(q.leaves),rational_wire.parse,direct=direct,population=population)
                result['pair_orbit']=pair_credit[0]
            elif board_credit is None:frontier_fold_math.verify_aggregate(refinement,cells,len(q.leaves),rational_wire.parse)
            else:
                board_complement.verify_aggregate(board_credit[0],refinement,cells,len(q.leaves),rational_wire.parse)
                result['board_complement']=board_credit[0]
            result['fold_frontier']=refinement
        if estimator_plan.uses_runout(options.get('plan_name')):result['runout_counts']=runout_counts
        if options.get('plan_name') in estimator_plan.PAIR_PLANS:result['flop_runout_counts']=flop_counts
        if street_plan:result['street_stats']=street_stats
        stage='serialize'
        data=wire.pack(result,limit=reply_limit(options))
        conn.send_bytes(data)
    except transport.IntegrityFailure as e:
        conn.send_bytes(json.dumps(dict(status='INTEGRITY_FAILURE',verification_phase=e.phase,cells=None,array_rng_verified_in_child=False)).encode())
    except Exception as e:
        conn.send_bytes(json.dumps(dict(status='UNIT_FAILED',failure_diagnostic=diagnostic.record(stage,unit['context'],'reply_cap' if isinstance(e,wire.WireLimit) else ('json_value' if stage=='serialize' and isinstance(e,ValueError) else diagnostic.kind(e))),cells=None,array_rng_verified_in_child=False)).encode())
    finally:conn.close()


def one(native,game,policy,unit,verify,expected,options):
    """Reuse absolute nonblocking frame receive/reap; no per-read fresh timeout."""
    seconds=options['unit_seconds'];deadline=time.monotonic()+seconds;work=deadline-min(.5,seconds/4)
    try:
        cap=min(transport.resource_guard(),MAX_AS)
        fields=dict(line.split(':',1) for line in Path('/proc/self/status').read_text().splitlines() if ':' in line)
        if int(fields['VmSize'].split()[0])*1024+64*1024**2>=cap:raise MemoryError('post-restore virtual memory reserve')
    except (MemoryError,OSError,ValueError,KeyError):raise EvaluationFailure('memory reserve before child',stage='resource_reserve',context=unit['context'],category='memory') from None
    ctx=mp.get_context('fork');recv,send=ctx.Pipe(duplex=False);p=ctx.Process(target=_child,args=(send,native,game,policy,unit,verify,expected,dict(options,work_deadline=work),cap),daemon=True)
    p.start();send.close()
    try:
        try:
            limit=reply_limit(options)
            result=wire.unpack(transport._receive_frame(recv.fileno(),work,max_reply=limit),limit=limit)
            if not isinstance(result,dict):raise EvaluationFailure('child object required')
            if result.get('status') in transport.FATAL_REPLIES:
                detail=diagnostic.validate(result.get('failure_diagnostic'))
                raise EvaluationFailure('child integrity/protocol failure',stage=detail['stage'],context=unit['context'],category='integrity' if result.get('status')=='INTEGRITY_FAILURE' else detail['category'])
            if time.monotonic()>=work:raise TimeoutError('absolute residual decode deadline')
            p.join(max(0.,work-time.monotonic()))
            if p.is_alive():raise TimeoutError('absolute residual exit deadline')
            if p.exitcode!=0:raise EvaluationFailure('child exit failure')
            try:trailer=os.read(recv.fileno(),1)
            except BlockingIOError:trailer=b'extra-or-open-writer'
            if trailer:raise EvaluationFailure('child extra data')
            if time.monotonic()>=work:raise TimeoutError('absolute residual reply deadline')
        except (TimeoutError,EOFError,OSError,json.JSONDecodeError):raise EvaluationFailure('residual unit timed out or incomplete',stage='child_deadline',context=unit['context'],category='timeout') from None
        if result.get('status')!='COMPLETED' or result.get('array_rng_verified_in_child') is not True or result.get('source_identity')!=expected or set(result.get('cells') or {})!=set(unit['labels']):
            raise EvaluationFailure('failed/incomplete residual unit')
        return result
    finally:
        recv.close()
        if p.is_alive():transport._reap(p,deadline)
        else:p.join(max(0.,deadline-time.monotonic()))
        if p.is_alive():raise EvaluationFailure('absolute child cleanup failed')
        p.close()


def evaluate(native,game,policy,seed,verify,*,requested_units=None,looks=None,family_delta=F(1,1000),family_cells=16,half_width_goal=F(1,20),unit_seconds=180,max_RSS_bytes=MAX_AS,max_offline_seconds=900,method='empirical_bernstein',estimator='raw',plan_name='call-v1'):
    is_raise=estimator_plan.validate(plan_name,estimator,custom=requested_units is not None)
    if looks is None:looks=estimator_plan.looks_for(plan_name)
    if requested_units is None and tuple(looks)!=estimator_plan.looks_for(plan_name):raise ValueError('fixed plan look schedule')
    if is_raise:family_cells=raise_plan.FAMILY_CELLS
    if not callable(verify) or type(seed) is not int:raise ValueError('fixed seed/witness required')
    if type(unit_seconds) is not int or not 1<=unit_seconds<=180 or type(max_offline_seconds) is not int or not unit_seconds<=max_offline_seconds<=900:raise ValueError('declared absolute wall budgets')
    if type(max_RSS_bytes) is not int or not 0<max_RSS_bytes<=MAX_AS:raise ValueError('declared process RSS ceiling')
    proposed=units(seed,plan_name) if requested_units is None else list(requested_units)
    if not proposed or len(proposed)>(3 if is_raise else 2):raise ValueError('bounded first residual plan')
    cfg=checked_config(game)
    if cfg['stacks']!=[100,100] or cfg['rules']['bb']!=2 or cfg['rules']['bba'] or F(cfg['rules']['rake_rate']):raise ValueError('isolated HU50 zero ante/rake first plan')
    if not isinstance(looks,(tuple,list)) or not looks or tuple(looks)!=tuple(sorted(set(looks))) or any(type(x) is not int or not 2<=x<=estimator_plan.path_cap(plan_name) for x in looks):raise ValueError('declared bounded looks')
    if F(half_width_goal)<=0:raise ValueError('positive proposed precision goal')
    residual_confidence.enclose([0]*looks[0],support=(-50,50),terminal_contribution=0,residual_mass=1,family_delta=family_delta,family_cells=family_cells,looks=looks,method=method)
    labels_count=0
    for u in proposed:
        if set(u)!=set(('seed','context','prefix','action','labels','target','policy_digest')) or u.get('seed')!=seed or u.get('policy_digest')!=policy.policy_digest or u.get('target')!='actual' or not isinstance(u.get('labels'),(tuple,list)) or not u['labels'] or len(u['labels'])>4 or len(set(u['labels']))!=len(u['labels']):raise ValueError('explicit fixed-policy unit identity')
        labels_count+=len(u['labels'])
    if type(family_cells) is not int or family_cells<labels_count:raise ValueError('predeclared confidence family covers all requested cells')
    witness=strict_witness(verify);digest=policy.policy_digest;expected=identity(native,game,policy)
    plan=dict(algorithm_identity_SHA=hashlib.sha256(json.dumps(expected,sort_keys=True,separators=(',',':')).encode()).hexdigest(),seed=seed,units=proposed,looks=list(looks),family_delta=str(F(family_delta)),family_cells=family_cells,half_width_goal=str(F(half_width_goal)),method=method,
        unit_seconds=unit_seconds,max_RSS_bytes=max_RSS_bytes,max_offline_seconds=max_offline_seconds,precision_goal_approved=False)
    if estimator!= 'raw':plan.update(estimator=estimator,rounding=ROUNDING)
    if is_raise:plan.update(plan_name=plan_name,time_policy=residual_pipeline.TIME_POLICY)
    if estimator_plan.deep_frontier(plan_name):plan['frontier_budgets']=raise_plan.budget_manifest(plan_name)
    if plan_name in estimator_plan.CONTEXT_LOOK_PLANS:plan['looks_by_context']=estimator_plan.look_manifest(plan_name)
    if plan_name==estimator_plan.BOARD_COMPLEMENT:plan['board_policy']=board_complement.manifest()
    if plan_name in estimator_plan.PAIR_PLANS:plan['pair_policy']=pair_orbit_credit.manifest(plan_name in estimator_plan.DIRECT_PAIR_PLANS,plan_name in estimator_plan.POPULATION_PLANS)
    if plan_name in estimator_plan.STREET_PLANS:plan['street_policy']=street_manifest(plan_name)
    if plan_name==estimator_plan.PAIR_FAST_RIVER:plan['river_rank_recovery']=river_rank_recovery.manifest()
    plan_SHA=hashlib.sha256(json.dumps(plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    options=dict(plan,plan_SHA=plan_SHA);start=time.monotonic();cpu=time.process_time();reports=[]
    _check(witness,policy,digest,'PARENT_PRE')
    try:
        for unit in proposed:
            if time.monotonic()-start+unit_seconds>max_offline_seconds:raise EvaluationFailure('offline wall reserve exhausted')
            report=one(native,game,policy,unit,witness,expected,options)
            _check(witness,policy,digest,'PARENT_RECEIPT')
            if identity(native,game,policy)!=expected:raise EvaluationFailure('parent source/native identity changed')
            reports.append(dict(unit=unit,result=report))
    finally:_check(witness,policy,digest,'PARENT_POST')
    cells=[c for r in reports for c in r['result']['cells'].values()]
    receipt=dict(schema='residual-fixed-policy-live-v1',seed=seed,policy_digest=digest,source_identity=expected,plan=plan,plan_SHA=plan_SHA,reports=reports,
        approved_first_plan=(requested_units is None and plan_name=='call-v1'),parent_array_rng_verified=True,requested_cells=labels_count,defined_cells=sum(c['status']!='ZERO_ACTUAL_REACH' for c in cells),
        undefined_zero_reach_cells=sum(c['status']=='ZERO_ACTUAL_REACH' for c in cells),learning_updates=0,formal_precision_cells=0,formal_pass=False,full_native_BR_upper=None,
        parent_cpu_seconds=time.process_time()-cpu,wall_seconds=time.monotonic()-start,configured_child_CPU_seconds=unit_seconds,configured_child_AS_ceiling_bytes=MAX_AS,
        child_actual_limits=[dict(CPU_seconds=r['result']['child_RLIMIT_CPU_seconds'],AS_bytes=r['result']['child_RLIMIT_AS_bytes']) for r in reports],
        parent_CPU_limit_enforced_here=False,outer_parent_CPU_limit_required=180,
        source_scope='frozen actual conditional EV statistical residual law only; native CDF error/BR/fullchance certification not closed')
    if requested_units is None:validate_receipt(receipt,seed,expected_provider_source=expected['provider_source_SHA'],expected_estimator=estimator,expected_plan_name=plan_name)
    return receipt


def _number(value):
    if value is None or isinstance(value,bool):raise EvaluationFailure('finite rational required')
    try:return rational_wire.parse(value)
    except (ValueError,TypeError,OverflowError,ZeroDivisionError):raise EvaluationFailure('finite rational required') from None


def _hex(value):return isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value)


def _shape(value,keys):
    if not isinstance(value,dict) or set(value)!=set(keys):raise EvaluationFailure('exact aggregate schema required')


def _same(a,b):
    try:return json.dumps(a,sort_keys=True,separators=(',',':'),allow_nan=False)==json.dumps(b,sort_keys=True,separators=(',',':'),allow_nan=False)
    except (ValueError,TypeError):return False


def _scalar(value,*,integer=False,low=0,high=None):
    if (type(value) is not int if integer else type(value) not in (int,float)):raise EvaluationFailure('finite scalar metric required')
    try:finite=math.isfinite(value)
    except (TypeError,OverflowError):finite=False
    if not finite or value<low or high is not None and value>high:raise EvaluationFailure('finite bounded scalar metric required')


def _cache_key(i,u):
    cache=dict(policy_digest=i['policy_digest'],provider_source_SHA=i['provider_source_SHA'],
        sharing_source_SHA=_sha(prefix_shared_transport.__file__),class_source_SHA=_sha(prefix_shared_transport.hand_model.__file__),class_order=list(prefix_shared_transport.CLASSES),
        decomposition_source_SHA=_sha(decomposition.__file__),posterior_source_SHA=_sha(decomposition.base.__file__),native_SHA=i['native_SHA'],game=i['game'],public_prefix=u['prefix'],target='actual')
    return hashlib.sha256(json.dumps(cache,sort_keys=True).encode()).hexdigest()


def validate_receipt(r,seed,*,expected_provider_source=None,expected_estimator='raw',expected_plan_name='call-v1'):
    """Strict first-plan aggregate contract; never validates a strategy/BR PASS."""
    try:is_raise=estimator_plan.validate(expected_plan_name,expected_estimator)
    except ValueError:raise EvaluationFailure('explicit expected plan and estimator required') from None
    family_cells=raise_plan.FAMILY_CELLS if is_raise else 16
    looks=list(estimator_plan.looks_for(expected_plan_name))
    _shape(r,('schema','seed','policy_digest','source_identity','plan','plan_SHA','reports','approved_first_plan','parent_array_rng_verified','requested_cells','defined_cells','undefined_zero_reach_cells','learning_updates','formal_precision_cells','formal_pass','full_native_BR_upper','parent_cpu_seconds','wall_seconds','configured_child_CPU_seconds','configured_child_AS_ceiling_bytes','child_actual_limits','parent_CPU_limit_enforced_here','outer_parent_CPU_limit_required','source_scope'))
    for k in ('seed','requested_cells','defined_cells','undefined_zero_reach_cells','learning_updates','formal_precision_cells','configured_child_CPU_seconds','configured_child_AS_ceiling_bytes','outer_parent_CPU_limit_required'):_scalar(r[k],integer=True)
    _scalar(r['parent_cpu_seconds'],high=180);_scalar(r['wall_seconds'],high=900)
    if r['source_scope']!='frozen actual conditional EV statistical residual law only; native CDF error/BR/fullchance certification not closed':raise EvaluationFailure('scope text required')
    expected_units=units(seed,expected_plan_name);digest=old_plan.DIGESTS[seed]
    expected_plan=dict(algorithm_identity_SHA=hashlib.sha256(json.dumps(r['source_identity'],sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest(),seed=seed,units=expected_units,looks=looks,family_delta='1/1000',family_cells=family_cells,half_width_goal='1/20',method='empirical_bernstein',
        unit_seconds=180,max_RSS_bytes=MAX_AS,max_offline_seconds=900,precision_goal_approved=False)
    if expected_estimator!='raw':expected_plan.update(estimator=expected_estimator,rounding=ROUNDING)
    if is_raise:expected_plan.update(plan_name=expected_plan_name,time_policy=residual_pipeline.TIME_POLICY)
    if estimator_plan.deep_frontier(expected_plan_name):expected_plan['frontier_budgets']=raise_plan.budget_manifest(expected_plan_name)
    if expected_plan_name in estimator_plan.CONTEXT_LOOK_PLANS:expected_plan['looks_by_context']=estimator_plan.look_manifest(expected_plan_name)
    if expected_plan_name==estimator_plan.BOARD_COMPLEMENT:expected_plan['board_policy']=board_complement.manifest()
    if expected_plan_name in estimator_plan.PAIR_PLANS:expected_plan['pair_policy']=pair_orbit_credit.manifest(expected_plan_name in estimator_plan.DIRECT_PAIR_PLANS,expected_plan_name in estimator_plan.POPULATION_PLANS)
    if expected_plan_name in estimator_plan.STREET_PLANS:expected_plan['street_policy']=street_manifest(expected_plan_name)
    if expected_plan_name==estimator_plan.PAIR_FAST_RIVER:expected_plan['river_rank_recovery']=river_rank_recovery.manifest()
    if (r.get('schema')!='residual-fixed-policy-live-v1' or r.get('seed')!=seed or r.get('policy_digest')!=digest or r.get('approved_first_plan') is not (not is_raise)
        or r.get('parent_array_rng_verified') is not True or not _same(r.get('plan'),expected_plan)):raise EvaluationFailure('first-plan identity required')
    plan_SHA=hashlib.sha256(json.dumps(expected_plan,sort_keys=True,separators=(',',':')).encode()).hexdigest()
    if r.get('plan_SHA')!=plan_SHA or r.get('formal_pass') is not False or r.get('formal_precision_cells')!=0 or r.get('learning_updates')!=0 or r.get('full_native_BR_upper') is not None:raise EvaluationFailure('plan/quality constants')
    i=r['source_identity'];_shape(i,('policy_digest','native_SHA','game','provider_source_SHA','sources','live_source_SHA'));cfg=i['game'];pin=json.loads(Path(decomposition.__file__).with_name('snapshot_build_pins.json').read_text())
    expected_game=dict(schema=1,stacks=[100,100],fixture=None,rules=dict(ante_order='ante_first',bb=2,bba=0,cap_scope='whole_hand',collection='terminal',dead_eligibility='all_live',no_flop_no_drop=True,rake_ante=True,rake_cap=None,rake_rate='0',rounding='floor',stack_basis='before_ante',version='pokerid-nlhe-reference-1'))
    if not _same(cfg,expected_game):raise EvaluationFailure('exact research game identity')
    if (i.get('policy_digest')!=digest or i.get('native_SHA')!=pin['binaries']['native'] or i.get('live_source_SHA')!=_sha(__file__) or not _hex(i.get('provider_source_SHA'))
        or cfg['stacks']!=[100,100] or cfg['rules']['bb']!=2 or cfg['rules']['bba'] or F(cfg['rules']['rake_rate'])):raise EvaluationFailure('source/native/game identity')
    if expected_provider_source is not None and (not _hex(expected_provider_source) or i['provider_source_SHA']!=expected_provider_source):raise EvaluationFailure('trusted provider source pin')
    modules=(decomposition,decomposition.base,prefix_shared_transport,prefix_shared_transport.hand_model,residual_pipeline,residual_rollout,residual_confidence,residual_mixture,witness_adapter,transport,fold_rb_weights,raise_plan,blocked_cdf,wire,rational_wire,estimator_plan,nonfold_prepared,nonfold_expectation,nonfold_partition,frontier_fold,frontier_fold_math,forced_runout,board_complement,pair_orbit_credit,pair_complement,rank_population,street_terminal_credit,river_rank_recovery)+board_complement.sources()
    if i.get('sources')!={Path(m.__file__).name:_sha(m.__file__) for m in modules}:raise EvaluationFailure('current evaluator source pins')
    reports=r.get('reports')
    if not isinstance(reports,list) or len(reports)!=len(expected_units) or not _same([x.get('unit') for x in reports],expected_units):raise EvaluationFailure('complete planned units required')
    defined=zero=0;limits=[]
    for row in reports:
        _shape(row,('unit','result'));u,v=row['unit'],row['result']
        looks=list(estimator_plan.unit_looks(expected_plan_name,u['context'],expected_plan['looks'],expected_plan.get('looks_by_context')))
        fields=('status','cells','source_identity','array_rng_verified_in_child','prefix_sharing','response_rows','expanded_public_nodes','unresolved_leaves','cpu_seconds','wall_seconds','peak_RSS_KiB','child_RLIMIT_AS_bytes','child_RLIMIT_CPU_seconds','formal_precision_cells','full_native_BR_upper')
        if estimator_plan.uses_frontier(expected_plan_name):fields+=('fold_frontier',)
        if estimator_plan.uses_runout(expected_plan_name):fields+=('runout_counts',)
        board_mode=expected_plan_name==estimator_plan.BOARD_COMPLEMENT and u['context']=='vs_3bet10p5'
        if board_mode:fields+=('board_complement',)
        pair_mode=expected_plan_name in estimator_plan.POPULATION_PLANS or expected_plan_name in estimator_plan.PAIR_PLANS and u['context']=='vs_3bet10p5'
        if pair_mode:fields+=('pair_orbit',)
        if expected_plan_name in estimator_plan.PAIR_PLANS:fields+=('flop_runout_counts',)
        if expected_plan_name in estimator_plan.STREET_PLANS:fields+=('street_stats',)
        _shape(v,fields)
        for k in ('response_rows','expanded_public_nodes','unresolved_leaves','peak_RSS_KiB','child_RLIMIT_AS_bytes','child_RLIMIT_CPU_seconds','formal_precision_cells'):_scalar(v[k],integer=True)
        _scalar(v['cpu_seconds'],high=180);_scalar(v['wall_seconds'],high=180)
        if not is_raise and (v['expanded_public_nodes']!=0 or v['unresolved_leaves']!=1 or v['response_rows']!=(0 if u['context']=='vs_open3p5' else 26)):raise EvaluationFailure('first Call public frontier counters')
        sharing=v['prefix_sharing'];_shape(sharing,('prefix_cache_key','preparation_policy_rows','action_policy_rows','opponent_posterior_shared','own_reach_shared','action_frontier_shared','original_private_law_scope','original_policy_cells_evaluated','formal_precision_cells'))
        for k in ('preparation_policy_rows','action_policy_rows','original_policy_cells_evaluated','formal_precision_cells'):_scalar(sharing[k],integer=True)
        if is_raise:raise_plan.check_frontier(u,v,sharing,plan_name=expected_plan_name)
        if (sharing['prefix_cache_key']!=_cache_key(i,u) or (not is_raise and sharing['preparation_policy_rows']!=1326) or sharing['action_policy_rows']!=v['response_rows'] or sharing['opponent_posterior_shared'] is not True or sharing['own_reach_shared'] is not False or sharing['action_frontier_shared'] is not False or sharing['original_private_law_scope']!='caller declared private-law fixture; NOT original full52 certificate' or sharing['original_policy_cells_evaluated']!=0 or sharing['formal_precision_cells']!=0):raise EvaluationFailure('prefix sharing contract')
        if v.get('status')!='COMPLETED' or v.get('array_rng_verified_in_child') is not True or not _same(v.get('source_identity'),i) or v.get('formal_precision_cells')!=0 or v.get('full_native_BR_upper') is not None:raise EvaluationFailure('verified complete unit required')
        if set(v.get('cells') or {})!=set(LABELS):raise EvaluationFailure('complete four-label unit required')
        if estimator_plan.uses_frontier(expected_plan_name):
            try:
                if board_mode:board_complement.verify_aggregate(v['board_complement'],v['fold_frontier'],v['cells'],v['unresolved_leaves'],_number)
                elif pair_mode:pair_orbit_credit.verify_aggregate(v['pair_orbit'],v['fold_frontier'],v['cells'],v['unresolved_leaves'],_number,direct=expected_plan_name in estimator_plan.DIRECT_PAIR_PLANS,population=expected_plan_name in estimator_plan.POPULATION_PLANS)
                else:frontier_fold_math.verify_aggregate(v['fold_frontier'],v['cells'],v['unresolved_leaves'],_number)
            except (ValueError,TypeError,KeyError):raise EvaluationFailure('fold frontier aggregate contract') from None
        cpu,as_cap=v.get('child_RLIMIT_CPU_seconds'),v.get('child_RLIMIT_AS_bytes')
        if type(cpu) is not int or not 0<cpu<=180 or type(as_cap) is not int or not 0<as_cap<=MAX_AS:raise EvaluationFailure('actual child resource limits')
        if v['cpu_seconds']>cpu:raise EvaluationFailure('CPU usage exceeds actual child limit')
        if v['peak_RSS_KiB']*1024>as_cap:raise EvaluationFailure('RSS exceeds actual virtual ceiling')
        limits.append(dict(CPU_seconds=cpu,AS_bytes=as_cap))
        if estimator_plan.uses_runout(expected_plan_name):
            _shape(v['runout_counts'],LABELS)
            for label,c in v['cells'].items():
                count=v['runout_counts'][label]
                _scalar(count,integer=True,high=c.get('report',{}).get('samples',0))
        if expected_plan_name in estimator_plan.PAIR_PLANS:
            _shape(v['flop_runout_counts'],LABELS)
            for label,count in v['flop_runout_counts'].items():_scalar(count,integer=True,high=v['runout_counts'][label])
        if expected_plan_name in estimator_plan.STREET_PLANS:
            _shape(v['street_stats'],LABELS)
            for label,c in v['cells'].items():
                try:
                    street_check(expected_plan_name,v['street_stats'][label],c.get('report',{}).get('samples',0))
                    if u['context']!=street_terminal_credit.CONTEXT and v['street_stats'][label]!=street_terminal_credit.empty_stats():raise ValueError('current-street context') 
                except (TypeError,ValueError,KeyError):raise EvaluationFailure('street aggregate contract') from None
        for label,c in v['cells'].items():
            _scalar(c.get('formal_precision_cells'),integer=True)
            if c.get('formal_precision_cells')!=0:raise EvaluationFailure('no formal precision promotion')
            if c.get('status')=='ZERO_ACTUAL_REACH':
                if set(c)!=set(('status','interval','EV','reach_mass','samples','formal_precision_cells')) or c['interval'] is not None or c['EV'] is not None or _number(c['reach_mass'])!=0 or type(c['samples']) is not int or c['samples']!=0:raise EvaluationFailure('undefined zero conditional EV')
                zero+=1;continue
            defined+=1
            if set(c)!=set(('status','reach_mass','terminal_contribution','residual_mass','support','report','formal_precision_cells')) or c['status'] not in ('EXACT_TERMINAL_SUM','RESIDUAL_STATISTICAL_INTERVAL','RESIDUAL_SUPPORT_INTERVAL'):raise EvaluationFailure('residual cell status/shape')
            z,t,m=map(_number,(c['reach_mass'],c['terminal_contribution'],c['residual_mass']))
            if z<=0 or not 0<=m<=1 or tuple(map(_number,c['support']))!=(F(-50),F(50)) or not -50*(1-m)<=t<=50*(1-m):raise EvaluationFailure('conditional mass/native support')
            deterministic=c['status']=='RESIDUAL_SUPPORT_INTERVAL'
            if deterministic and (expected_plan_name not in estimator_plan.DIRECT_PAIR_PLANS or not m):raise EvaluationFailure('explicit deterministic support scope')
            p=c['report'];plan=p['plan'];curve=p['curve'];n=p.get('samples')
            pipeline_keys=('plan','plan_SHA','result','curve','samples','formal_precision_cells','formal_pass','full_native_BR_upper')
            if deterministic:pipeline_keys+=('proposed_precision_reached','stop_reason')
            elif m:
                pipeline_keys+=('sample_stream_SHA','cpu_seconds','wall_seconds','peak_RSS_KiB','proposed_precision_reached','source_scope')
            if m and is_raise and not deterministic:pipeline_keys+=('stop_reason',)
            _shape(p,pipeline_keys)
            _scalar(p.get('formal_precision_cells'),integer=True)
            if m and not deterministic:
                _scalar(p['cpu_seconds'],high=180);_scalar(p['wall_seconds'],high=180);_scalar(p['peak_RSS_KiB'],integer=True,high=MAX_AS//1024)
                if p['source_scope']!='isolated prototype; caller must independently prove source/arrays/RNG/native identity':raise EvaluationFailure('pipeline source scope')
            token=f"residual-fixed-v1:{plan_SHA}:{seed}:{u['context']}:{u['action']}:{label}"
            want=dict(policy_digest=digest,seed=int.from_bytes(hashlib.sha256(token.encode()).digest()[:16],'big'),looks=looks,family_delta='1/1000',family_cells=family_cells,half_width_goal='1/20',method='empirical_bernstein',support=['-50','50'],target='actual fixed-policy residual conditional EV')
            if expected_estimator!='raw':
                input_seed=want['seed']
                want.update(estimator=expected_estimator,rounding=ROUNDING,input_seed=input_seed,
                    seed=int.from_bytes(hashlib.sha256(f'{expected_estimator}:{digest}:{input_seed}'.encode()).digest()[:16],'big'))
            if is_raise:want['stop_rule']=residual_pipeline.TIME_POLICY
            if expected_plan_name in estimator_plan.DIRECT_PAIR_PLANS:want['support_stop']=residual_pipeline.SUPPORT_STOP
            if not _same(plan,want) or p.get('plan_SHA')!=hashlib.sha256(json.dumps(want,sort_keys=True,separators=(',',':')).encode()).hexdigest() or p.get('formal_precision_cells')!=0 or p.get('formal_pass') is not False or p.get('full_native_BR_upper') is not None:raise EvaluationFailure('cell fixed-family/plan identity')
            if type(n) is not int or not isinstance(curve,list) or not curve or p.get('result')!=curve[-1]:raise EvaluationFailure('complete confidence curve')
            if deterministic:
                # Validate independently from the child pipeline. Exact physical
                # bounds, not midpoint estimates or invented zero-sample CIs.
                lo,hi=t-50*m,t+50*m
                point=dict(interval=list(map(rational_wire.text,(lo,hi))),interval_width=rational_wire.text(hi-lo),
                    n=0,exact_terminal=False,residual_mass=rational_wire.text(m),scope=residual_pipeline.SUPPORT_SCOPE,formal_precision_cells=0)
                if (n!=0 or len(curve)!=1 or not _same(curve[0],point) or hi-lo>F(1,10)
                    or p.get('proposed_precision_reached') is not True or p.get('stop_reason')!='deterministic_support'):
                    raise EvaluationFailure('deterministic support bound/unchanged goal')
                continue
            if not m:
                if c['status']!='EXACT_TERMINAL_SUM' or n!=0 or len(curve)!=1:raise EvaluationFailure('exact terminal scope')
            elif c['status']!='RESIDUAL_STATISTICAL_INTERVAL' or n not in looks or not _hex(p.get('sample_stream_SHA')) or [x.get('n') for x in curve]!=looks[:len(curve)] or n!=curve[-1]['n']:
                raise EvaluationFailure('declared residual sample looks')
            for j,point in enumerate(curve):
                point_keys=('interval','interval_width','n','exact_terminal','formal_precision_cells')
                if m:point_keys+=('estimate','residual_mass','method','family_delta','family_cells','looks','local_delta','scope','native_CDF_execution_error_upper')
                if m and expected_estimator!='raw':point_keys+=('normalized_sample_variance',)
                _shape(point,point_keys);_scalar(point['n'],integer=True);_scalar(point['formal_precision_cells'],integer=True)
                if not isinstance(point['interval'],list) or len(point['interval'])!=2:raise EvaluationFailure('two public confidence endpoints')
                lo,hi=map(_number,point['interval']);width=_number(point['interval_width'])
                if point.get('formal_precision_cells')!=0 or lo>hi or width!=hi-lo or not t-50*m<=lo<=hi<=t+50*m:raise EvaluationFailure('ordered confidence/native interval')
                if not m:
                    if point.get('n')!=0 or point.get('exact_terminal') is not True or lo!=t or hi!=t:raise EvaluationFailure('exact terminal confidence')
                else:
                    _scalar(point.get('family_cells'),integer=True)
                    if (point.get('exact_terminal') is not False or _number(point['residual_mass'])!=m or point.get('method')!='empirical_bernstein' or _number(point['family_delta'])!=F(1,1000)
                        or point.get('family_cells')!=family_cells or not _same(point.get('looks'),looks) or _number(point['local_delta'])!=F(1,1000*family_cells*len(looks)) or point.get('native_CDF_execution_error_upper') is not None or point.get('scope')!='fixed-policy conditional residual IID law; NOT uniform BR'):raise EvaluationFailure('confidence family/execution scope')
                    if not lo<=_number(point['estimate'])<=hi:raise EvaluationFailure('estimate outside interval')
                    if expected_estimator!='raw':residual_confidence.verify_moments(point,support=(-50,50),terminal_contribution=t,residual_mass=m)
                    if j<len(curve)-1 and width<=F(1,10):raise EvaluationFailure('continued after first declared goal')
            if m:
                reached=_number(curve[-1]['interval_width'])<=F(1,10)
                if p.get('proposed_precision_reached') is not reached:raise EvaluationFailure('precision stopping claim')
                if is_raise:
                    reason='precision_goal' if reached else ('max_looks' if n==looks[-1] else 'time_reserve')
                    if p.get('stop_reason')!=reason:raise EvaluationFailure('declared time/precision stopping claim')
                elif n<looks[-1] and not reached:raise EvaluationFailure('precision stopping claim')
    if not _same(r['child_actual_limits'],limits):raise EvaluationFailure('exact resource scalar limits')
    expected_cells=sum(len(u['labels']) for u in expected_units)
    if (r.get('requested_cells')!=expected_cells or r.get('defined_cells')!=defined or r.get('undefined_zero_reach_cells')!=zero or defined+zero!=expected_cells
        or r.get('configured_child_CPU_seconds')!=180 or r.get('configured_child_AS_ceiling_bytes')!=MAX_AS or r.get('child_actual_limits')!=limits
        or r.get('parent_CPU_limit_enforced_here') is not False or r.get('outer_parent_CPU_limit_required')!=180):raise EvaluationFailure('seed counts/resource contract')
    return True
