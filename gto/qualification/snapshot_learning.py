"""Resource-gated continuation from actual approved snapshots, never recipes.

Selection catalog/worlds and final catalog/worlds are disjoint. A conservative
raw-compression bound reserves enough release capacity BEFORE any CFR update.
One actual selected optimizer snapshot is retained; fallback is the immutable
independently restored full baseline asset, not an unpersisted local object.
"""
import gc,hashlib,json,os,random,resource,sys,time
from pathlib import Path

def main(folder,config_file):
    folder=Path(folder).resolve();os.chdir(folder);sys.path.insert(0,str(folder/'sources'))
    from gto.qualification import frozen_snapshot as bundle,standalone_numeric as numeric,stream_numeric,cf_refine as cf,public_stream_batch as chance,stream_chance as sc,stream_measure as sm,expanded_average as av,aligned_policy,nut_completion
    from gto.qualification.policy import sha,act
    from gto.qualification.native_mccfr import betting
    from gto.qualification.public_response import observe
    from gto.qualification.sparse_study import samples,rb_value,Force
    from gto.qualification.integrated_study import probes
    from gto.qualification.action_native import interval
    from gto.native.training import NativeGame
    from gto.abstract import model
    from gto.qualification.compact_memory import trim
    import numpy as np
    config=json.loads(Path(config_file).read_text());seed=config['seed'];remaining=config['remaining_bytes']
    manifest=json.loads((folder/'manifest.json').read_text());loader=bundle.Loader(folder,manifest)
    start=time.monotonic();tick=time.process_time();q,graph,rng=loader.restore();setup_CPU=time.process_time()-tick
    parent=graph['parent'];baseline=graph['policy'];mode=graph['selection_mode'];native=baseline.native;rules=loader.module('pokerid_rules')
    # Zstd incompressible bound plus each 1MiB shard's tar header/padding and
    # maximum16MiB compressed metadata. 26.1 > 26*(1+1/256)+tar overhead.
    maxS=min(11000000,int((remaining-20*1024**2)/26.2));reserve_needed=int(q.S*26.2+20*1024**2)
    emit=lambda phase,**d:print('LEARNING_PHASE='+json.dumps(dict(phase=phase,seed=seed,**d),sort_keys=True),flush=True)
    if q.S>maxS:
        emit('STOP_BEFORE_LEARNING_STORAGE_RESERVE',remaining_bytes=remaining,conservative_required_bytes=reserve_needed,scalar_count=q.S,updates=0)
        Path(folder/'learning-report.json').write_text(json.dumps(dict(seed=seed,learning_updates=0,blocked='owner cap cannot reserve worst-case exact numeric snapshot',remaining_bytes=remaining,required_bytes=reserve_needed,formal_pass=0),indent=2)+'\n');return
    if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024>12*1024**3:raise MemoryError('12GiB runner headroom guard')
    source=sha(Path(__file__));pure=0.;updates=0;draws=[];curve=[];eval_CPU=0.;save_CPU=0.;chosen=q;chosen_mode=mode;chosen_updates=0;resource_stop=False
    def law(value,which):
        view=value if which=='historical' else av.View(value,value.R)
        identity=dict(schema='approved-snapshot-pure-learning-v1',source=source,seed=seed,mode=which,arrays={f:stream_numeric.array_sha(getattr(value,f)) for f in bundle.FIELDS},fallback=config['baseline_SHA'])
        return nut_completion.Policy(aligned_policy.Policy(cf.Policy(view,parent,identity)),NativeGame([100,100]),native=native)
    def finite(value,which,catalog_seed):
        snap=cf.next_bank(value,sc.catalog(value.lib,catalog_seed),parent)
        result=sm.measure(snap if which=='historical' else av.View(snap,snap.R),True)
        del snap;gc.collect();trim();return result
    select_catalog=202612060100+seed;final_catalog=202612060200+seed
    select_world=202612060300+seed;final_world=202612060400+seed
    sparse_module=loader.module('sparse')
    def diagnostics(p,world_seed,n):
        attack=probes(p);providers=[p,attack[0],Force(p,18),attack[2],attack[3],attack[4]];vals=[[] for _ in providers]
        for deck,tape in samples(world_seed,n):
            for provider,out in zip(providers,vals):out.append(rb_value(provider,native,NativeGame([100,100]),deck,tape,sparse_module))
        return vals
    tick=time.process_time();base_fine=finite(q,mode,select_catalog);base_pilot=diagnostics(baseline,select_world,256)
    def gains(vals):return [float(np.mean(sign*(np.asarray(v)-vals[0]))) for sign,v in zip((1,1,-1,-1,-1),vals[1:])]
    base_gain=max(0,*gains(base_pilot));best_score=base_fine['NashConv_bb']+base_gain;eval_CPU+=time.process_time()-tick
    curve.append(dict(target_CPU=0,pure_CPU=0,updates=0,mode=mode,fine=base_fine,pilot_gains=gains(base_pilot),score=best_score,selection_only=True));emit('baseline_selection',**curve[-1])
    for target in (30,90):
        before=best_score
        while pure<target:
            if time.monotonic()-start>900:raise TimeoutError('15minute bounded learning/evaluation slice')
            tick=time.process_time();old_rng=rng.getstate();draw=rng.getrandbits(64)
            try:
                n=cf.next_bank(q,chance.catalog(q.lib,draw),parent)
                if n.S>maxS:raise MemoryError('pre-reserved exact checkpoint scalar cap')
                n.step()
            except MemoryError:
                rng.setstate(old_rng);resource_stop=True;emit('safe_scalar_stop',updates=updates,maxS=maxS);break
            except Exception:rng.setstate(old_rng);raise
            q=n;del n;pure+=time.process_time()-tick;updates+=1;draws.append(draw);gc.collect();trim()
            emit('update',updates=updates,pure_CPU=pure,S=q.S,peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
        tick=time.process_time();choices=[]
        for which in ('historical','current'):
            fine=finite(q,which,select_catalog);p=law(q,which);vals=diagnostics(p,select_world,256);gain=max(0,*gains(vals))
            choices.append(dict(mode=which,fine=fine,pilot_gains=gains(vals),score=fine['NashConv_bb']+gain,gain= gain));del p;gc.collect();trim()
        selected=min(choices,key=lambda x:x['score']);improved=selected['score']<best_score and selected['gain']<=base_gain+.2
        if improved:chosen=q;chosen_mode=selected['mode'];chosen_updates=updates;best_score=selected['score'];chosen_rng=rng.getstate()
        row=dict(target_CPU=target,pure_CPU=pure,updates=updates,choices=choices,chosen_updates=chosen_updates,allow_next=(before-best_score>=.05),selection_only=True);curve.append(row);eval_CPU+=time.process_time()-tick;emit('selection_gate',**row)
        if not row['allow_next'] or resource_stop:break
    # Freeze selection BEFORE independent final data. No tuning after this point.
    chosen_state=rng.getstate() if chosen_updates==0 else chosen_rng
    if chosen_updates==0:chosen=loader.q;chosen_mode=mode
    candidate=baseline if chosen_updates==0 else law(chosen,chosen_mode)
    tick=time.process_time();final_fine=finite(chosen,chosen_mode,final_catalog);base_final=finite(loader.q,mode,final_catalog)
    v0=diagnostics(baseline,final_world,2048);v1=v0 if chosen_updates==0 else diagnostics(candidate,final_world,2048)
    delta=.001/200;names=('open3p5','open8','threebet10p5','river_jam','river_nuts');signs=(1,1,-1,-1,-1)
    stats=dict(EV=interval(v1[0],-50,50,delta),paired_EV_difference=interval([a-b for a,b in zip(v1[0],v0[0])],-100,100,delta),gains={name:interval([s*(a-b) for a,b in zip(values,v1[0])],-100,100,delta) for name,s,values in zip(names,signs,v1[1:])})
    freq={}
    for name,history in [('rfi',[]),('vs_open3p5',[9]),('vs_3bet10p5',[8,23])]:
        b=betting(rules)
        for action in history:act(b,action)
        freq[name]={label:dict(actions=(o:=observe(b,hands[0],[])).actions,frequency=candidate.row(o,True)) for label,hands in zip(model.CLASSES,model.classes())}
    eval_CPU+=time.process_time()-tick
    report=dict(seed=seed,baseline_asset=config['baseline_asset'],baseline_SHA=config['baseline_SHA'],source_sha=source,setup_CPU=setup_CPU,pure_learning_CPU=pure,updates=updates,adopted_updates=chosen_updates,mode=chosen_mode,curve=curve,selection_catalog_seed=select_catalog,final_catalog_seed=final_catalog,selection_world_seed=select_world,final_world_seed=final_world,native_worlds=2048,family=.999,events=200,independent_final_fine=final_fine,baseline_same_final_fine=base_final,native=stats,frequency_hands={k:len(v) for k,v in freq.items()},digest=candidate.policy_digest,evaluation_CPU=eval_CPU,full_native_BR_upper=None,full_native_NashConv_upper=None,formal_EV_precision_cells=0,formal_pass=0,root_support=len(chosen.nodes[0]['native_actions']),omitted_root_actions=99-len(chosen.nodes[0]['native_actions']),peak_RSS_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024)
    # Only the selected NEW optimizer needs a new asset. An unchanged t0 is
    # already fully saved; rejected learning is not called an adopted policy.
    if chosen_updates:
        tick=time.process_time()
        ident=dict(sources={name:record['sha256'] for name,record in manifest['files'].items() if name.startswith('sources/')},binary_sha256=sha(Path(chosen.lib._name)),frozen_fallback_asset=config['baseline_asset'],frozen_fallback_SHA=config['baseline_SHA'],selected_mode=chosen_mode,policy_digest=candidate.policy_digest,learning_source_sha=source,formal_pass=False)
        rr=random.Random();rr.setstate(chosen_state);path=folder/'selected-learning-numeric.tar'
        with path.open('xb') as out:encoded=numeric.archive(chosen,out,ident,rr,max_bytes=remaining-1048576)
        report['new_numeric_asset']=encoded;report['selected_array_SHA']={f:stream_numeric.array_sha(getattr(chosen,f)) for f in bundle.FIELDS}
        report['selected_rng']=rr.getstate();clone=random.Random();clone.setstate(rr.getstate());draw=clone.getrandbits(64)
        nxt=cf.next_bank(chosen,chance.catalog(chosen.lib,draw),parent);nxt.step()
        report['nextstep']=dict(draw=draw,SHA={f:stream_numeric.array_sha(getattr(nxt,f)) for f in bundle.FIELDS});del nxt;gc.collect();trim()
        save_CPU+=time.process_time()-tick
    Path(folder/'learning-frequencies.json').write_text(json.dumps(dict(digest=candidate.policy_digest,contexts=freq),separators=(',',':'))+'\n')
    report.update(save_CPU=save_CPU,wall=time.monotonic()-start)
    Path(folder/'learning-report.json').write_text(json.dumps(report,indent=2)+'\n');emit('independent_final',**report)

def verify_numeric(folder):
    folder=Path(folder).resolve();os.chdir(folder);sys.path.insert(0,str(folder/'sources'))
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
    q,meta,rng=numeric.restore(dest,old.lib)
    if {f:stream_numeric.array_sha(getattr(q,f)) for f in bundle.FIELDS}!=report['selected_array_SHA']:raise ValueError('all candidate arrays')
    from gto.qualification.public_stream_study import freeze
    if rng.getstate()!=freeze(report['selected_rng']):raise ValueError('candidate RNG')
    draw=rng.getrandbits(64)
    if draw!=report['nextstep']['draw']:raise ValueError('candidate nextdraw')
    n=cf.next_bank(q,chance.catalog(q.lib,draw),graph['parent']);n.step()
    if {f:stream_numeric.array_sha(getattr(n,f)) for f in bundle.FIELDS}!=report['nextstep']['SHA']:raise ValueError('candidate fresh nextstep')
    print('LEARNING_NUMERIC_ALL4_RNG_NEXTSTEP_PASS',flush=True)

if __name__=='__main__':
    if sys.argv[1]=='--verify-numeric':verify_numeric(sys.argv[2])
    else:main(*sys.argv[1:3])
