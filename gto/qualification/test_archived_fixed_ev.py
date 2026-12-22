import json,unittest
from gto.qualification import archived_fixed_ev as f

class FixedPlan(unittest.TestCase):
    def test_budget_and_previously_measured_labels_denied(self):
        for labels in (['AA'],['JJ'],['KK','KK']):
            with self.assertRaises(ValueError):f.evaluate(17120101,labels=labels,max_total_samples=2*f.N)
        with self.assertRaisesRegex(ValueError,'sample budget'):
            f.evaluate(17120101,labels=['KK'],max_total_samples=f.N-1)
    def test_fixed_sample_worst_case_radius(self):
        from fractions import Fraction as F
        from gto.qualification.measured_ev import radius
        self.assertLess(float(100*radius(f.N,F(f.N,4*(f.N-1)),f.CELL_DELTA/2)),.05)
    def test_new_fixed_native_precision_cells(self):
        for seed in f.source.PINS:
            r=f.evaluate(seed,labels=['KK'],max_total_samples=f.N);row=r['rows']['KK']
            self.assertEqual(r['prepared_classes'],169);self.assertEqual(r['evaluated_classes'],1)
            self.assertEqual(row['n'],f.N);self.assertGreater(row['sample_variance'],0)
            self.assertLessEqual(row['halfwidth'],.05);self.assertTrue(row['proposal_precision_pass'])
            self.assertFalse(row['formal_precision_pass']);self.assertFalse(r['formal_pass'])
            print('FIXED_EV_QA',json.dumps(dict(seed=seed,n=row['n'],halfwidth=row['halfwidth'],
                 sample_variance=row['sample_variance'],cdf_bias=row['CDF_bias_upper'],
                 proposal_precision_cells=r['proposal_precision_cells'],formal_precision_cells=0),sort_keys=True),flush=True)
