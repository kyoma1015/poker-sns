import math, random, unittest
from fractions import Fraction as F
from gto.qualification.bound_refinement import plan_bounds, intersect_intervals, conditional_cell


def reference(rows, counts, column):
    total, groups = F(0), {}
    for p, lo, hi in rows:
        if not p: total += (lo, hi)[column]
        else: groups.setdefault(p[0][0], []).append((p, lo, hi))
    for key, records in groups.items():
        total += max(reference([(p[1:],lo,hi) for p,lo,hi in records if p[0][1]==a], counts, column)
                     for a in range(counts[key]))
    return total

class RefinedBounds(unittest.TestCase):
    def test_exact_hidden_world_plan_reduction(self):
        rng = random.Random(12)
        counts = {'a':2,'b':3,'c':2}
        rows = []
        for _ in range(1000):
            plan = (('a',0),('b',rng.randrange(3))) if rng.randrange(2) else (('a',1),('c',rng.randrange(2)))
            lo = F(rng.randrange(-100,100),13)
            rows.append((plan,lo,lo+F(rng.randrange(5),7)))
        rows.append(((),F(-1),F(2)))
        self.assertEqual(plan_bounds(rows,counts),tuple(reference(rows,counts,c) for c in (0,1)))
    def test_hidden_worlds_summed_before_max(self):
        rows=[((('a',0),),F(4),F(4)),((('a',1),),F(-2),F(-2)),((('a',0),),F(-3),F(-3)),((('a',1),),F(3),F(3))]
        self.assertEqual(plan_bounds(rows,{'a':2}),(F(1),F(1)))
    def test_imperfect_recall_and_illegal_action(self):
        for rows in ([((('a',0),('b',0)),F(0),F(0)),((('a',1),('b',0)),F(0),F(0))], [((('a',2),),F(0),F(0))]):
            with self.assertRaises(ValueError):plan_bounds(rows,{'a':2,'b':2})
    def test_joint_interval_never_wider(self):
        self.assertEqual(intersect_intervals([(-.2,.1),(-.1,.2)],(-50,50)),(-.1,.1))
        with self.assertRaises(ValueError):intersect_intervals([(0,1),(2,3)],(-50,50))
    def test_dyadic_ev_candidate_keeps_confidence_and_budget(self):
        means=iter([.5,.501]); calls=[]
        def sample(own,pairs,prob,n,seed):
            calls.append(n); return next(means),0.
        r=conditional_cell([0,1],[(2,3)],[1.],[1.],1.,delta=.01,seed=8,halfwidth=.0001,max_power=19,sampler=sample)
        self.assertEqual(calls,[2**18,2**18]);self.assertEqual(r['n'],2**19)
        self.assertFalse(r['formal_precision_pass'])
        self.assertLessEqual(r['halfwidth'],min(t['single_look_halfwidth'] for t in r['trace'])+1e-12)
        self.assertGreaterEqual(r['interval'][0],r['trace'][0]['interval'][0])
        self.assertLessEqual(r['interval'][1],r['trace'][0]['interval'][1])
