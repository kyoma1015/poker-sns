import os,json,sys,unittest,copy
from gto.qualification.latest_frozen_receipt import reconcile

class LatestReceipt(unittest.TestCase):
    def fixture(self):
        p=dict(seed=17120101,adopted_updates=1,digest='a'*64,mode='historical',
            baseline_asset=1,baseline_SHA='sha256:'+'b'*64,source_sha='c'*64,
            selected_array_SHA={x:'d'*64 for x in ('R','A','prior','visits')},selected_rng=[3,[1],None])
        q=dict(seed=p['seed'],adopted_updates=0,digest=p['digest'],mode=p['mode'],
            baseline_asset=p['baseline_asset'],baseline_SHA=p['baseline_SHA'],
            source_sha='e'*64,policy_source_sha=p['source_sha'])
        return p,q
    def test_unchanged_receipt_requires_actual_restore(self):
        p,q=self.fixture();r=reconcile(p,q,17120101,'e'*64,'a'*64)
        self.assertTrue(r['latest_report_matched']);self.assertFalse(r['actual_restore_verified'])
    def test_fail_closed_on_every_identity_and_adoption_mismatch(self):
        p,q=self.fixture()
        for k,v in (('seed',2),('adopted_updates',1),('digest','f'*64),('mode','current'),
                    ('baseline_asset',2),('baseline_SHA','f'*64),('source_sha','f'*64),
                    ('policy_source_sha','f'*64),('new_numeric_asset',{}),('selected_rng',[]),
                    ('selected_array_SHA',{})):
            with self.subTest(field=k),self.assertRaises(ValueError):
                reconcile(p,dict(q,**{k:v}),17120101,'e'*64,'a'*64)
        with self.assertRaises(ValueError):reconcile(p,q,17120101,'e'*64,'f'*64)

def run(players):
    from gto.qualification.build import load
    from gto.qualification.recovered_multiplayer_grid import run
    _,native=load(os.environ['QUALIFICATION_BUILD'])
    print('MULTIPLAYER_GRID_QA',json.dumps(run(native,players),sort_keys=True),flush=True)

if __name__=='__main__':run(int(sys.argv[1]))
