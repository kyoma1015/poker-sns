import os
import unittest
from gto.qualification.frozen_ev_family import evaluate_family


def cell(key='one'):
    return dict(key=key,own=[0,1],pairs=[[5,6],[9,10]],weights=[.3,.7],calls=[1.,1.],profit=0.,prefix=[32,36,40,44,48])


class FrozenFamily(unittest.TestCase):
    def test_confidence_budget_and_order_independent_frozen_inputs(self):
        calls=[]
        def sampler(own,pairs,prob,n,seed,prefix):
            calls.append((n,seed,tuple(prefix)));return .5,0.
        opts=dict(family_delta=.001,halfwidth=.05,max_power=18,max_total_samples=2**19,seed=120,sampler=sampler)
        a=evaluate_family([cell('b'),cell('a')],**opts);first=calls[:];calls.clear()
        b=evaluate_family([cell('a'),cell('b')],**opts)
        self.assertEqual(a,b);self.assertEqual(first,calls);self.assertNotEqual(calls[0][1],calls[1][1])
        self.assertLessEqual(a['cell_delta']*2,a['family_delta']);self.assertEqual(a['total_samples'],2**19)
        self.assertFalse(a['formal_precision_pass'])
        for r in a['cells']:self.assertLessEqual(r['interval'][0],0.);self.assertGreaterEqual(r['interval'][1],0.)
    def test_invalid_family_rejected_before_sampling(self):
        def forbidden(*args):raise AssertionError('no sampler call expected')
        opts=dict(family_delta=.001,halfwidth=.05,max_power=18,max_total_samples=2**19,seed=120,sampler=forbidden)
        for cells in ([cell(),cell()], [cell(),dict(cell('bad'),pairs=[[0,6],[9,10]])], [cell(),dict(cell('bad'),pairs=[[5,6],[6,5]])]):
            with self.assertRaises(ValueError):evaluate_family(cells,**opts)
        with self.assertRaisesRegex(ValueError,'sample budget'):
            evaluate_family([cell()],**dict(opts,max_total_samples=1))


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativeFrozenFamily(unittest.TestCase):
    def test_real_native_equity_sampler_known_royal_board(self):
        r=evaluate_family([cell()],family_delta=.001,halfwidth=.05,max_power=18,max_total_samples=2**18,seed=120)
        self.assertEqual(r['cells'][0]['latest_sample_EV'],0.)
        self.assertLessEqual(r['cells'][0]['interval'][0],0.);self.assertGreaterEqual(r['cells'][0]['interval'][1],0.)
        self.assertFalse(r['formal_precision_pass'])
