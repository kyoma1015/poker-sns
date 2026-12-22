import inspect,json,os,unittest
from fractions import Fraction as F
from gto.qualification import archived_integer_ev as v2, archived_measured_169 as v1, measured_ev as ev

class ExactGrid(unittest.TestCase):
    def test_integer_normalization_preserves_exact_ratios(self):
        self.assertEqual(v2.integer_weights([F(1,3),F(2,7),F(0)]),(7,6,0))
        self.assertEqual(v2.integer_weights([0,0]),(0,0))
        with self.assertRaises(ValueError):v2.integer_weights([F(-1,3)])
    def test_grid_matches_rational_oracle(self):
        for masses in ([1,2,0,9],[2**4096+1,2**4095-1,3],[0,1,0]):
            z=sum(masses)
            self.assertEqual(v2.grid(masses),ev.proposal([F(m,z) for m in masses]))
        with self.assertRaises(ValueError):v2.grid([0,0])
    def test_no_external_input_overrides(self):
        for f in (v1.evaluate,v2.evaluate):
            self.assertNotIn('archive',inspect.signature(f).parameters)
            self.assertNotIn('sampler',inspect.signature(f).parameters)
            with self.assertRaises(TypeError):f(17120101,labels=['JJ'],max_power=18,max_total_samples=2**18,archive={})
        with self.assertRaisesRegex(ValueError,'sample budget'):
            v2.evaluate(17120101,labels=['JJ'],max_power=18,max_total_samples=1)

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NewNativeQA(unittest.TestCase):
    def test_new_measured_cells_from_integer_ranges(self):
        # Disjoint from AA/AKo/72o in v1. Predeclared scope, fresh RNG.
        for seed in v1.PINS:
            r=v2.evaluate(seed,labels=['JJ','AQs','T9s'],max_power=20,max_total_samples=3*2**20)
            self.assertEqual(r['prepared_classes'],169);self.assertEqual(r['evaluated_classes'],3)
            self.assertFalse(r['formal_pass']);self.assertLessEqual(r['total_samples'],3*2**20)
            rows=[r['rows'][k] for k in ('JJ','AQs','T9s')]
            for x in rows:
                self.assertGreater(x['trace'][-1]['sample_variance'],0.)
                self.assertLessEqual(x['trace'][-1]['measured_radius'],x['trace'][-1]['mean_only_radius'])
                self.assertLess(x['CDF_bias_upper'],1e-10)
            print('INTEGER_EV_QA',json.dumps(dict(seed=seed,prepared=r['prepared_classes'],evaluated=r['evaluated_classes'],
                samples=r['total_samples'],setup_seconds=r['setup_seconds'],precision=r['proposal_precision_cells'],
                min_halfwidth=min(x['halfwidth'] for x in rows),max_halfwidth=max(x['halfwidth'] for x in rows),
                min_radius_ratio=min(x['trace'][-1]['measured_radius']/x['trace'][-1]['mean_only_radius'] for x in rows),
                max_cdf_bias=max(x['CDF_bias_upper'] for x in rows)),sort_keys=True),flush=True)
    def test_exact_deal_dp_against_finite_oracle_and_new_upper(self):
        import random
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.multiplayer_joint import Joint
        from gto.qualification.finite_br_candidate import enclose_streaming
        from gto.qualification.native_frontier_intervals import envelopes
        from gto.qualification.clairvoyant_deal_dp import deal_upper,evaluate
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([4,4])
        rng=random.Random(12920261213)
        for _ in range(3):
            q=Joint(native,game,[rng.sample(range(52),52)],[1.],max_nodes=5000,max_seconds=10,action_scope='native')
            leaves=[i for i,node in enumerate(q.nodes) if node['actor']<0]
            for owner in (0,1):
                old=enclose_streaming(q,q.policy(),owner,envelopes(q,owner,leaves))
                self.assertAlmostEqual(float(deal_upper(q,owner,{})),old['BR_interval'][1],places=11)
        r=evaluate(native,game,0,{},n=256,seed=12920261214,delta=.001,max_nodes=5000,max_seconds=10)
        self.assertEqual(r['n'],256);self.assertLess(r['upper'],r['physical_upper'])
        self.assertGreaterEqual(r['upper'],r['mean'])
        self.assertFalse(r['formal_pass']);self.assertIsNone(r['full_native_BR_upper'])
        print('BR_DP_QA',json.dumps({k:r[k] for k in ('n','nodes','mean','upper','physical_upper','sample_variance','confidence')},sort_keys=True),flush=True)
