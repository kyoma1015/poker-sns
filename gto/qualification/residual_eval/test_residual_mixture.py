import random,unittest
from fractions import Fraction as F
from types import SimpleNamespace as S
from unittest.mock import patch
from gto.qualification.residual_eval import residual_mixture as m


class Q:pass


def fixture():
    q=Q();q.digest='new-synthetic-residual';q.groups={'X':((0,1),(2,3)),'Y':((4,5),)}
    q.pairs=((0,1),(0,2),(4,5),(6,7))
    q.leaves=[S(ident=0,own={(0,1):F(1,3),(2,3):F(2,5),(4,5):F(1,2)},opponent=(F(2),F(3),F(5),F(7)),prefix=(8,1)),S(ident=1,own={(0,1):F(3,7),(2,3):F(1,4),(4,5):F(2,3)},opponent=(F(1),F(2),F(4),F(3)),prefix=(8,23,1))]
    q.terminal_mass={'X':F(1),'Y':F(2)};q.terminal={'X':F(2),'Y':F(3)};q.den={}
    for label,group in q.groups.items():
        residual=sum((leaf.own[h]*w for leaf in q.leaves for h in group for op,w in zip(q.pairs,leaf.opponent) if not set(h)&set(op)),F(0))
        q.den[label]=q.terminal_mass[label]+residual
    return q


def probs(cdf):
    previous=0;out={}
    for item,current in zip(cdf.items,cdf.cdf):out[item]=F(current-previous,cdf.total);previous=current
    return out


class ExactResidualCDF(unittest.TestCase):
    def test_joint_law_and_expectation_equal_independent_dense_residual(self):
        q=fixture();mix=m.ResidualMixture(q,'X',expected_digest=q.digest);joint={};expected=F(0);dense=F(0)
        leaf_prob=probs(mix._leaf_cdf)
        for leaf in q.leaves:
            hp=probs(mix._own_cdfs[leaf.ident]);op=probs(mix._op_cdfs[leaf.ident])
            for h in q.groups['X']:
                compatible=sum((p for other,p in op.items() if not set(h)&set(other)),F(0))
                for other,w in zip(q.pairs,leaf.opponent):
                    if set(h)&set(other):continue
                    actual=leaf_prob[leaf.ident]*hp[h]*op[other]/compatible
                    want=leaf.own[h]*w/mix.residual
                    self.assertEqual(actual,want);joint[leaf.ident,h,other]=actual
                    payoff=3*leaf.ident+sum(h)-sum(other)
                    expected+=actual*payoff;dense+=leaf.own[h]*w*payoff
        self.assertEqual(sum(joint.values()),1);self.assertEqual(expected,dense/mix.residual)
        self.assertEqual(mix.combine(expected),(q.terminal['X']+dense)/q.den['X'])

    def test_opponent_CDF_shared_across_labels_not_copied_per_own(self):
        q=fixture();a=m.ResidualMixture(q,'X',expected_digest=q.digest);b=m.ResidualMixture(q,'Y',expected_digest=q.digest)
        for leaf in q.leaves:
            self.assertIs(a._op_cdfs[leaf.ident],b._op_cdfs[leaf.ident])
            self.assertIs(a.leaves[leaf.ident][1],b.leaves[leaf.ident][1])
        with patch.object(m,'integer_weights',side_effect=AssertionError('per-draw rational normalization')):
            for _ in range(20):a.draw(random.Random(_));b.draw(random.Random(100+_))

    def test_new_fixed_seed_reproducibility_and_guard_each_rejection(self):
        q=fixture();mix=m.ResidualMixture(q,'X',expected_digest=q.digest)
        a=random.Random(1123);b=random.Random(1123)
        self.assertEqual([mix.draw(a) for _ in range(64)],[mix.draw(b) for _ in range(64)])
        self.assertFalse(mix.contract()['old_MC_seed_stream_preserved'])
        class Sequence:
            calls=0
            def randrange(self,n):self.calls+=1;return 0 if self.calls<4 else n-1
        rng=Sequence();checks=[];sample=mix.draw(rng,check=lambda:checks.append(True))
        self.assertEqual(len(checks),4);self.assertEqual(sample[2],(6,7))
        class Stop:
            n=0
            def __call__(self):
                self.n+=1
                if self.n==4:raise TimeoutError('new synthetic guard')
        with self.assertRaises(TimeoutError):mix.draw(Sequence(),check=Stop())
        with self.assertRaises(TimeoutError):mix.draw(random.Random(1),check=lambda:False)

    def test_zero_compatible_marginal_rejected_before_opponent_loop(self):
        q=Q();q.digest='zero-compatible-fixture';q.groups={'X':((0,1),(2,3))};q.pairs=((0,1),)
        q.leaves=[S(ident=0,own={(0,1):F(1),(2,3):F(1)},opponent=(F(1),),prefix=(8,1))]
        q.den={'X':F(1)};q.terminal_mass={'X':F(0)};q.terminal={'X':F(0)}
        mix=m.ResidualMixture(q,'X',expected_digest=q.digest)
        for i in range(16):self.assertEqual(mix.draw(random.Random(i))[1],(2,3))
        mix._own_cdfs[0]=m.ExactCDF(((0,1),),(1,))
        with self.assertRaisesRegex(ValueError,'zero compatible'):mix.draw(random.Random(1))

    def test_same_integer_draw_boundaries_as_old_pick_and_budget_exhaustion(self):
        c=m.ExactCDF(('a','b','c'),(F(1,7),F(0),F(2,3)))
        class At:
            def __init__(self,i):self.i=i
            def randrange(self,total):self.total=total;return self.i
        for i in range(c.total):
            want='a' if i<c.cdf[0] else 'c'
            self.assertEqual(c.draw(At(i)),want)
        q=fixture();mix=m.ResidualMixture(q,'X',expected_digest=q.digest)
        class Collision:
            def randrange(self,n):return 0
        with patch.object(m,'MAX_REJECTIONS',2):
            with self.assertRaisesRegex(TimeoutError,'rejection budget'):mix.draw(Collision())
