"""Cross-branch contract: nonfold opt-in must retain exact large-rational CI."""
import hashlib,sys,unittest
from contextlib import contextmanager
from fractions import Fraction as F
from types import SimpleNamespace
from . import residual_pipeline as p,residual_confidence as c,rational_wire as w


class Fixed:
    digest='a'*64
    support=(F(-50),F(50))
    def __init__(self,estimator):
        self.estimator=estimator
        self.mixture=SimpleNamespace(z=F(1),terminal=F(0),residual=F((1<<16000)+1,(1<<16001)+3))
        self.draws=0
    @contextmanager
    def batch(self):yield self
    def draw(self,rng,*,budget):
        self.draws+=1
        return F(rng.randrange(-2,3),2)


class Bridge(unittest.TestCase):
    def run_cell(self,estimator,*,prepared=None,**kw):
        args=dict(seed=17,looks=(4,8),family_delta=F(1,1000),family_cells=24,
            half_width_goal=F(1,20),budget=SimpleNamespace(max_paths=8,check=lambda:None),estimator=estimator)
        args.update(kw)
        return p.evaluate(prepared or Fixed(estimator),**args)

    def test_nonfold_large_fraction_ci_roundtrip(self):
        old=sys.get_int_max_str_digits()
        try:
            sys.set_int_max_str_digits(4300)
            q=Fixed('nonfold-rb-v1');r=self.run_cell(q.estimator,prepared=q)
            self.assertGreater(len(r['result']['interval_width']),8600)
            self.assertEqual(r['samples'],8)
            for point in r['curve']:
                c.verify_moments(point,support=q.support,terminal_contribution=0,residual_mass=q.mixture.residual)
            self.assertEqual(w.parse(r['result']['residual_mass']),q.mixture.residual)
            self.assertFalse(r['formal_pass']);self.assertIsNone(r['full_native_BR_upper'])
            self.assertEqual(sys.get_int_max_str_digits(),4300)
        finally:sys.set_int_max_str_digits(old)

    def test_distinct_seed_namespaces_and_repeatability(self):
        a=self.run_cell('fold-rb-v1');b=self.run_cell('nonfold-rb-v1');other=self.run_cell('nonfold-rb-v1')
        self.assertNotEqual(a['plan_SHA'],b['plan_SHA']);self.assertNotEqual(a['plan']['seed'],b['plan']['seed'])
        self.assertEqual(b['plan']['seed'],int.from_bytes(hashlib.sha256(('nonfold-rb-v1:'+'a'*64+':17').encode()).digest()[:16],'big'))
        self.assertEqual(b['sample_stream_SHA'],other['sample_stream_SHA']);self.assertEqual(b['result'],other['result'])

    def test_no_default_or_time_policy_promotion(self):
        q=Fixed('nonfold-rb-v1')
        for kw in (dict(estimator='raw'),dict(estimator='fold-rb-v1'),dict(estimator=q.estimator,time_stop=True)):
            with self.subTest(kw=kw),self.assertRaises(ValueError):
                self.run_cell(prepared=q,**kw)
        self.assertEqual(q.draws,0)

if __name__=='__main__':unittest.main()
