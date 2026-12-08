"""Resource-gated continuation from actual approved snapshots, never recipes.

Selection catalog/worlds and final catalog/worlds are disjoint. A complete t0
XOR transaction fits before learning; a new batch cannot replace the selected
point until its complete exact checkpoint fits the remaining owner cap.
One actual selected optimizer snapshot is retained; fallback is the immutable
independently restored full baseline asset, not an unpersisted local object.
"""
import gc,hashlib,json,os,random,resource,sys,time
from pathlib import Path

def emit_phase(phase,seed,data):
    # Completed reports already contain seed; a logging error must not destroy
    # completed checkpoint/report publication at the process boundary.
    print('LEARNING_PHASE='+json.dumps({**data,'phase':phase,'seed':seed},sort_keys=True),flush=True)

def delta_archive(q,parent,output,identity,rng,cap):
    """Existing aligned XOR algorithm, bounded tar sink, no raw staging."""
    import io,subprocess,tarfile,threading
    import numpy as np
    from gto.qualification import stream_numeric as stream,standalone_numeric as numeric,public_stream_study as serial
    class Guard:
        def __init__(self):self.n=0;self.h=hashlib.sha256()
        def write(self,data):
            if self.n+len(data)>cap:raise OSError(28,'owner remaining byte cap; old selected state retained')
            n=output.write(data)
            if n!=len(data):raise OSError('short delta write')
            self.n+=n;self.h.update(data);return n
    guard=Guard();records=[]
    with tarfile.open(fileobj=guard,mode='w|') as tar:
        def add(name,data):
            item=tarfile.TarInfo(name);item.size=len(data);item.mode=0o600;tar.addfile(item,io.BytesIO(data))
        for field in stream.FIELDS:
            value=getattr(q,field);data=value.view(np.uint8);old=getattr(parent,field).view(np.uint8);segments=list(stream.ranges(q,parent,field));parts=[]
            for i in range(0,len(data),1048576):
                end=min(i+1048576,len(data));base=np.zeros(end-i,dtype=np.uint8)
                for dst,src,length in segments:
                    lo,hi=max(i,dst),min(end,dst+length)
                    if lo<hi:base[lo-i:hi-i]=old[src+lo-dst:src+hi-dst]
                np.bitwise_xor(data[i:end],base,out=base)
                encoded=subprocess.check_output(['zstd','-q','-1','-c'],input=memoryview(base));name=f'{field}-{i}.xor.zst';add(name,encoded)
                parts.append(dict(path=name,offset=i,raw_bytes=len(base),sha256=hashlib.sha256(encoded).hexdigest()))
            records.append(dict(field=field,dtype=value.dtype.str,sha256=stream.array_sha(value),parts=parts))
        meta=dict(identity,schema='streamed-xor-numeric-v1',parent_required=True,S=q.S,t=q.t,nodes=q.nodes,splits=sorted(q.splits),records=records,blocks=[{k:b[k] for k in ('board','weight','stratum')} for b in q.blocks],layout=numeric.layout_view(q),rng=serial.plain(rng.getstate()))
        proc=subprocess.Popen(['zstd','-q','-1','-c'],stdin=subprocess.PIPE,stdout=subprocess.PIPE);errors=[]
        def feed():
            try:
                for block in numeric.json_chunks(meta):proc.stdin.write(block)
            except BaseException as error:errors.append(error)
            finally:proc.stdin.close()
        feeder=threading.Thread(target=feed);feeder.start();data=bytearray()
        try:
            while block:=proc.stdout.read(65536):
                if len(data)+len(block)>16777216:raise OSError(28,'delta metadata cap')
                data.extend(block)
            feeder.join()
            if proc.wait() or errors:raise ValueError('delta metadata compression')
        finally:
            if proc.poll() is None:proc.kill();proc.wait()
            proc.stdout.close();feeder.join()
        add('identity.json.zst',data);add('receipt.json',json.dumps(dict(schema='streamed-xor-numeric-v1',identity_sha256=hashlib.sha256(data).hexdigest(),t=q.t,S=q.S)).encode())
    return dict(bytes=guard.n,sha256=guard.h.hexdigest(),parent_required=True,parent_actual_asset=identity.get('numeric_parent_asset',identity['frozen_fallback_asset']),schema='streamed-xor-numeric-v1')

def restore_parents(folder, config, q):
    """Replay pinned numeric parents in order, independently of training code."""
    from gto.qualification import stream_numeric

    steps=config.get('restore_steps')
    if steps is None:
        q,_,rng=stream_numeric.restore(folder/'previous-numeric',q)
        return q,rng
    parent_id=config['baseline_asset']
    parent_sha=config['baseline_SHA']
    if not 1<=len(steps)<=4:raise ValueError('bounded numeric parent chain')
    for index,step in enumerate(steps):
        if step['directory']!=f'parent-{index}':raise ValueError('numeric parent directory')
        q,meta,rng=stream_numeric.restore(folder/step['directory'],q)
        if (meta['frozen_fallback_asset'],meta['frozen_fallback_SHA'])!=(
            config['baseline_asset'],config['baseline_SHA']):
            raise ValueError('frozen fallback asset identity')
        # Historical archives label the frozen fallback, not the XOR parent.
        # Their pinned archive SHA and ordered restore plan select the parent;
        # decoding additionally checks the reconstructed array SHA per field.
        identifiers={'numeric_parent_asset','numeric_parent_SHA'} & meta.keys()
        if identifiers and (identifiers!={'numeric_parent_asset','numeric_parent_SHA'} or
            (meta['numeric_parent_asset'],meta['numeric_parent_SHA'])!=(parent_id,parent_sha)):
            raise ValueError('numeric parent asset identity')
        parent_id,parent_sha=step['id'],step['SHA']
    if (parent_id,parent_sha)!=(config['previous_delta_asset'],config['previous_delta_SHA']):
        raise ValueError('last numeric parent asset identity')
    return q,rng

def restore_selected_stage(archive_path,dest,parent,expected_rng):
    import tarfile
    from gto.qualification import stream_numeric
    dest=Path(dest);dest.mkdir()
    with tarfile.open(archive_path,'r|') as archive:
        for member in archive:
            if not member.isfile() or Path(member.name).name!=member.name or member.size>16777216:raise ValueError('bounded selected-stage member')
            with (dest/member.name).open('xb') as out:__import__('shutil').copyfileobj(archive.extractfile(member),out,65536)
    selected,_,rng=stream_numeric.restore(dest,parent)
    if rng.getstate()!=expected_rng:raise ValueError('selected-stage RNG')
    return selected

def main(folder,config_file):
    folder=Path(folder).resolve();os.chdir(folder);sys.path.insert(0,str(folder/'sources'))
    config=json.loads(Path(config_file).read_text())
    if config.get('runtime_root'):sys.path.insert(0,config['runtime_root'])
    from gto.qualification import frozen_snapshot as bundle,standalone_numeric as numeric,stream_numeric,cf_refine as cf,public_stream_batch as chance,stream_chance as sc,stream_measure as sm,expanded_average as av,aligned_policy,nut_completion
    from gto.qualification.policy import sha,act
    from gto.qualification.native_mccfr import betting
    from gto.qualification.public_response import observe
    from gto.qualification.sparse_study import samples,rb_value,Force
    from gto.qualification.integrated_study import probes
    from gto.qualification.action_native import interval
    from gto.native.training import NativeGame
    from gto.abstract import model
    from gto.qualification.compact_memory import trim,rss_bytes
    import numpy as np
    seed=config['seed'];remaining=config['remaining_bytes']
    manifest=json.loads((folder/'manifest.json').read_text());loader=bundle.Loader(folder,manifest)
    start=time.monotonic();tick=time.process_time();q,graph,rng=loader.restore();setup_CPU=time.process_time()-tick
    parent=graph['parent'];baseline=graph['policy'];mode=graph['selection_mode'];native=baseline.native;rules=loader.module('pokerid_rules')
    if config.get('resume_numeric'):
        previous=json.loads((folder/'previous-report.json').read_text())
        q,rng=restore_parents(folder,config,q)
        if {f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}!=previous['selected_array_SHA']:raise ValueError('resume all arrays')
        from gto.qualification.public_stream_study import freeze
        if rng.getstate()!=freeze(previous['selected_rng']):raise ValueError('resume RNG')
        loader.q=q;mode=previous['mode']
        setup_CPU=time.process_time()-tick
        # The restored root at t91 is not the selected numeric parent anymore.
        # Preserve referenced fallback arrays, release only duplicate cache/root
        # references; no disk artifact or optimizer data is removed.
        witness={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}
        graph.pop('policy',None);graph.pop('selected_aux',None);loader.arrays.clear();baseline=None
        released=trim()
        if witness!={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}:raise ValueError('heap release changed optimizer')
        emit_phase('resume_heap_release',seed,released)
        setup_CPU=time.process_time()-tick
    emit=lambda phase,**d:emit_phase(phase,seed,d)
    last_delta=config.get('last_delta_bytes',0)
    expected_stage_bytes=1048576 if config.get('evaluate_only') else max(24*1024**2,2*last_delta+1048576)
    emit('storage_preflight',previous_delta_bytes=last_delta,estimated_stage_bytes=expected_stage_bytes,
         max_candidate_bytes=remaining-1048576,pure_CPU_targets=config.get('pure_CPU_targets'),
         wall_budget=config.get('wall_budget'))
    if remaining<expected_stage_bytes:
        emit('STOP_BEFORE_LEARNING_STORAGE_RESERVE',remaining_bytes=remaining,updates=0)
        Path(folder/'learning-report.json').write_text(json.dumps(dict(seed=seed,learning_updates=0,blocked='insufficient bounded XOR checkpoint workspace in owner cap',remaining_bytes=remaining,formal_pass=0),indent=2)+'\n');return
    maxS=11000000
    ident=dict(sources={name:record['sha256'] for name,record in manifest['files'].items() if name.startswith('sources/')},binary_sha256=sha(Path(q.lib._name)),frozen_fallback_asset=config['baseline_asset'],frozen_fallback_SHA=config['baseline_SHA'],learning_source_sha=sha(Path(__file__)),formal_pass=False)
    if config.get('resume_numeric'):
        ident.update(numeric_parent_asset=config['previous_delta_asset'],numeric_parent_SHA=config['previous_delta_SHA'])
    # Actual t0 delta establishes a fitting recovery transaction before learning.
    # New batches never replace this point unless their complete exact delta fits.
    tick=time.process_time();initial_stage=folder/'xor-t0.UNPUBLISHED';initial_file=folder/'xor-t0.tar'
    if not config.get('evaluate_only'):
        with initial_stage.open('xb') as out:
            delta_archive(q,q,out,ident,rng,remaining-1048576);out.flush();os.fsync(out.fileno())
        os.link(initial_stage,initial_file)
    initial_save_CPU=time.process_time()-tick
    if rss_bytes()>12*1024**3:raise MemoryError('12GiB runner headroom guard')
    previous_encoded_bytes=last_delta or expected_stage_bytes
    source=sha(Path(__file__));pure=0.;updates=0;draws=[];curve=[];eval_CPU=0.;save_CPU=initial_save_CPU;chosen=q;chosen_mode=mode;chosen_updates=0;resource_stop=False;selected_encoded=None;selected_path=None
    def law(value,which,source_identity=None):
        view=value if which=='historical' else av.View(value,value.R)
        identity=dict(schema='approved-snapshot-pure-learning-v1',source=source_identity or source,seed=seed,mode=which,arrays={f:stream_numeric.array_sha(getattr(value,f)) for f in bundle.FIELDS},fallback=config['baseline_SHA'])
        return nut_completion.Policy(aligned_policy.Policy(cf.Policy(view,parent,identity)),NativeGame([100,100]),native=native)
    if config.get('resume_numeric'):
        baseline=law(q,mode,previous.get('policy_source_sha',previous['source_sha']))
        if baseline.policy_digest!=previous['digest']:raise ValueError('resume selected policy digest')
    def finite(value,which,catalog_seed,capture=False):
        snap=cf.next_bank(value,sc.catalog(value.lib,catalog_seed),parent)
        view=snap if which=='historical' else av.View(snap,snap.R)
        if config.get('completed_evaluation'):
            from gto.qualification import completed_vector
            served=baseline if value is loader.q and which==mode else law(value,which)
            nodes=[]
            if capture:
                wanted=set()
                for history in ([],[9],[8,23]):
                    betting_state=betting(rules)
                    for action in history:act(betting_state,action)
                    wanted.add(tuple(tuple(h[:3]) for h in betting_state.history))
                nodes=[k for k,n in enumerate(view.nodes) if n['actor']>=0 and n['round']==0 and tuple(tuple(h[:3]) for h in n['native_prefix']) in wanted]
                if len(nodes)!=3:raise ValueError('three declared EV histories required')
            result=completed_vector.measure(view,served,rules,audit_stride=1081,action_nodes=nodes)
        else:result=sm.measure(view,True)
        del snap;gc.collect();trim();return result
    if config.get('evaluate_only'):
        tick=time.process_time();result=finite(q,mode,config['evaluation_catalog_seed'],True)
        report=dict(seed=seed,policy_digest=baseline.policy_digest,policy_creator_SHA=previous.get('policy_source_sha',previous['source_sha']),
            evaluator_source_SHA=source,setup_CPU=setup_CPU,evaluation_CPU=time.process_time()-tick,learning_updates=0,
            catalog_seed=config['evaluation_catalog_seed'],result=result,formal_precision_cells=0,full_native_BR_upper=None,
            optimizer_array_SHA={f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS},active_binary_SHA=sha(Path(q.lib._name)),native_binary_SHA=sha(Path(native.__file__)),restore_steps=config.get('restore_steps'),
            peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
        Path(folder/'action-ev.json').write_text(json.dumps(report,indent=2)+'\n')
        emit('conditional_action_EV_complete',seed=seed,policy_digest=baseline.policy_digest,histories=len(result['conditional_action_EV']),learning_updates=0)
        return
    base=config.get('data_namespace',202612060000)
    select_catalog=base+100+seed;final_catalog=base+200+seed
    select_world=base+300+seed;final_world=base+400+seed
    sparse_module=loader.module('sparse')
    fixed_bank=probes(baseline)[:5]
    attack_ids=None
    if config.get('fixed_attacks'):
        from gto.qualification.fixed_attack import FrozenSeat
        from gto.qualification.native_mccfr import digest
        import inspect
        attack_sources={Path(inspect.getfile(type(a))).name:sha(Path(inspect.getfile(type(a)))) for a in fixed_bank}
        attack_sources['fixed_attack.py']=sha(Path(inspect.getfile(FrozenSeat)))
        attack_ids=[digest(dict(frozen_baseline=baseline.policy_digest,kind=kind,owner=owner,sources=attack_sources)) for kind,owner in zip(('open3p5','open8','threebet10p5','river_jam','river_nuts'),(0,0,1,1,1))]
    def diagnostics(p,world_seed,n):
        if attack_ids is not None:providers=[p,*[FrozenSeat(p,a,owner,key) for a,owner,key in zip(fixed_bank,(0,0,1,1,1),attack_ids)]]
        else:
            attack=probes(p);providers=[p,attack[0],Force(p,18),attack[2],attack[3],attack[4]]
        vals=[[] for _ in providers]
        for deck,tape in samples(world_seed,n):
            for provider,out in zip(providers,vals):out.append(rb_value(provider,native,NativeGame([100,100]),deck,tape,sparse_module))
        return vals
    tick=time.process_time();base_fine=finite(q,mode,select_catalog);base_pilot=diagnostics(baseline,select_world,256)
    def gains(vals):return [float(np.mean(sign*(np.asarray(v)-vals[0]))) for sign,v in zip((1,1,-1,-1,-1),vals[1:])]
    base_gain=max(0,*gains(base_pilot));best_score=base_fine['NashConv_bb']+base_gain;eval_CPU+=time.process_time()-tick
    curve.append(dict(target_CPU=0,pure_CPU=0,updates=0,mode=mode,fine=base_fine,pilot_gains=gains(base_pilot),score=best_score,selection_only=True));emit('baseline_selection',**curve[-1])
    for target in config.get('pure_CPU_targets',(30,90)):
        before=best_score
        while pure<target:
            if time.monotonic()-start>config.get('wall_budget',900)-(config.get('final_wall_reserve',240) if config.get('acceleration') else 0) or rss_bytes()>12*1024**3:
                resource_stop=True;emit('safe_time_or_memory_stop',updates=updates);break
            tick=time.process_time();old_rng=rng.getstate();draw=rng.getrandbits(64);n=None
            try:
                n=cf.next_bank(q,chance.catalog(q.lib,draw),parent)
                if n.S>maxS:raise MemoryError('11M scalar memory cap')
                n.step()
            except MemoryError:
                n=None;gc.collect();trim()
                rng.setstate(old_rng);resource_stop=True;emit('safe_scalar_stop',updates=updates,maxS=maxS);break
            except Exception:rng.setstate(old_rng);raise
            q=n;del n;pure+=time.process_time()-tick;updates+=1;draws.append(draw);gc.collect();trim()
            emit('update',updates=updates,pure_CPU=pure,S=q.S,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
        if updates==0:break
        # A completed partial stage may still be saved when a resource guard fires.
        tick=time.process_time();candidate_path=folder/f'xor-t{updates}.tar';candidate_stage=candidate_path.with_suffix('.UNPUBLISHED')
        try:
            with candidate_stage.open('xb') as out:
                encoded=delta_archive(q,loader.q,out,ident,rng,remaining-1048576);out.flush();os.fsync(out.fileno())
            os.link(candidate_stage,candidate_path)
        except OSError as error:
            if error.errno!=28:raise
            emit('STOP_UNPUBLISHED_BATCH_CAP',updates=updates,remaining_bytes=remaining,old_selected_updates=chosen_updates);break
        save_CPU+=time.process_time()-tick
        tick=time.process_time();choices=[]
        for which in ('historical','current'):
            fine=finite(q,which,select_catalog);p=law(q,which);vals=diagnostics(p,select_world,256);gain=max(0,*gains(vals))
            choices.append(dict(mode=which,fine=fine,pilot_gains=gains(vals),score=fine['NashConv_bb']+gain,gain= gain));del p;gc.collect();trim()
        selected=min(choices,key=lambda x:x['score']);improved=selected['score']<best_score and selected['gain']<=base_gain+.2
        if improved:chosen=q;chosen_mode=selected['mode'];chosen_updates=updates;best_score=selected['score'];chosen_rng=rng.getstate();selected_encoded=encoded;selected_path=candidate_path
        headroom=remaining-1048576-encoded['bytes']
        row=dict(target_CPU=target,pure_CPU=pure,updates=updates,choices=choices,chosen_updates=chosen_updates,allow_next=(before-best_score>=.05 and headroom>=8*1024**2),checkpoint_byte_headroom=headroom,selection_only=True);curve.append(row);eval_CPU+=time.process_time()-tick;emit('selection_gate',**row)
        if config.get('acceleration'):
            from gto.qualification.acceleration import next_archive_estimate
            projected_bytes=next_archive_estimate(encoded['bytes'],previous_encoded_bytes)
            previous_encoded_bytes=encoded['bytes']
        else:projected_bytes=2*encoded['bytes']+1048576
        final_wall_reserve=config.get('final_wall_reserve',240)
        # The complete selected checkpoint is already on runner disk; it need
        # not pin an old optimizer alongside every subsequent streaming bank.
        if config.get('acceleration'):chosen=None
        gc.collect();trim()
        elapsed=time.monotonic()-start
        if (not row['allow_next'] or resource_stop or projected_bytes>remaining or
            elapsed+final_wall_reserve>=config.get('wall_budget',900)):
            emit('stop_before_next_stage',projected_bytes=projected_bytes,remaining_bytes=remaining,
                 elapsed_wall=elapsed,final_wall_reserve=final_wall_reserve)
            break
    # Freeze selection BEFORE independent final data. No tuning after this point.
    selection_CPU=eval_CPU
    chosen_state=rng.getstate() if chosen_updates==0 else chosen_rng
    if chosen_updates==0:chosen=loader.q;chosen_mode=mode
    elif chosen is None:
        if chosen_updates==updates:chosen=q
        else:
            # Restore saved selected bytes, not a recomputed or unselected state.
            q=None;gc.collect();trim()
            chosen=restore_selected_stage(selected_path,folder/'selected-stage-restore',loader.q,chosen_rng)
    candidate=baseline if chosen_updates==0 else law(chosen,chosen_mode)
    tick=time.process_time();final_fine=finite(chosen,chosen_mode,final_catalog,config.get('completed_evaluation',False));base_final=finite(loader.q,mode,final_catalog)
    v0=diagnostics(baseline,final_world,2048);v1=v0 if chosen_updates==0 else diagnostics(candidate,final_world,2048)
    delta=.001/200;names=('open3p5','open8','threebet10p5','river_jam','river_nuts');signs=(1,1,-1,-1,-1)
    stats=dict(EV=interval(v1[0],-50,50,delta),paired_EV_difference=interval([a-b for a,b in zip(v1[0],v0[0])],-100,100,delta),gains={name:interval([s*(a-b) for a,b in zip(values,v1[0])],-100,100,delta) for name,s,values in zip(names,signs,v1[1:])})
    stats['candidate_independent_attacks']=attack_ids is not None;stats['attack_ids']=attack_ids
    freq={}
    for name,history in [('rfi',[]),('vs_open3p5',[9]),('vs_3bet10p5',[8,23])]:
        b=betting(rules)
        for action in history:act(b,action)
        freq[name]={label:dict(actions=(o:=observe(b,hands[0],[])).actions,frequency=candidate.row(o,True)) for label,hands in zip(model.CLASSES,model.classes())}
    eval_CPU+=time.process_time()-tick
    report=dict(seed=seed,baseline_asset=config['baseline_asset'],baseline_SHA=config['baseline_SHA'],source_sha=source,setup_CPU=setup_CPU,pure_learning_CPU=pure,updates=updates,adopted_updates=chosen_updates,mode=chosen_mode,curve=curve,selection_catalog_seed=select_catalog,final_catalog_seed=final_catalog,selection_world_seed=select_world,final_world_seed=final_world,native_worlds=2048,family=.999,events=200,independent_final_fine=final_fine,baseline_same_final_fine=base_final,finite_scope=('completed served policy finite support/catalog BR; full native UNKNOWN' if config.get('completed_evaluation') else 'uncompleted support-kernel diagnostic, NOT same-digest completed-native NC certificate'),native=stats,frequency_hands={k:len(v) for k,v in freq.items()},digest=candidate.policy_digest,evaluation_CPU=eval_CPU,full_native_BR_upper=None,full_native_NashConv_upper=None,formal_EV_precision_cells=0,formal_pass=0,root_support=len(chosen.nodes[0]['native_actions']),omitted_root_actions=99-len(chosen.nodes[0]['native_actions']),peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
    # Only the selected NEW optimizer needs a new asset. An unchanged t0 is
    # already fully saved; rejected learning is not called an adopted policy.
    if chosen_updates:
        tick=time.process_time();path=folder/'selected-learning-numeric.tar'
        os.link(selected_path,path)  # exact same saved bytes, no second large copy
        report['new_numeric_asset']=selected_encoded;report['selected_array_SHA']={f:stream_numeric.array_sha(getattr(chosen,f)) for f in bundle.FIELDS}
        rr=random.Random();rr.setstate(chosen_state)
        report['selected_rng']=rr.getstate();clone=random.Random();clone.setstate(rr.getstate());draw=clone.getrandbits(64)
        nxt=cf.next_bank(chosen,chance.catalog(chosen.lib,draw),parent);nxt.step()
        report['nextstep']=dict(draw=draw,SHA={f:stream_numeric.array_sha(getattr(nxt,f)) for f in bundle.FIELDS});del nxt;gc.collect();trim()
        save_CPU+=time.process_time()-tick
    Path(folder/'learning-frequencies.json').write_text(json.dumps(dict(digest=candidate.policy_digest,contexts=freq),separators=(',',':'))+'\n')
    report.update(save_CPU=save_CPU,wall=time.monotonic()-start)
    report.update(candidate_selection_CPU=selection_CPU,independent_evaluation_CPU=eval_CPU-selection_CPU,
        save_CPU_scope='encoding and nextstep witness; zstd child CPU excluded',additional_learning_average='NOT_MEASURED')
    report['policy_source_sha']=source if chosen_updates else (previous.get('policy_source_sha',previous['source_sha']) if config.get('resume_numeric') else None)
    Path(folder/'learning-report.json').write_text(json.dumps(report,indent=2)+'\n')
    emit('independent_final',**{k:v for k,v in report.items() if k!='selected_rng'})

def verify_numeric(folder,forbid):
    folder=Path(folder).resolve();os.chdir(folder);sys.path.insert(0,str(folder/'sources'));original=Path(forbid).resolve();denied=[]
    def audit(event,args):
        if event=='open' and isinstance(args[0],(str,bytes)) and Path(os.fsdecode(args[0])).resolve().is_relative_to(original):denied.append('original');raise PermissionError('original repository forbidden')
        if event=='socket.connect':denied.append('network');raise PermissionError('network forbidden')
        if event=='subprocess.Popen' and Path(os.fsdecode(args[0])).name!='zstd':denied.append('compiler');raise PermissionError('only decompression allowed')
    sys.addaudithook(audit)
    from gto.qualification import frozen_snapshot as bundle,standalone_numeric as numeric,stream_numeric,cf_refine as cf,public_stream_batch as chance
    import tarfile
    report=json.loads((folder/'learning-report.json').read_text());archive=folder/'selected-learning-numeric.tar'
    if __import__('gto.qualification.policy',fromlist=['sha']).sha(archive)!=report['new_numeric_asset']['sha256']:raise ValueError('candidate archive SHA')
    dest=folder/'verify-learning-numeric';dest.mkdir()
    with tarfile.open(archive,'r|') as tar:
        for member in tar:
            if not member.isfile() or Path(member.name).name!=member.name or member.size>16777216:raise ValueError('bounded numeric member')
            with (dest/member.name).open('xb') as out:
                __import__('shutil').copyfileobj(tar.extractfile(member),out,65536)
    loader=bundle.Loader(folder,json.loads((folder/'manifest.json').read_text()));old,graph,old_rng=loader.restore()
    config_path=folder/'learning-config.json'
    if config_path.exists():
        config=json.loads(config_path.read_text())
        if config.get('resume_numeric'):
            old,old_rng=restore_parents(folder,config,old)
    q,meta,rng=stream_numeric.restore(dest,old)
    if {f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}!=report['selected_array_SHA']:raise ValueError('all candidate arrays')
    from gto.qualification.public_stream_study import freeze
    if rng.getstate()!=freeze(report['selected_rng']):raise ValueError('candidate RNG')
    draw=rng.getrandbits(64)
    if draw!=report['nextstep']['draw']:raise ValueError('candidate nextdraw')
    n=cf.next_bank(q,chance.catalog(q.lib,draw),graph['parent']);n.step()
    if {f:stream_numeric.array_sha(getattr(n,f)) for f in bundle.FIELDS}!=report['nextstep']['SHA']:raise ValueError('candidate fresh nextstep')
    if denied:raise ValueError('isolation violation')
    print('LEARNING_NUMERIC_ALL4_RNG_NEXTSTEP_PASS_NO_ORIGINAL_OR_NETWORK',flush=True)

if __name__=='__main__':
    if sys.argv[1]=='--verify-numeric':verify_numeric(*sys.argv[2:4])
    else:main(*sys.argv[1:3])
