import json,os,unittest
from fractions import Fraction as F
from gto.qualification.archived_hu50_br import class_value,evaluate

class ArchivedHU50(unittest.TestCase):
    def test_exact_weighting_then_max_not_per_action_averaging(self):
        nodes=[('max',(0,1),(1,2),None),
               ('policy',(0,1),(3,4),'rfi'),('upper',F(2)),
               ('upper',F(0)),('upper',F(8))]
        ctx={'rfi':{'AA':dict(actions=[0,1],frequency=[.25,.75])}}
        self.assertEqual(class_value(nodes,ctx,'AA'),6)
        ctx['rfi']['AA']['actions']=[0,2]
        with self.assertRaisesRegex(ValueError,'outside native legality'):
            class_value(nodes,ctx,'AA')
    def test_actual_hu50_two_seeds_all_owner_upper(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        for seed in (17120101,17120102):
            for owner in (0,1):
                r=evaluate(native,NativeGame([100,100]),seed,owner)
                self.assertEqual(r['opponent_combos'],1326);self.assertEqual(r['opponent_classes'],169)
                self.assertLess(r['upper'],50.);self.assertFalse(r['sampled_chance'])
                self.assertFalse(r['formal_pass']);self.assertIsNone(r['full_native_BR_upper'])
                print('ARCHIVED_HU50_BR_QA',json.dumps(r,sort_keys=True),flush=True)
