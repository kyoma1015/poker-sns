import contextlib,inspect,io,json,unittest
from gto.qualification import readonly_stage_receipt as r,frozen_original_eval as f

class AggregateReceipt(unittest.TestCase):
    def test_completed_stage_has_no_private_rows(self):
        digest='a'*64;out=io.StringIO()
        with contextlib.redirect_stdout(out):
            r.emit(17120101,digest,'restore')
            r.emit(17120101,digest,'action',action={'paths':4,'contexts':{'rfi':{'legal_actions':[0,1],
               'rows':{'PRIVATE_HAND_SENTINEL':{'EVs':{'0':{'proposal_precision_pass':True,'EV':'PRIVATE_VALUE_SENTINEL'},
                                                       '1':{'proposal_precision_pass':False}}}}}}})
            r.emit(17120101,digest,'jam',jam={'samples':100,'precision_cells':1,'contexts':{'rfi':{
               'samples':100,'precision_cells':1,'rows':{'PRIVATE_HAND_SENTINEL':{'halfwidth':.04}}}}})
            r.emit(17120101,digest,'br',br=dict(owner=0,n=16,BR_relaxed_upper=50.,baseline_EV_lower=-50.,
                 gain_upper=100.,confidence=.9995,private_state='PRIVATE_STATE_SENTINEL'))
        self.assertNotIn('PRIVATE_',out.getvalue())
        lines=[json.loads(line.split('=',1)[1]) for line in out.getvalue().splitlines()]
        self.assertEqual([x['stage'] for x in lines],['restore','action','jam','br'])
        self.assertTrue(all(x['array_rng_match'] and not x['formal_pass'] for x in lines))
        self.assertEqual(lines[1]['contexts']['rfi']['precision'],1)
        self.assertEqual(lines[2]['contexts']['rfi']['max_halfwidth'],.04)
        self.assertEqual(lines[3]['gain_upper'],100.)
    def test_reject_invalid_identity_and_stage_payload(self):
        with self.assertRaises(ValueError):r.emit(17120101,'bad','restore')
        with self.assertRaises(ValueError):r.emit(17120101,'a'*64,'restore',action={})
        with self.assertRaises(ValueError):r.emit(17120101,'a'*64,'unknown')
    def test_receipts_after_actual_identity_checks_and_before_later_stage(self):
        code=inspect.getsource(f.restore_and_evaluate)
        self.assertLess(code.index('exact original selected policy digest required'),code.index("checked_stage('restore')"))
        self.assertLess(code.index("checked_stage('restore')"),code.index('result=ev.evaluate_policy'))
        self.assertLess(code.index("checked_stage('action'"),code.index('parts={name:joint_jam_ev.evaluate'))
        self.assertLess(code.index("checked_stage('jam'"),code.index('bounds=[]'))
        self.assertIn('rng_before!=rng.getstate() or policy.policy_digest',code)
        self.assertIn("checked_stage('br',br=bounds[-1])",code)
