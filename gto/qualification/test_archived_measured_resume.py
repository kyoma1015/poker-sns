import copy,json,os,unittest
from gto.qualification import archived_measured_169 as am
from gto.qualification import nine_resume_gate as gate

class ResumeGate(unittest.TestCase):
    def fixture(self):
        assets=[dict(id=1,name='seed-17120101-existing',size=100,digest='sha256:'+'1'*64),
                dict(id=2,name='seed-17120102-existing',size=200,digest='sha256:'+'2'*64),
                dict(id=3,name='access-probe-20261206.json',size=148,digest='sha256:'+'3'*64)]
        plan=dict(schema='nine-resume-plan-v1',repo='kyoma1015/poker-sns',ref=gate.SOURCE_BRANCH,head='a'*40,
            seed=17124101,mode='iid',archive_blob_sha=gate.ARCHIVES[(17124101,'iid')][1],max_updates=1,max_infosets=40000,
            row_budget_bytes=256*1024**2,wall_seconds=60,storage_bucket=17120101,max_output_bytes=1000,
            inventory_sha256=gate.sha(assets))
        receipt=dict(plan=plan,owner_approved=True,allocation_explicit=True)
        return plan,receipt,assets
    def test_default_deny_even_well_formed_request(self):
        p,r,a=self.fixture()
        with self.assertRaises(gate.Blocked):gate.preflight(p,actual_head=p['head'],receipt=r,assets=a)
    def test_bound_receipt_never_grants_execution_or_publication(self):
        p,r,a=self.fixture()
        out=gate._check_plan(p,actual_head=p['head'],receipt=r,assets=a,approved_digest=gate.sha(r))
        self.assertTrue(out['preflight_valid'])
        self.assertFalse(out['optimizer_execution_authorized']);self.assertFalse(out['publication_authorized'])
        self.assertEqual(out['budget']['projected_total'],1448)
    def test_head_inventory_and_plan_tampering(self):
        p,r,a=self.fixture();pin=gate.sha(r)
        for kwargs in (dict(actual_head='b'*40),dict(assets=a+[dict(id=4,name='seed-17120101-new',size=1,digest='sha256:'+'4'*64)]),
                       dict(receipt=dict(r,owner_approved=False))):
            args=dict(actual_head=p['head'],receipt=r,assets=a,approved_digest=pin);args.update(kwargs)
            with self.assertRaises(gate.Blocked):gate._check_plan(p,**args)
    def test_atomic_combined_planning_caps_and_namespace(self):
        p,r,a=self.fixture()
        with self.assertRaises(gate.Blocked):gate.inventory_budget(a,{17124101:1})
        with self.assertRaises(gate.Blocked):gate.inventory_budget(a,{17120101:gate.PER_SEED})
        with self.assertRaises(gate.Blocked):gate.inventory_budget(a,{17120101:gate.PER_SEED-100,17120102:gate.PER_SEED-200})
        with self.assertRaises(gate.Blocked):gate.inventory_budget(a+[a[0]],{})
        with self.assertRaises(gate.Blocked):gate.inventory_budget(a+[dict(id=4,name='seed-17124101-unknown',size=1,digest='sha256:'+'4'*64)],{})

class ArchivedInputs(unittest.TestCase):
    def test_action_frequency_and_invalid_rows(self):
        from fractions import Fraction as F
        self.assertEqual(am.frequency(dict(actions=[0,8],frequency=[.25,.75]),8),F(3,4))
        for row in (dict(actions=[0,0],frequency=[.5,.5]),dict(actions=[0,8],frequency=[.5,.6]),dict(actions=[0,8],frequency=[-.1,1.1])):
            with self.assertRaises(ValueError):am.frequency(row,8)
    def test_all_169_prepared_from_pinned_archives(self):
        for seed in am.PINS:
            a=am.load_frequency(seed);cells=am.prepare(a)
            self.assertEqual(len(cells),169)
            self.assertTrue(any(v is not None for v in cells.values()))
            for v in cells.values():
                if v is not None:
                    own,pairs,weights,tv=v
                    self.assertEqual(len(pairs),1225);self.assertLess(tv,1e-12)
                    self.assertTrue(all(not set(own)&set(p) for p in pairs))
            with self.assertRaisesRegex(ValueError,'sample budget'):
                am.evaluate(seed,labels=['AA'],max_power=18,max_total_samples=1,archive=a)
    def test_measured_nontrivial_archived_range(self):
        # Predeclared classes span pair, high offsuit and low offsuit.
        for seed in am.PINS:
            out=am.evaluate(seed,labels=['AA','AKo','72o'],max_power=18,max_total_samples=3*2**18)
            self.assertEqual(out['prepared_classes'],169);self.assertEqual(out['evaluated_classes'],3)
            self.assertEqual(out['total_samples'],3*2**18)
            self.assertFalse(out['formal_pass'])
            self.assertTrue(all(out['rows'][k]['sample_variance']>0 for k in ('AA','AKo','72o')))
            for k in ('AA','AKo','72o'):
                r=out['rows'][k]
                self.assertLessEqual(r['interval'][0],r['EV']);self.assertGreaterEqual(r['interval'][1],r['EV'])
                # No per-hand EV, policy rows or range probabilities in public logs.
            print('ARCHIVED_MEASURED_QA',json.dumps(dict(seed=seed,prepared=out['prepared_classes'],evaluated=out['evaluated_classes'],
                samples=out['total_samples'],precision=out['proposal_precision_cells'],
                min_halfwidth=min(out['rows'][k]['halfwidth'] for k in ('AA','AKo','72o')),
                max_halfwidth=max(out['rows'][k]['halfwidth'] for k in ('AA','AKo','72o')),
                min_variance=min(out['rows'][k]['sample_variance'] for k in ('AA','AKo','72o')),
                max_variance=max(out['rows'][k]['sample_variance'] for k in ('AA','AKo','72o'))),sort_keys=True),flush=True)

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativeBR128(unittest.TestCase):
    def test_new_independent_128_deal_upper(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.clairvoyant_br_upper import evaluate
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        r=evaluate(native,NativeGame([4,4]),0,{},n=128,seed=12920261212,delta=.001,max_nodes=5000,max_seconds=10)
        self.assertEqual(r['n'],128);self.assertLessEqual(r['upper'],r['physical_upper'])
        self.assertGreaterEqual(r['upper'],r['mean'])
        self.assertLess(r['upper'],r['physical_upper'])
        self.assertFalse(r['formal_pass']);self.assertIsNone(r['full_native_BR_upper'])
        print('BR128_QA',json.dumps({k:r[k] for k in ('n','mean','upper','physical_upper','sample_variance','confidence')},sort_keys=True),flush=True)
