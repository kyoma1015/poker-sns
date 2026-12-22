import unittest,json
from types import SimpleNamespace
from fractions import Fraction as F
from gto.qualification.residual_eval.residual_pipeline import evaluate
from gto.qualification.residual_eval.residual_rollout import Budget
from gto.qualification.residual_eval import test_residual_rollout as fixtures
class Pipeline(unittest.TestCase):
    @classmethod
    def setUpClass(cls):fixtures.Rollout.setUpClass()
    def prepared(self):return fixtures.Rollout().prepared(fixtures.CheckCall())
    def run_model(self,q,**kw):
        d=dict(seed=93210,looks=(32,64),family_delta=F(1,10),family_cells=1,half_width_goal=F(1,100),budget=Budget(max_paths=64,seconds=5));d.update(kw);return evaluate(q,**d)
    def test_native_rollout_to_statistical_interval_reproducible_and_narrower(self):
        a=self.run_model(self.prepared());b=self.run_model(self.prepared())
        self.assertEqual(a['samples'],64);self.assertEqual(a['plan_SHA'],b['plan_SHA']);self.assertEqual(a['sample_stream_SHA'],b['sample_stream_SHA']);self.assertEqual(a['result'],b['result'])
        self.assertLess(F(a['result']['interval_width']),100);self.assertFalse(a['formal_pass']);self.assertNotIn('samples_values',json.dumps(a))
    def test_resource_abort_is_not_partial_confidence_success(self):
        with self.assertRaises(ValueError):self.run_model(self.prepared(),budget=Budget(max_paths=32))
        with self.assertRaises(MemoryError):self.run_model(self.prepared(),budget=Budget(max_RSS_bytes=1))
    def test_failed_exit_witness_discards_all_batch_samples(self):
        q=self.prepared();state=[True];q.verify=lambda:state[0];draw=q.draw
        def mutate(*a,**k):
            value=draw(*a,**k);state[0]=False;return value
        q.draw=mutate
        with self.assertRaisesRegex(ValueError,'witness'):self.run_model(q)
    def test_exact_mass_does_not_recompute_terminal_outcome(self):
        def fail(*a,**k):raise AssertionError('exact cell must not be sampled')
        q=SimpleNamespace(support=(F(-50),F(50)),mixture=SimpleNamespace(residual=F(0),terminal=F(3,2),z=F(1)),digest='synthetic-exact',draw=fail)
        a=self.run_model(q);self.assertEqual(a['samples'],0);self.assertEqual(a['result']['interval'],['3/2','3/2'])

if __name__=='__main__':unittest.main(verbosity=2)
