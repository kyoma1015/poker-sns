"""Read-only evaluator for existing, owner-approved materialized checkpoint bytes.
Uses pinned capacity-selected pre-acceleration parent chain, NOT a claim about
a newer policy. No HTTP, upload, download, training, or optimizer next-step.
This entrypoint requires a credential-free isolated process and local files
whose complete bytes match the existing approved restore plan.
"""
from pathlib import Path
import contextlib,hashlib,json,os,shutil,sys,tarfile,tempfile,time
from gto.qualification import frozen_all_action_ev as ev, frozen_native_br as br

PLAN=Path(__file__).with_name('acceleration_restore_pins.json')
CONTEXTS={'rfi':(), 'vs_open3p5':(9,), 'vs_3bet10p5':(8,23), 'vs_4bet_jam':(8,23,102)}

def hash_file(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for b in iter(lambda:f.read(1024**2),b''):h.update(b)
    return h.hexdigest()

def verified_file(folder,name,size,digest):
    if Path(name).name!=name or type(size) is not int or size<=0:
        raise ValueError('pinned local filename and size required')
    p=Path(folder)/name
    if not p.is_file() or p.is_symlink() or p.stat().st_size!=size or hash_file(p)!=digest.removeprefix('sha256:'):
        raise ValueError('local pinned asset identity mismatch: '+name)
    return p

def select_inputs(folder,seed):
    plan=json.loads(PLAN.read_text())
    if plan['draft_release_ID']!=470806129 or plan['release_draft'] is not True:
        raise ValueError('approved draft restore plan required')
    selected=next((x for x in plan['seeds'] if x['seed']==seed),None)
    if selected is None or not selected['selected_numeric_report']:
        raise ValueError('pinned selected report required')
    chain=selected['numeric_restore_order']
    if not 2<=len(chain)<=4 or len(chain)!=1+selected['actual_XOR_depth']:
        raise ValueError('bounded original numeric chain required')
    paths=[verified_file(folder,r['name'],r['size'],r['digest']) for r in chain]
    creator=selected['policy_creator_source']
    verified_file(folder,creator['name'],creator['size'],creator['digest'])
    r=selected['report_asset']
    # The approved metadata identifies the report by immutable asset ID.
    report=verified_file(folder,str(r['id'])+'.json',r['bytes'],r['SHA'])
    previous=json.loads(report.read_text())
    last=chain[-1]
    if (previous['digest']!=selected['policy_digest'] or previous['mode']!=selected['mode']
        or previous['selected_numeric_asset']['id']!=last['id']
        or previous['new_numeric_asset']['sha256']!=last['digest'].removeprefix('sha256:')
        or previous['source_sha']!=creator['digest'].removeprefix('sha256:')):
        raise ValueError('selected report / creator / numeric identity mismatch')
    return selected,paths,previous

def extract_delta(path,dest):
    dest.mkdir()
    with tarfile.open(path,'r|') as tar:
        for m in tar:
            if not m.isfile() or Path(m.name).name!=m.name or m.size>16777216:
                raise ValueError('bounded pinned numeric members only')
            with (dest/m.name).open('xb') as f:
                shutil.copyfileobj(tar.extractfile(m),f,65536)

def evaluation_contexts(context):
    if context=='all':
        return {k:CONTEXTS[k] for k in ('rfi','vs_open3p5','vs_3bet10p5')}
    if context not in CONTEXTS:raise ValueError('declared original-policy context required')
    return {context:CONTEXTS[context]}

def jam_budget(contexts,labels,n,max_samples):
    if type(n) is not int or n<0:raise ValueError('explicit bounded jam evaluation budget')
    if not n:return
    if (not set(contexts)<=set(('rfi','vs_open3p5','vs_3bet10p5')) or not labels
        or type(max_samples) is not int or not 2<=n<=2**25 or n*len(labels)*len(contexts)>max_samples):
        raise ValueError('explicit bounded jam evaluation budget')

def restore_and_evaluate(folder,seed,*,context,labels,n,max_paths,br_n=0,jam_n=0,jam_max_samples=0,br_expansions=0,br_edges=0,fixed_task=None,nonterminal_only=False,residual_only=False,residual_estimator='raw',residual_plan='call-v1',posterior_math_request=None):
    # No credential-bearing CI context or implicit transfer.
    if any(os.environ.get(k) for k in ('GH_TOKEN','GITHUB_TOKEN','ACTIONS_RUNTIME_TOKEN')):
        raise ValueError('credential-free isolated local process required')
    if posterior_math_request is not None:
        from gto.qualification.residual_eval.posterior_math import request as math_request
        posterior_math_request=math_request(posterior_math_request)
        if (nonterminal_only or residual_only or fixed_task is not None or context!='all' or labels
            or any((n,max_paths,br_n,jam_n,jam_max_samples,br_expansions,br_edges))
            or residual_estimator!='raw' or residual_plan!='call-v1'):
            raise ValueError('posterior math cannot enter old evaluation, estimator or learning routes')
    if type(nonterminal_only) is not bool or (nonterminal_only and (fixed_task is not None or context!='all' or labels or any((n,max_paths,br_n,jam_n,jam_max_samples,br_expansions,br_edges)))):
        raise ValueError('nonterminal pilot cannot enter completed fixed tasks or override budget')
    if fixed_task is not None:
        from gto.qualification.fixed_eval_plan import unit
        unit(seed,fixed_task)
        if context!='all' or labels or any((n,max_paths,br_n,jam_n,jam_max_samples,br_expansions,br_edges)):
            raise ValueError('fixed task cannot override immutable budget')
    if type(residual_only) is not bool or (residual_only and
        (nonterminal_only or fixed_task is not None or context!='all' or labels or any((n,max_paths,br_n,jam_n,jam_max_samples,br_expansions,br_edges)))):
        raise ValueError('residual pilot cannot enter old tasks or override fixed proposal')
    from gto.qualification.residual_eval.estimator_plan import restore_contract
    restore_contract(residual_only,residual_plan,residual_estimator)
    contexts=evaluation_contexts(context)
    if type(br_n) is not int or not 0<=br_n<=128:
        raise ValueError('bounded original-policy evaluation request')
    jam_budget(contexts,labels,jam_n,jam_max_samples)
    if type(br_expansions) is not int or type(br_edges) is not int or not 0<=br_expansions<=20000 or not 0<=br_edges<=100000 or bool(br_expansions)!=bool(br_edges):
        raise ValueError('explicit bounded BR refinement')
    setup_cpu=time.process_time();setup_wall=time.monotonic()
    selected,paths,previous=select_inputs(folder,seed)
    if shutil.disk_usage(tempfile.gettempdir()).free<3*1024**3:
        raise ValueError('temporary isolated restore disk reserve')
    from gto.qualification import frozen_snapshot as bundle,stream_numeric,cf_refine as cf,expanded_average as av,aligned_policy,nut_completion
    from gto.qualification.public_stream_study import freeze
    from gto.qualification.snapshot_learning import restore_parents
    from gto.native.training import NativeGame
    with tempfile.TemporaryDirectory(prefix='gto-readonly-eval-') as tmp, contextlib.ExitStack() as cleanup:
        root=Path(tmp)/'restore';chain=selected['numeric_restore_order']
        with paths[0].open('rb') as f:manifest=bundle.extract(f,root,chain[0]['digest'].removeprefix('sha256:'))
        # Numeric metadata pins relative sources/ paths. Match the original
        # successful snapshot worker; keep the directory until all checks finish.
        cleanup.enter_context(contextlib.chdir(root.resolve()))
        # Exact bundled top-level rules/controller fallback, as in the
        # existing approved worker. The current checked-out evaluator stays first.
        source_path=str(root/'sources');sys.path.append(source_path);cleanup.callback(sys.path.remove,source_path)
        loader=bundle.Loader(root,manifest);loader.module('pokerid_rules');q,graph,rng=loader.restore()
        parent=graph['parent'];native=graph['policy'].native;loader.module('pokerid_rules')
        steps=[]
        for i,(path,record) in enumerate(zip(paths[1:],chain[1:])):
            name=f'parent-{i}';extract_delta(path,root/name)
            steps.append(dict(directory=name,id=record['id'],SHA=record['digest']))
        config=dict(restore_steps=steps,baseline_asset=chain[0]['id'],baseline_SHA=chain[0]['digest'],
                    previous_delta_asset=chain[-1]['id'],previous_delta_SHA=chain[-1]['digest'])
        q,rng=restore_parents(root,config,q);loader.q=q
        before={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}
        rng_before=rng.getstate()
        if before!=previous['selected_array_SHA'] or rng_before!=freeze(previous['selected_rng']):
            raise ValueError('exact selected optimizer arrays and RNG required')
        mode=previous['mode'];view=q if mode=='historical' else av.View(q,q.R)
        ident=dict(schema='approved-snapshot-pure-learning-v1',source=previous.get('policy_source_sha',previous['source_sha']),
                   seed=seed,mode=mode,arrays=before,fallback=chain[0]['digest'])
        game=NativeGame([100,100])
        policy=nut_completion.Policy(aligned_policy.Policy(cf.Policy(view,parent,ident)),game,native=native)
        if policy.policy_digest!=selected['policy_digest']:
            raise ValueError('exact original selected policy digest required')
        from gto.qualification.readonly_stage_receipt import emit
        def checked_stage(stage,**payload):
            if (before!={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}
                or rng_before!=rng.getstate() or policy.policy_digest!=selected['policy_digest']):
                raise ValueError('read-only evaluation changed frozen optimizer or identity')
            emit(seed,policy.policy_digest,stage,**payload)
        checked_stage('restore')
        if posterior_math_request is not None:
            from gto.qualification.residual_eval.posterior_process import hard_evaluate as posterior_evaluate
            def posterior_unchanged():
                if before!={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS} or rng_before!=rng.getstate() or policy.policy_digest!=selected['policy_digest']:
                    raise ValueError('posterior math changed restored arrays/RNG/digest')
                return True
            report=posterior_evaluate(native,game,policy,posterior_math_request,expected_digest=selected['policy_digest'],verify_unchanged=posterior_unchanged)
            posterior_unchanged()
            return dict(posterior_math=report,selected_policy_digest=policy.policy_digest,optimizer_unchanged=True,learning_updates=0,formal_pass=False)
        if residual_only:
            from gto.qualification.residual_eval.live import evaluate as residual_evaluate
            def residual_unchanged():
                if before!={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS} or rng_before!=rng.getstate() or policy.policy_digest!=selected['policy_digest']:
                    raise ValueError('residual evaluation changed selected arrays/RNG/digest')
                return True
            restore_timings=dict(setup_cpu_seconds=time.process_time()-setup_cpu,setup_wall_seconds=time.monotonic()-setup_wall,
                setup_scope='pinned source/native/numeric/fallback restore and actual arrays/RNG/digest proof')
            receipt=residual_evaluate(native,game,policy,seed,residual_unchanged,estimator=residual_estimator,plan_name=residual_plan)
            residual_unchanged()
            receipt['restore_timings']=restore_timings
            return dict(residual=receipt,selected_policy_digest=policy.policy_digest,optimizer_unchanged=True,
                learning_updates=0,formal_pass=False)
        if nonterminal_only:
            from gto.qualification.nonterminal_live_eval import hard_evaluate
            def unchanged():
                if before!={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS} or rng_before!=rng.getstate() or policy.policy_digest!=selected['policy_digest']:
                    raise ValueError('nonterminal unit changed selected arrays/RNG/digest')
            restore_timings=dict(setup_cpu_seconds=time.process_time()-setup_cpu,setup_wall_seconds=time.monotonic()-setup_wall,
                                 setup_scope='pinned file SHA checks, native/source load, fallback and numeric restore, actual arrays/RNG/digest proof')
            receipt=hard_evaluate(native,game,policy,seed,unchanged)
            receipt['restore_timings']=restore_timings
            unchanged()
            return dict(nonterminal=receipt,selected_policy_digest=policy.policy_digest,
                        optimizer_unchanged=True,learning_updates=0,formal_pass=False)
        if fixed_task is not None:
            from gto.qualification.fixed_eval_dispatch import run
            receipt=run(native,game,policy,seed,fixed_task,checked_stage)
            if before!={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS} or rng_before!=rng.getstate() or policy.policy_digest!=selected['policy_digest']:
                raise ValueError('fixed unit changed frozen policy')
            return dict(fixed_unit=receipt,selected_policy_digest=policy.policy_digest,
                        optimizer_unchanged=True,learning_updates=0,formal_pass=False)
        result=ev.evaluate_policy(native,game,policy,expected_digest=selected['policy_digest'],
                    contexts=contexts,n=n,seed=seed+202612110000,max_paths=max_paths,labels=labels)
        checked_stage('action',action=result)
        jam=None
        if jam_n:
            from gto.qualification import joint_jam_ev
            parts={name:joint_jam_ev.evaluate(native,game,policy,expected_digest=selected['policy_digest'],context=name,labels=labels,n=jam_n,seed=seed+202612130000,max_samples=jam_n*len(labels)) for name in contexts}
            jam=dict(contexts=parts,samples=sum(p['samples'] for p in parts.values()),precision_cells=sum(p['precision_cells'] for p in parts.values()))
            if jam['samples']>jam_max_samples:raise ValueError('actual joint sample budget exceeded')
            checked_stage('jam',jam=jam)
        bounds=[]
        if br_n:
            for owner in (0,1):
                if br_expansions:
                    from gto.qualification import best_first_native_br
                    bounds.append(best_first_native_br.evaluate(native,game,policy,expected_digest=selected['policy_digest'],owner=owner,
                        n=br_n,seed=seed+202612140000+owner,max_expansions=br_expansions,max_edges=br_edges,delta=.0005))
                else:
                    bounds.append(br.evaluate(native,game,policy,expected_digest=selected['policy_digest'],owner=owner,
                        n=br_n,seed=seed+202612120000+owner,depth=2,max_nodes=1000,delta=.0005))
                checked_stage('br',br=bounds[-1])
        if before!={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS} or rng_before!=rng.getstate():
            raise ValueError('read-only evaluator changed optimizer or RNG')
        return dict(action_ev=result,jam_ev=jam,br=bounds,selected_policy_digest=policy.policy_digest,
                    optimizer_unchanged=True,learning_updates=0,formal_pass=False,
                    scope='pinned capacity-selected predecessor of acceleration; no newer-policy claim')
