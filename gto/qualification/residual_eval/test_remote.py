"""Full remote wiring with synthetic witnesses/opener; no network or asset bytes."""
import ast,copy,hashlib,io,json,os,re,tempfile,unittest
from contextlib import redirect_stdout,nullcontext
from types import SimpleNamespace
from pathlib import Path
from unittest.mock import Mock,patch
from gto.qualification.residual_eval import remote,entry
from gto.qualification import snapshot_worker as old,exact_draft_get as previous_transport
from gto.qualification.test_readonly_workflow_gate import fixture

def workflow_condition(env):
    text=(Path(__file__).resolve().parents[3]/'.github/workflows/gto-pr120-residual-pilot.yml').read_text()
    guards=re.findall(r'^    if: (.+)$',text,re.M)
    if len(guards)!=14 or len(set(guards))!=1:raise ValueError('all residual jobs require the same complete gate')
    values={'github.repository':env.get('GITHUB_REPOSITORY',''),'github.ref':env.get('GITHUB_REF',''),
            'github.event_name':env.get('GITHUB_EVENT_NAME',''),'github.sha':env.get('GITHUB_SHA','')}
    for name in ('RESIDUAL','NONTERMINAL','READ','LEARNING'):
        values['vars.GTO_PR120_APPROVED_'+name+'_SHA']=env.get('GTO_PR120_APPROVED_'+name+'_SHA','')
    names={};expression=guards[-1]
    for index,key in enumerate(sorted(values,key=len,reverse=True)):
        name='binding_'+str(index);names[name]=values[key];expression=expression.replace(key,name)
    def parse(node):
        if isinstance(node,ast.Expression):return parse(node.body)
        if isinstance(node,ast.Name):return names[node.id]
        if isinstance(node,ast.Constant) and isinstance(node.value,(str,bool)):return node.value
        if isinstance(node,ast.BoolOp):
            xs=[bool(parse(n)) for n in node.values]
            if isinstance(node.op,ast.And):return all(xs)
            if isinstance(node.op,ast.Or):return any(xs)
        if isinstance(node,ast.Compare) and len(node.ops)==len(node.comparators)==1:
            a,b=parse(node.left),parse(node.comparators[0])
            if isinstance(node.ops[0],ast.Eq):return a==b
            if isinstance(node.ops[0],ast.NotEq):return a!=b
        raise ValueError('unsupported workflow condition grammar')
    return bool(parse(ast.parse(expression.replace('&&',' and ').replace('||',' or '),mode='eval')))

class Response(io.BytesIO):status=200

class Remote(unittest.TestCase):
    def env(self,event='workflow_dispatch'):
        _,_,_,receipts=fixture()
        return dict(receipts,PATH=os.environ['PATH'],GITHUB_REPOSITORY=entry.gate.REPO,GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',
                    GITHUB_EVENT_NAME=event,GITHUB_SHA='a'*40,GTO_PR120_APPROVED_RESIDUAL_SHA='a'*40,GH_TOKEN='synthetic-not-credential')
    def frame(self,seed,pins):
        return dict(schema='uncommitted-residual-v1',seed=seed,execution_commit='a'*40,policy_digest=entry.DIGESTS[seed],source_sha256=pins,
                    actual_restore_verified=True,optimizer_unchanged=True,final_inventory_verified=False,formal_pass=False,receipt={'synthetic_witness':True,'restore_timings':dict(setup_cpu_seconds=.1,setup_wall_seconds=.2,setup_scope='pinned source/native/numeric/fallback restore and actual arrays/RNG/digest proof')})
    def exercise(self,seed=17120101,event='workflow_dispatch',change=None):
        env=self.env(event);self.assertTrue(workflow_condition(env));_,_,metadata,_=fixture();pins={'fixture':'b'*64};output=io.StringIO();downloads=[];events=[]
        final=copy.deepcopy(metadata)
        # Read-only download counters may legitimately change; immutable fields
        # and full pinned identity still pass the actual inventory guard.
        for a in final['assets']:a['download_count']=123
        if change=='inventory':final['assets'][0]['size']+=1
        if change=='draft':final['draft']=False
        replies=[metadata,final];opener=Mock()
        def get(request,**kwargs):
            self.assertEqual(request.get_method(),'GET');self.assertEqual(request.full_url,'https://api.github.com/repos/'+entry.gate.REPO+'/releases/'+str(old.RID))
            events.append('metadata');self.assertNotIn(remote.MARKER,output.getvalue())
            return Response(json.dumps(replies.pop(0)).encode())
        opener.open.side_effect=get
        def download(asset,fd):
            downloads.append(asset['id']);self.assertNotIn(remote.MARKER,output.getvalue());return asset['digest'].removeprefix('sha256:')
        def evaluate(folder,got_seed,got_env):
            events.append('evaluate');self.assertEqual(got_seed,seed);self.assertIs(got_env,env)
            self.assertEqual(len(list(Path(folder).iterdir())),9 if seed==17120101 else 8)
            self.assertNotIn(remote.MARKER,output.getvalue())
            if change=='evaluation':raise entry.gate.Blocked('synthetic partial worker failure')
            if change=='approval':env['GTO_PR120_APPROVED_RESIDUAL_SHA']='c'*40
            frame=self.frame(seed,pins)
            if change=='frame':frame['policy_digest']='0'*64
            return frame
        actual_dir=remote.tempfile.TemporaryDirectory
        class CleanupFailure:
            def __init__(self,*args,**kwargs):self.real=actual_dir(*args,**kwargs)
            def __enter__(self):return self.real.__enter__()
            def __exit__(self,*args):
                self.real.__exit__(*args)
                if remote.MARKER in output.getvalue():raise AssertionError('approval preceded temporary cleanup')
                raise OSError('synthetic cleanup failure')
        cleanup=patch.object(remote.tempfile,'TemporaryDirectory',CleanupFailure) if change=='cleanup' else nullcontext()
        with cleanup,patch.object(remote,'os',SimpleNamespace(environ=env)),patch.object(remote.shutil,'disk_usage',return_value=SimpleNamespace(free=5*1024**3)),patch.object(remote.urllib.request,'build_opener',return_value=opener),patch.object(remote.ResidualGET,'download',side_effect=download),patch.object(entry,'source_pins',side_effect=[pins,{'changed':'c'*64}] if change=='source' else None,return_value=pins),patch.object(entry,'evaluate_folder',side_effect=evaluate),patch('gto.qualification.residual_eval.live.validate_receipt',return_value=True) as validator,redirect_stdout(output):
            if change:
                with self.assertRaises(OSError if change=='cleanup' else entry.gate.Blocked):remote.run(seed)
                result=None
            else:result=remote.run(seed)
        return output.getvalue(),result,events,downloads,validator.call_count
    def test_push_and_dispatch_both_seeds_actual_metadata_inventory_then_commit(self):
        for event in ('push','workflow_dispatch'):
            for seed in entry.gate.SEEDS:
                with self.subTest(event=event,seed=seed):
                    out,result,events,downloads,calls=self.exercise(seed,event)
                    self.assertEqual(events,['metadata','evaluate','metadata']);self.assertEqual(len(downloads),9 if seed==17120101 else 8)
                    self.assertEqual(calls,2);self.assertEqual(out.count(remote.MARKER),1)
                    self.assertNotIn(entry.MARKER,out);self.assertTrue(result['final_inventory_verified']);self.assertFalse(result['formal_pass'])
                    self.assertEqual(result['publication_commit']['current_inventory_assets'],36)
                    self.assertEqual(result['publication_commit']['uploaded_assets'],0)
    def test_final_inventory_or_draft_failure_discards_staged_success(self):
        for change in ('inventory','draft'):
            with self.subTest(change=change):
                out,result,events,_,_=self.exercise(change=change)
                self.assertEqual(events,['metadata','evaluate','metadata']);self.assertEqual(out,'');self.assertIsNone(result)
    def test_cleanup_failure_after_final_guard_never_emits_approval(self):
        out,result,events,_,calls=self.exercise(change='cleanup')
        self.assertEqual(events,['metadata','evaluate','metadata']);self.assertEqual(calls,2)
        self.assertEqual(out,'');self.assertIsNone(result)
    def test_evaluation_source_approval_or_frame_failure_never_emits(self):
        for change in ('evaluation','source','approval','frame'):
            with self.subTest(change=change):
                out,result,_,_,_=self.exercise(change=change);self.assertEqual(out,'');self.assertIsNone(result)
    def test_residual_constructor_does_not_reenter_old_nonterminal_or_write_gate(self):
        env=self.env();opener=Mock()
        with patch.object(remote,'os',SimpleNamespace(environ=env)),patch.object(remote.urllib.request,'build_opener',return_value=opener),patch.object(previous_transport.ExactDraftGET,'__init__',side_effect=AssertionError('old approval gate must not run')),patch.object(old.Transport,'__init__',side_effect=AssertionError('write gate must not run')):
            client=remote.ResidualGET()
        self.assertEqual(len(client.asset_urls),36);self.assertEqual(client.metadata_url,'https://api.github.com/repos/'+entry.gate.REPO+'/releases/'+str(old.RID))
    def test_old_read_nonterminal_learning_or_bad_approval_refused_before_opener(self):
        changes=[{'GTO_PR120_APPROVED_RESIDUAL_SHA':''},{'GITHUB_SHA':'c'*40},{'GITHUB_EVENT_NAME':'pull_request'},
                 {'GITHUB_REF':'refs/heads/main'},{'GITHUB_REPOSITORY':'other/repo'},{'GH_TOKEN':''}]
        changes += [{k:'a'*40} for k in ('GTO_PR120_APPROVED_READ_SHA','GTO_PR120_APPROVED_NONTERMINAL_SHA','GTO_PR120_APPROVED_LEARNING_SHA')]
        for change in changes:
            with self.subTest(change=change),patch.object(remote,'os',SimpleNamespace(environ=dict(self.env(),**change))),patch.object(remote.urllib.request,'build_opener') as opener:
                with self.assertRaises(entry.gate.Blocked):remote.ResidualGET()
                opener.assert_not_called()
    def test_actual_workflow_rejects_missing_gate_and_old_approval_collisions(self):
        env=self.env();self.assertTrue(workflow_condition(env))
        changes=[{'GTO_PR120_APPROVED_RESIDUAL_SHA':''},{'GITHUB_SHA':'b'*40},{'GITHUB_EVENT_NAME':'pull_request'},
                 {'GITHUB_REF':'refs/heads/main'},{'GITHUB_REPOSITORY':'other/repo'}]
        changes += [{k:'a'*40} for k in ('GTO_PR120_APPROVED_READ_SHA','GTO_PR120_APPROVED_NONTERMINAL_SHA','GTO_PR120_APPROVED_LEARNING_SHA')]
        for change in changes:
            with self.subTest(change=change):
                self.assertFalse(workflow_condition(dict(env,**change)))
                with self.assertRaises(entry.gate.Blocked):entry.authorize(dict(env,**change))
    def test_partial_no_source_or_unknown_aggregate_refused_by_actual_boundary(self):
        pins={'fixture':'b'*64};frame=self.frame(17120101,pins)
        with self.assertRaises(entry.gate.Blocked):remote._checked_frame(dict(frame,source_sha256={}),17120101,'a'*40,pins)
        with self.assertRaises(entry.gate.Blocked):entry.decode(b'RESIDUAL_STAGED={',17120101,'a'*40,pins)
        # Build complete synthetic metadata using mock one(), NOT an original
        # policy evaluation. Exercise the real strict validator rather than the
        # mocked validator used by transport/inventory wiring tests above.
        from gto.qualification.residual_eval import test_live,live
        from gto.qualification.build import load
        root=Path(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))
        if not list(root.glob('_qualification_native*.so')):self.skipTest('prebuilt native identity fixture required; no build/download')
        _,native=load(root);test=test_live.Live();test.native=native
        # Independently construct both the legacy and current strict plan.
        # These are metadata-only fixtures, never original-policy samples.
        from gto.qualification import nut_completion
        provider=hashlib.sha256(Path(nut_completion.__file__).read_bytes()).hexdigest()
        def bind(receipt):
            receipt['source_identity']['provider_source_SHA']=provider
            receipt['plan']['algorithm_identity_SHA']=hashlib.sha256(json.dumps(receipt['source_identity'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
            receipt['plan_SHA']=hashlib.sha256(json.dumps(receipt['plan'],sort_keys=True,separators=(',',':')).encode()).hexdigest()
            for row in receipt['reports']:
                row['result']['prefix_sharing']['prefix_cache_key']=live._cache_key(receipt['source_identity'],row['unit'])
            return receipt
        legacy=bind(test.receipt())
        self.assertTrue(live.validate_receipt(legacy,17120101,expected_provider_source=provider))
        legacy['restore_timings']=frame['receipt']['restore_timings']
        with self.assertRaises(entry.gate.Blocked):remote._checked_frame(dict(frame,receipt=legacy),17120101,'a'*40,pins)
        receipt=bind(test.receipt(plan_name=entry.RESIDUAL_PLAN,estimator=entry.RESIDUAL_ESTIMATOR))
        self.assertEqual(receipt['requested_cells'],12)
        self.assertEqual(receipt['plan']['family_cells'],24)
        self.assertFalse(receipt['approved_first_plan'])
        # Exercise a positive-mass Fold-RB statistical cell as well as zero reach.
        # The constant draw is a synthetic fixture; the real pipeline computes its CI.
        from fractions import Fraction as F
        class Fixed:
            estimator=entry.RESIDUAL_ESTIMATOR
            support=(F(-50),F(50));mixture=SimpleNamespace(terminal=F(0),z=F(1),residual=F(1))
            digest=receipt['policy_digest']
            def batch(self):return nullcontext(self)
            def draw(self,rng,*,budget):return F(0)
        unit=receipt['reports'][0]['unit'];label='AA'
        token=f"residual-fixed-v1:{receipt['plan_SHA']}:17120101:{unit['context']}:{unit['action']}:{label}"
        stream=int.from_bytes(hashlib.sha256(token.encode()).digest()[:16],'big')
        looks=live.estimator_plan.unit_looks(entry.RESIDUAL_PLAN,unit['context'],receipt['plan']['looks'],receipt['plan'].get('looks_by_context'))
        report=live.residual_pipeline.evaluate(Fixed(),seed=stream,looks=looks,family_delta=F(1,1000),family_cells=24,half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=max(looks),check=lambda:None,deadline=float('inf')),estimator=entry.RESIDUAL_ESTIMATOR,time_stop=True,support_stop=True)
        receipt['reports'][0]['result']['cells'][label]=dict(status='RESIDUAL_STATISTICAL_INTERVAL',reach_mass='1',terminal_contribution='0',residual_mass='1',support=['-50','50'],report=report,formal_precision_cells=0)
        receipt['reports'][0]['result']['fold_frontier']['rows'][label]=dict(resolved_before='0',resolved_after='0',terminal_before='0',terminal_after='0')
        # All contexts now carry the exact partition, including empty
        # forced-showdown populations; preserve its independent mass identity.
        b=live.pair_orbit_credit;meta=receipt['reports'][0]['result']['pair_orbit']
        den={h:F(h==label) for h in unit['labels']};zero={h:F(0) for h in den}
        meta['plan']=b.shards.prepare('a'*64,b.engine(True,True),den=den,terminal=zero,terminal_mass=zero,eligible=zero,support=(-50,50))
        receipt['defined_cells']=1;receipt['undefined_zero_reach_cells']=11
        self.assertTrue(live.validate_receipt(receipt,17120101,expected_provider_source=provider,expected_estimator=entry.RESIDUAL_ESTIMATOR,expected_plan_name=entry.RESIDUAL_PLAN))
        receipt['restore_timings']=self.frame(17120101,pins)['receipt']['restore_timings']
        good=remote._checked_frame(dict(frame,receipt=receipt),17120101,'a'*40,pins)
        self.assertEqual(good['receipt'],receipt) # prove later rejects are NOT wrong-provider false positives
        # Force the exact same already validated statistical receipt through the
        # compressed staged transport; no fixture/provider/schema bypass.
        from gto.qualification.residual_eval import wire
        full=dict(frame,receipt=receipt)
        limit=len(wire._dump(full))-1
        packed=wire.pack(full,limit=limit)
        self.assertEqual(json.loads(packed)['schema'],wire.SCHEMA)
        self.assertEqual(wire.unpack(packed,limit=limit),full)
        self.assertEqual(entry.decode(entry.MARKER.encode()+packed,17120101,'a'*40,pins,expected_estimator=entry.RESIDUAL_ESTIMATOR,expected_plan_name=entry.RESIDUAL_PLAN),full)
        for inject in ('top','unit','metric','plan','variance','stop_reason','fold_mass'):
            changed=copy.deepcopy(receipt)
            if inject=='top':changed['unknown_payload']=[1,2,3]
            elif inject=='unit':changed['reports'][0]['result']['unknown_payload']=[1,2,3]
            elif inject=='metric':changed['reports'][0]['result']['cpu_seconds']=[1,2,3]
            elif inject=='plan':changed['plan']['plan_name']='call-v1'
            elif inject=='variance':changed['reports'][0]['result']['cells']['AA']['report']['curve'][0]['normalized_sample_variance']='1'
            elif inject=='fold_mass':changed['reports'][0]['result']['fold_frontier']['rows']['AA']['resolved_after']='1/2'
            else:changed['reports'][0]['result']['cells']['AA']['report']['stop_reason']='time_reserve'
            with self.subTest(inject=inject),self.assertRaises(entry.gate.Blocked):remote._checked_frame(dict(frame,receipt=changed),17120101,'a'*40,pins)
    def client(self):
        with patch.object(remote,'os',SimpleNamespace(environ=self.env())),patch.object(remote.urllib.request,'build_opener',return_value=Mock()):return remote.ResidualGET()
    def test_inherited_get_allowlist_and_upload_refusal_are_unchanged(self):
        c=self.client();asset=next(iter(c.asset_urls))
        for url,kwargs in [(c.metadata_url,{'method':'POST'}),(asset,{'method':'PUT'}),(asset,{'method':'DELETE'}),
                           (asset,{'method':'PATCH'}),(asset,{'data':b'no'}),(asset,{'length':1}),
                           (asset+'?other=1',{'accept':'application/octet-stream'}),('https://uploads.github.com/repos/'+entry.gate.REPO+'/releases/'+str(old.RID)+'/assets',{'method':'POST'})]:
            with self.subTest(kwargs=kwargs),self.assertRaises(entry.gate.Blocked):c.request(url,**kwargs)
        with self.assertRaises(entry.gate.Blocked):c.upload(None)
        c.opener.open.assert_not_called()
    def test_inherited_download_verifies_synthetic_bytes_SHA_and_length(self):
        c=self.client();data=b'synthetic local bytes only';url=next(iter(c.asset_urls));digest=hashlib.sha256(data).hexdigest()
        asset=dict(url=url,size=len(data),digest='sha256:'+digest)
        for change in ({},{'size':len(data)+1},{'digest':'sha256:'+'0'*64}):
            with self.subTest(change=change),tempfile.TemporaryFile() as stream:
                c.opener.open.return_value=Response(data)
                if change:
                    with self.assertRaises(entry.gate.Blocked):c.download(dict(asset,**change),stream.fileno())
                else:self.assertEqual(c.download(asset,stream.fileno()),digest)
                self.assertEqual(c.opener.open.call_args.args[0].get_method(),'GET')
    def test_disk_shortage_stops_before_constructor_or_any_metadata(self):
        with patch.object(remote,'os',SimpleNamespace(environ=self.env())),patch.object(remote.shutil,'disk_usage',return_value=SimpleNamespace(free=30*1024**2)),patch.object(remote,'ResidualGET') as constructor:
            with self.assertRaises(entry.gate.Blocked):remote.run(17120101)
            constructor.assert_not_called()

if __name__=='__main__':unittest.main()
