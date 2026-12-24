import itertools,math,random,time,unittest
from fractions import Fraction as F
from gto.qualification.three_hand_partition import complement,PartitionBudget
from gto.qualification.public_policy_posterior import Posterior

class ExactDense(unittest.TestCase):
    def test_asymmetric_independent_enumeration_all_blockers(self):
        for seed in (17,23,41):
            rng=random.Random(seed);pairs=list(itertools.combinations(range(9),2))
            a={h:F(rng.randrange(5),7) for h in pairs};b={h:F(rng.randrange(7),11) for h in pairs}
            got,meta=complement(a,b)
            for banned in itertools.combinations(range(11),2):
                exact=sum((x*y for h,x in a.items() for k,y in b.items() if len(set(h+k+banned))==6),F(0))
                self.assertEqual(got[banned],exact)
            self.assertEqual(meta['sampled_private_assignments'],0)
    def test_dense_three_posterior_all_owner_class_queries(self):
        rng=random.Random(71);pairs=list(itertools.combinations(range(12),2));rows=[{h:F(rng.randrange(1,5),7+i) for h in pairs} for i in range(3)]
        post=Posterior(rows,dict(events=(),private_scope='explicit restricted private support'))
        exact=sum((a*b*c for h,a in rows[0].items() for k,b in rows[1].items() if not set(h)&set(k) for q,c in rows[2].items() if len(set(h+k+q))==6),F(0))
        self.assertEqual(post.Z,exact);self.assertFalse(post.sparse_exact)
        for hero in range(3):
            masses=[post.conditional_mass(hero,[h]) for h in pairs]
            self.assertEqual(sum(masses),exact)
        self.assertEqual(len(post._three),3)
    def test_full_52_dense_asymmetry_exact_closed_identity(self):
        # Unit right factors and varying left factors. After banning two hero
        # cards each surviving left hand has C(48,2) disjoint right hands.
        pairs=list(itertools.combinations(range(52),2));a={h:F(1+(h[0]+h[1])%5,13) for h in pairs};b=dict.fromkeys(pairs,F(1))
        got,_=complement(a,b)
        for h in ((0,1),(7,23),(50,51)):
            expected=sum((w for k,w in a.items() if not set(h)&set(k)),F(0))*1128
            self.assertEqual(got[h],expected)
    def test_budget_and_mutation_guards(self):
        with self.assertRaises(PartitionBudget):complement({(0,1):F(1,17)},{(2,3):F(1)},max_scale_bits=2)
        with self.assertRaises(ValueError):complement({(0,0):F(1)},{(2,3):F(1)})
        def reject():raise ValueError('frozen witness')
        with self.assertRaisesRegex(ValueError,'frozen witness'):complement({(0,1):F(1)},{(2,3):F(1)},check=reject)
        post=Posterior([{(0,1):F(1,2**8200)}]*3,dict(events=(),private_scope='explicit restricted private support'))
        # sparse exact path does not need integer scaling
        self.assertEqual(post.Z,0)
    def test_multiway_collision_intervals_enclose_independent_oracle(self):
        from gto.qualification.three_hand_partition import matching_interval
        rng=random.Random(29);pairs=list(itertools.combinations(range(8),2))
        for n in (2,3,4):
            rows=[{h:F(rng.randrange(4),5) for h in pairs[:8]} for _ in range(n)]
            exact=F(0)
            for hands in itertools.product(*(tuple(r) for r in rows)):
                if len(set(c for h in hands for c in h))==2*n:exact+=math.prod(rows[i][h] for i,h in enumerate(hands))
            interval,_=matching_interval(rows);self.assertLessEqual(interval[0],exact);self.assertGreaterEqual(interval[1],exact)
        rows=[{(2*i,2*i+1):F(i+1,7)} for i in range(9)]
        interval,_=matching_interval(rows);self.assertEqual(interval[0],interval[1])
    def test_actual_native_dense_three_posterior_and_169_partition(self):
        import os
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.public_policy_posterior import build
        from gto.qualification.residual_eval.posterior_math import public_events
        from gto.abstract.model import CLASSES,classes
        class Dense:
            policy_digest='native-dense-three-fixture'
            def row(self,o,average=False):
                v=F(1+(sum(o.own)+o.actor)%3,4) if max(o.own)<9 else F(0)
                other=0 if 0 in o.actions else max(o.actions)
                return [v if a==1 else 1-v if a==other else F(0) for a in o.actions]
        _,native=load(os.environ['QUALIFICATION_BUILD']);game=NativeGame([4]*3);p=Dense()
        events,_,_=public_events(native,game,(1,)*3,(40,41,42));post=build(native,game,p,events,policy_digest=p.policy_digest,verify=lambda:True)
        expected=F(0)
        for hs in itertools.product(itertools.combinations(range(9),2),repeat=3):
            if len(set(sum(hs,())))==6:expected+=math.prod(F(1+(sum(h)+i)%3,4) for i,h in enumerate(hs))
        self.assertEqual(post.Z,expected);self.assertFalse(post.sparse_exact)
        self.assertEqual(sum((post.conditional_mass(0,h) for h in classes()),F(0)),expected)
        self.assertEqual(post.summary()['normalizer_status'],'EXACT')
