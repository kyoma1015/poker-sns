import json,os,unittest
from fractions import Fraction as F
from gto.qualification import recovered_condition_spec as s

class RecoveredSpec(unittest.TestCase):
    def test_numeric_sets_and_exact_chip_resolution(self):
        self.assertEqual(len(s.STACKS),20);self.assertEqual(len(set(s.STACKS)),20)
        self.assertEqual((s.STACKS[0],s.STACKS[-1]),(5,300))
        self.assertIn(80,s.STACKS);self.assertNotIn(75,s.STACKS)
        self.assertEqual(list(map(len,s.targets())),[5,30,150])
        self.assertEqual(len(set(s.RAKE)),7)
        bb=s.minimum_exact_bb_chips()
        self.assertEqual(bb,80)
        self.assertIn(F('17.1875'),s.targets()[2])
        for stage in s.targets():
            for x in stage:self.assertEqual(F(s.target_action(x,bb)-2,bb),x)
        with self.assertRaisesRegex(ValueError,'fractional chip'):s.target_action(F('2.2'),2)
    def test_over_cap_not_rounded_or_converted_to_jam(self):
        r=s.map_targets([F(2),F(3),F(7)],bb=40,legal_actions=[0,1,82,202],stack_cap_chips=200)
        self.assertEqual([x['status'] for x in r['configured']],['LEGAL','NOT_LEGAL_IN_STATE','OVER_CAP'])
        self.assertEqual(r['all_in']['action'],202)
        self.assertEqual(r['all_native_legal_actions'],[0,1,82,202])
        self.assertFalse(r['formal_pass'])
    def test_actual_native_fractional_targets_without_pruning(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,native=load(os.environ['QUALIFICATION_BUILD'])
        bb=s.minimum_exact_bb_chips();checks=0
        for stack in s.STACKS:
            game=NativeGame([stack*bb]*2,bb=bb)
            state=native.NativeState(game)
            for c in (0,1,2,3):state.apply_action(c)
            legal=state.legal_actions()
            r=s.map_targets(s.OPEN,bb=bb,legal_actions=legal,stack_cap_chips=stack*bb)
            self.assertEqual(r['all_native_legal_actions'],legal)
            self.assertTrue(all(x['status']=='LEGAL' for x in r['configured']))
            self.assertEqual(r['all_in']['status'],'LEGAL');checks+=1
        print('RECOVERED_SPEC_QA',json.dumps(dict(stack_cases=checks,**s.receipt()),sort_keys=True),flush=True)
