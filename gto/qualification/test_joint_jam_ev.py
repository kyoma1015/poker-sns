import json,os,unittest
from fractions import Fraction as F
from gto.qualification import joint_jam_ev as j

class PhysicalLaw(unittest.TestCase):
    def test_exact_card_removal_and_no_call(self):
        group=[(0,1),(2,3)];pairs=[(0,4),(1,5),(2,5),(6,7)]
        r=j.cell(group,pairs,[3,5,7,11],[0]*4,F(7,2),n=2,seed=1)
        self.assertEqual(r['interval'],[3.5,3.5]);self.assertEqual(r['n'],0)
        r=j.cell([(0,1)],[(0,2)],[1],[1],F(1),n=2,seed=1)
        self.assertEqual(r['status'],'UNKNOWN_ZERO_RANGE')
    def test_exact_nonuniform_joint_call_mass_and_grid(self):
        group=[(0,1),(2,3)];pairs=[(0,4),(1,5),(2,5),(6,7)]
        r=j.cell(group,pairs,[3,5,7,11],[F(1,8),0,F(1,4),F(1,16)],F(7,2),n=2**19,seed=1202026121101)
        # hero (0,1): mass7+11; hero(2,3): mass3+5+11.
        # call mass 7/4 + 3/8 + 22/16 = 3.5 / 37.
        self.assertEqual(r['call_mass'],float(F(7,74)))
        self.assertEqual(r['physical_pairs'],5);self.assertEqual(r['positive_call_pairs'],4)
        self.assertGreater(r['sample_variance'],0);self.assertLess(r['CDF_bias_upper'],1e-10)
        self.assertTrue(r['proposal_precision_pass']);self.assertFalse(r['formal_precision_pass'])
        print('JOINT_JAM_MASS_QA',json.dumps(r,sort_keys=True),flush=True)
    def test_reject_duplicate_and_unphysical_cards(self):
        with self.assertRaises(ValueError):j.native_counts([(0,1,1,2)],[1.],2,1)
        with self.assertRaises(ValueError):j.native_counts([(0,1,2,3)]*2,[.5,1.],2,1)

class FixturePolicy:
    policy_digest='fresh-causal-physical-combo-test-v1'
    def row(self,o,average=False):
        if o.round!=0:raise ValueError('terminal jam test must not reach postflop policy')
        # Deliberately suit-sensitive likelihood; cannot use representative suit.
        if set(o.actions)=={0,1}:
            call=F(1,64) if min(o.own)%2==0 else F(1,32)
            return [float(1-call if a==0 else call) for a in o.actions]
        a=9 if not o.history else 23
        if a not in o.actions:a=1
        p=F(1,4) if min(o.own)%2==0 else F(3,4)
        return [float(p if x==a else 1-p if x==0 else 0) for x in o.actions]

class NativePolicy(unittest.TestCase):
    def test_suit_sensitive_native_rfi_threebet_fourbet(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD']);g=NativeGame([100,100]);p=FixturePolicy()
        # Verify raw causal history weights independently of class aggregation.
        hero,pairs,w,calls,profit=j.table(native,g,p,(8,23))
        self.assertEqual(hero,0);self.assertEqual(len(pairs),1326);self.assertEqual(profit,F(21,2))
        for pair,m,c in zip(pairs,w,calls):
            self.assertEqual(m,1 if min(pair)%2==0 else 3)
            self.assertEqual(c,F(1,64) if min(pair)%2==0 else F(1,32))
        for name in j.CONTEXTS:
            r=j.evaluate(native,g,p,expected_digest=p.policy_digest,context=name,labels=['AA','AQs','72o'],
                         n=2**18,seed=1202026121102,max_samples=3*2**18)
            self.assertEqual(r['samples'],3*2**18);self.assertEqual(r['precision_cells'],3)
            self.assertTrue(all(x['physical_pairs']==(6 if k=='AA' else 4 if k=='AQs' else 12)*1225 for k,x in r['rows'].items()))
            print('NATIVE_JOINT_JAM_QA',json.dumps(dict(context=name,samples=r['samples'],precision_cells=r['precision_cells'],
                    max_halfwidth=max(x['halfwidth'] for x in r['rows'].values()),seconds=r['seconds'],scope='fresh causal fixture, NOT trained policy'),sort_keys=True),flush=True)
