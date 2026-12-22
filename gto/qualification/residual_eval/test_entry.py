import io,json,os,unittest
from contextlib import redirect_stdout
from unittest.mock import patch
from gto.qualification.residual_eval import entry
from gto.qualification import frozen_original_eval as original

class Entry(unittest.TestCase):
    def env(self):return dict(GITHUB_REPOSITORY=entry.gate.REPO,GITHUB_REF='refs/heads/codex/c-native-hand169-bridge-20261023',GITHUB_EVENT_NAME='workflow_dispatch',GITHUB_SHA='d'*40,GTO_PR120_APPROVED_RESIDUAL_SHA='d'*40)
    def frame(self):return dict(schema='uncommitted-residual-v1',seed=17120101,execution_commit='d'*40,policy_digest=entry.DIGESTS[17120101],source_sha256={'fixture':'pinned'},actual_restore_verified=True,optimizer_unchanged=True,final_inventory_verified=False,formal_pass=False,receipt={'fixture':True,'restore_timings':dict(setup_cpu_seconds=.1,setup_wall_seconds=.2,setup_scope='pinned source/native/numeric/fallback restore and actual arrays/RNG/digest proof')})
    def test_new_sha_approval_is_independent_of_old_three_variables(self):
        self.assertEqual(entry.authorize(self.env()),'d'*40)
        for change in ({'GTO_PR120_APPROVED_RESIDUAL_SHA':''},{'GITHUB_SHA':'b'*40},{'GITHUB_REF':'refs/heads/main'},{'GITHUB_EVENT_NAME':'pull_request'},*[ {k:'d'*40} for k in ('GTO_PR120_APPROVED_READ_SHA','GTO_PR120_APPROVED_LEARNING_SHA','GTO_PR120_APPROVED_NONTERMINAL_SHA')]):
            with self.subTest(change=change),self.assertRaises(entry.gate.Blocked):entry.authorize(dict(self.env(),**change))
    def test_capture_strips_credentials_uses_absolute_budget_and_never_approves(self):
        frame=self.frame();data=(entry.MARKER+json.dumps(frame)).encode()
        with patch.object(entry,'source_pins',return_value={'fixture':'pinned'}),patch.object(entry.capture,'offline_process',return_value=data) as proc,patch('gto.qualification.residual_eval.live.validate_receipt') as valid:
            result=entry.evaluate_folder('/synthetic-only',17120101,dict(self.env(),GH_TOKEN='fixture-not-credential'))
        self.assertFalse(result['final_inventory_verified']);self.assertFalse(result['formal_pass']);valid.assert_called_once()
        args,kwargs=proc.call_args;self.assertEqual(kwargs['seconds'],900);self.assertEqual(kwargs['max_capture'],4*1024*1024);self.assertEqual(set(args[1]),{'PATH','OPENBLAS_NUM_THREADS','PYTHONDONTWRITEBYTECODE'})
        self.assertNotIn('APPROVED',entry.MARKER)
    def test_bad_source_partial_duplicate_raw_and_nonfinite_fail_closed(self):
        good=self.frame()
        for payload in (b'',(entry.MARKER+json.dumps(good)+'\n'+entry.MARKER+json.dumps(good)).encode(),b'APPROVED_NONTERMINAL={}'): 
            with self.assertRaises(entry.gate.Blocked):entry.decode(payload,17120101,'d'*40,{'fixture':'pinned'})
        for change in ({'source_sha256':{}},{'formal_pass':True},{'final_inventory_verified':True},{'receipt':{'own':[1,2]}},{'execution_commit':'c'*40}):
            with self.subTest(change=change),self.assertRaises(entry.gate.Blocked):entry.decode((entry.MARKER+json.dumps(dict(good,**change))).encode(),17120101,'d'*40,{'fixture':'pinned'})
    def test_actual_latest_worker_route_and_resource_setup_without_snapshot_io(self):
        seed=17120101;receipt={'fixture':True}
        result={'residual':receipt,'selected_policy_digest':entry.DIGESTS[seed],'optimizer_unchanged':True}
        env={'PATH':os.environ['PATH']}
        with patch.dict(os.environ,env,clear=True),patch.object(entry.os,'sched_getaffinity',return_value={2}),patch.object(entry.os,'sched_setaffinity') as affinity,patch.object(entry.resource,'getrlimit',return_value=(-1,-1)),patch.object(entry.resource,'setrlimit') as limit,patch.object(entry.sys,'addaudithook'),patch.object(entry,'source_pins',return_value={'fixture':'pinned'}),patch.object(entry.latest,'select_latest',return_value=(None,None,None,dict(policy_digest=entry.DIGESTS[seed],actual_restore_verified=False,expected_arrays={},expected_rng=[]))),patch.object(original,'restore_and_evaluate',return_value=result) as restore,redirect_stdout(io.StringIO()) as stdout:
            entry.worker('/synthetic-only',seed,'d'*40)
        self.assertEqual(restore.call_args.kwargs['residual_estimator'],'frontier-fold-rb-v1')
        self.assertEqual(restore.call_args.kwargs['residual_plan'],'raise-actions-frontier-runout-8192-river-rank-recovery-v1')
        self.assertTrue(restore.call_args.kwargs['residual_only']);self.assertFalse(restore.call_args.kwargs.get('nonterminal_only',False));affinity.assert_called_once_with(0,{2});limit.assert_called_once()
        frame=json.loads(stdout.getvalue().split(entry.MARKER)[1]);self.assertTrue(frame['actual_restore_verified']);self.assertFalse(frame['final_inventory_verified'])
    def test_restore_timing_wrapper_preserves_strict_live_schema(self):
        import copy
        timing=dict(setup_cpu_seconds=.1,setup_wall_seconds=.2,setup_scope='pinned source/native/numeric/fallback restore and actual arrays/RNG/digest proof')
        original={'fixture':True,'restore_timings':timing}
        with patch('gto.qualification.residual_eval.live.validate_receipt',return_value=True) as validate:
            self.assertTrue(entry.validate_staged_receipt(original,17120101,expected_provider_source='a'*64))
        self.assertEqual(validate.call_args.args[0],{'fixture':True})
        self.assertEqual(original['restore_timings'],timing)
        for change in ({'setup_cpu_seconds':float('nan')},{'setup_wall_seconds':901},{'setup_cpu_seconds':True},{'setup_scope':'wrong'},{'raw_arrays':[]}):
            q=copy.deepcopy(original);q['restore_timings'].update(change)
            with self.subTest(change=change),patch('gto.qualification.residual_eval.live.validate_receipt') as validate,self.assertRaises(ValueError):
                entry.validate_staged_receipt(q,17120101,expected_provider_source='a'*64)
            validate.assert_not_called()
        with self.assertRaises(ValueError):entry.validate_staged_receipt({'fixture':True},17120101,expected_provider_source='a'*64)

    def test_real_strict_validator_reproduces_then_accepts_wrapped_restore_metrics(self):
        from gto.qualification.residual_eval.test_live import Live
        from gto.qualification.residual_eval import live
        Live.setUpClass()
        fixture=Live(methodName='test_validator_binds_plan_sources_labels_zero_and_quality')
        receipt=fixture.receipt()
        provider=receipt['source_identity']['provider_source_SHA']
        self.assertTrue(live.validate_receipt(receipt,17120101,expected_provider_source=provider))
        receipt['restore_timings']=dict(setup_cpu_seconds=.1,setup_wall_seconds=.2,setup_scope='pinned source/native/numeric/fallback restore and actual arrays/RNG/digest proof')
        with self.assertRaisesRegex(live.EvaluationFailure,'exact aggregate schema'):
            live.validate_receipt(receipt,17120101,expected_provider_source=provider)
        self.assertTrue(entry.validate_staged_receipt(receipt,17120101,expected_provider_source=provider))
        self.assertIn('restore_timings',receipt)
        receipt['unexpected_numeric_payload']=[1,2]
        with self.assertRaises(live.EvaluationFailure):
            entry.validate_staged_receipt(receipt,17120101,expected_provider_source=provider)

    def test_existing_restore_rejects_mixing_before_loading_any_files(self):
        defaults=dict(context='all',labels=(),n=0,max_paths=0,residual_only=True)
        for overrides in ({'nonterminal_only':True},{'jam_n':1},{'n':2},{'labels':['AA']},{'residual_only':1}):
            with self.subTest(overrides=overrides),patch.object(original,'select_inputs',side_effect=AssertionError('no reads')),self.assertRaises(ValueError):original.restore_and_evaluate('/no-snapshot',17120101,**dict(defaults,**overrides))
    def test_failure_diagnostic_exposes_only_fixed_enums(self):
        from gto.qualification.residual_eval import failure_diagnostic as d
        seed=17120101;digest=entry.DIGESTS[seed]
        stage=dict(seed=seed,policy_digest=digest,stage='restore',array_rng_match=True,learning_updates=0,formal_pass=False)
        data=b'private secret\n'+('READONLY_STAGE='+json.dumps(stage)+'\n'+d.MARKER+json.dumps(d.record('sample','rfi','timeout'))).encode()
        report=d.summarize(data,1,seed=seed,digest=digest)
        self.assertEqual(json.loads(report),dict(stage='sample',context='rfi',category='timeout',restore_verified=True,exit_code=1))
        self.assertNotIn('private secret',report)
        self.assertEqual(d.validate({'stage':'secret','context':'none','category':'other'})['stage'],'child_protocol')
        self.assertEqual(json.loads(d.summarize(data+b'\n'+d.MARKER.encode()+b'{}',1,seed=seed,digest=digest))['stage'],'child_exit')
        self.assertFalse(json.loads(d.summarize(data,1,seed=17120102,digest=digest))['restore_verified'])
if __name__=='__main__':unittest.main()
