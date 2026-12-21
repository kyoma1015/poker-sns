import os,itertools,unittest
from fractions import Fraction as F
from gto.qualification.build import load
from gto.native.training import NativeGame
from gto.qualification.public_policy_posterior import build,Posterior
from gto.qualification.residual_eval.posterior_math import public_events

class Provider:
    policy_digest='new-public-policy-fixture'
    def row(self,o,average=False):
        assert not hasattr(o,'holes') and not hasattr(o,'deck')
        p=F(1)
        if o.round==0:
            p=(F(1,4) if min(o.own)>=48 else F(3,4)) if o.actor==0 else (F(1,5) if 44 in o.own else F(4,5))
        other=0 if 0 in o.actions else max(o.actions)
        return [p if a==1 else 1-p if a==other else F(0) for a in o.actions]

class PosteriorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def test_native_causal_bayes_blockers_and_intervention(self):
        g=NativeGame([4,4]);p=Provider();pairs=((48,49),(44,45),(0,1));board=(8,21,30,39,40)
        events,_,_=public_events(self.native,g,(1,)*6,board)
        a=build(self.native,g,p,events,policy_digest=p.policy_digest,verify=lambda:True,pairs=pairs)
        expected={}
        for x,y in itertools.permutations(pairs,2):expected[x,y]=(F(1,4) if min(x)>=48 else F(3,4))*(F(1,5) if 44 in y else F(4,5))
        z=sum(expected.values());self.assertEqual(a.Z,z)
        self.assertEqual(dict(a.iter_joint()),{k:v/z for k,v in expected.items()})
        self.assertEqual(a.conditional_mass(0,[(48,49)]),F(1,4))
        forced=build(self.native,g,p,events,policy_digest=p.policy_digest,verify=lambda:True,pairs=pairs,forced_actions=(0,))
        self.assertEqual(forced.factors[0][48,49],1);self.assertNotEqual(forced.fingerprint(),a.fingerprint())
        self.assertNotIn('factors',a.summary())
    def test_false_budget_and_unproved_multiplayer_normalization(self):
        g=NativeGame([4,4]);p=Provider();events,_,_=public_events(self.native,g,(1,)*6,(8,21,30,39,40))
        for kw in ({'verify':lambda:False},{'max_policy_rows':1}):
            args=dict(policy_digest=p.policy_digest,verify=lambda:True,pairs=((0,1),(2,3)));args.update(kw)
            with self.assertRaises(ValueError):build(self.native,g,p,events,**args)
        rows=[{h:F(1+(i%2),2) for i,h in enumerate(itertools.combinations(range(12),2))}]*3
        multi=Posterior(rows,dict(private_scope='explicit restricted private support',events=()))
        self.assertIsNone(multi.Z)
        with self.assertRaises(ValueError):multi.conditional_mass(0)
    def test_uniform_two_to_nine_matching_is_not_product_marginal_approximation(self):
        pairs=tuple(itertools.combinations(range(47),2));row=dict.fromkeys(pairs,F(1))
        for n in range(2,10):
            p=Posterior([row]*n,dict(private_scope='all board-compatible hands',events=tuple(('card',c) for c in range(47,52))))
            import math
            expected=1
            for i in range(n):expected*=math.comb(47-2*i,2)
            self.assertEqual(p.Z,expected)
            self.assertEqual(p.conditional_mass(0,[(0,1)])/p.Z,F(1,len(pairs)))
        # Two disjoint-match factors are not independent marginals.
        self.assertEqual(Posterior([row,row],dict()).joint_mass(((0,1),(0,2))),0)

    def test_all_169_groups_partition_actual_full_physical_native_posterior(self):
        from gto.abstract.model import CLASSES,classes
        class Flat:
            policy_digest='flat-native-posterior-fixture'
            def row(self,o,average=False):return [F(int(a==1)) for a in o.actions]
        p=Flat();g=NativeGame([4,4]);events,_,_=public_events(self.native,g,(1,)*6,(8,21,30,39,40))
        post=build(self.native,g,p,events,policy_digest=p.policy_digest,verify=lambda:True,seconds=5)
        masses={label:post.conditional_mass(0,hands) for label,hands in zip(CLASSES,classes())}
        self.assertEqual(len(masses),169);self.assertEqual(sum(masses.values()),post.Z)
        self.assertEqual(post.Z,1070190)
        self.assertEqual(sum((m/post.Z for m in masses.values()),F(0)),1)

    def test_actual_native_three_six_nine_sparse_nonuniform_matching(self):
        class Sparse:
            policy_digest='sparse-multiway-actual-native-model'
            def row(self,o,average=False):
                a=(2*o.actor,2*o.actor+1);b=(20+2*o.actor,21+2*o.actor)
                p=F(1,3) if tuple(o.own)==a else F(2,3) if tuple(o.own)==b else F(0)
                other=0 if 0 in o.actions else max(o.actions)
                return [p if x==1 else 1-p if x==other else F(0) for x in o.actions]
        for n in (3,6,9):
            with self.subTest(players=n):
                game=NativeGame([4]*n);p=Sparse();events,_,_=public_events(self.native,game,(1,)*n,(44,45,46))
                post=build(self.native,game,p,events,policy_digest=p.policy_digest,verify=lambda:True,seconds=30)
                choices=[[(2*i,2*i+1),(20+2*i,21+2*i)] for i in range(n)]
                expected={}
                for hands in itertools.product(*choices):
                    if len(set(c for h in hands for c in h))!=2*n:continue
                    w=F(1)
                    for i,h in enumerate(hands):w*=F(1,3) if h==choices[i][0] else F(2,3)
                    expected[hands]=w
                z=sum(expected.values());self.assertTrue(post.sparse_exact);self.assertEqual(post.Z,z)
                self.assertEqual(dict(post.iter_joint()),{h:w/z for h,w in expected.items()})
                self.assertEqual(sum((post.conditional_mass(0,[h]) for h in choices[0]),F(0)),z)
