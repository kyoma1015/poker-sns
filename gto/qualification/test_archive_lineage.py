import copy,gzip,hashlib,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gto.qualification import compact_native_replay as m

class Lineage(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.root=Path(tmp.name)
        self.seed=17124101
        state={'identity':{'config':{'stacks':[4]*9},'seed':self.seed,'source_sha256':'obsolete'},'R':{}}
        state['digest']=m.digest(state);self.raw=gzip.compress(json.dumps(state).encode())
        self.p=self.root/f'9max-{self.seed}-iid.json.gz';self.p.write_bytes(self.raw)
        self.pin=(len(self.raw),hashlib.sha1(f'blob {len(self.raw)}\0'.encode()+self.raw).hexdigest())
        self.id={**state['identity'],'source_sha256':'current','migration':dict(old_archive_sha256=hashlib.sha256(self.raw).hexdigest(),old_identity_digest=m.digest(state['identity']),target_game_unchanged=True,optimizer_R_A_RNG_unchanged=True)}
    def check(self,identity):
        with patch.dict(m.PARENT_ARCHIVES,{self.seed:self.pin}):return m.historical_migration(self.seed,identity,self.root)
    def test_valid_historical_source_diff(self):self.assertEqual(self.check(self.id),self.id['migration'])
    def test_bad_lineage_receipt(self):
        x=copy.deepcopy(self.id);x['migration']['old_identity_digest']='bad'
        with self.assertRaisesRegex(ValueError,'receipt mismatch'):self.check(x)
    def test_bad_game_or_seed(self):
        x=copy.deepcopy(self.id);x['config']['stacks'][0]=5
        with self.assertRaisesRegex(ValueError,'game or seed'):self.check(x)
    def test_tampered_parent(self):
        self.p.write_bytes(self.raw+b'x')
        with self.assertRaisesRegex(ValueError,'pinned Git archive'):self.check(self.id)

class ReviewedSource(unittest.TestCase):
    def fixture(self):
        old=dict(source_sha256=m.ARCHIVED_SOURCE_SHA,native_binary_sha256='old-native',action_scope='preflop',average_mode='lazy',config={'stacks':[4]*9})
        state=dict(identity=old,R={'r':[1.,2.]},A={'r':[3.,4.]},rng=[1,2],t=47)
        state['digest']=m.digest(state)
        target=dict(old,source_sha256=m.CURRENT_SOURCE_SHA,native_binary_sha256='new-native')
        return state,target
    def test_reviewed_pair_preserves_entire_payload(self):
        state,target=self.fixture();before=copy.deepcopy(state)
        rebound,binary,source=m.rebind_latest_restore(state,target,allow_rebuilt_native=True)
        self.assertEqual(m.payload(rebound),m.payload(state));self.assertEqual(state,before)
        self.assertFalse(binary);self.assertFalse(source);self.assertEqual(rebound['identity'],target)
        m.checked_state(rebound)
    def test_unreviewed_pair_and_game_change_rejected(self):
        state,target=self.fixture()
        for changed in (dict(target,source_sha256='unknown'),dict(target,config={'stacks':[5]*9}),dict(target,average_mode='sampled')):
            with self.assertRaises(ValueError):m.rebind_latest_restore(state,changed,allow_rebuilt_native=True)
    def test_source_transition_not_native_rebuild_approval(self):
        state,target=self.fixture()
        with self.assertRaisesRegex(ValueError,'native binary differs'):m.rebind_latest_restore(state,target)
    def test_scope_and_digest_remain_enforced(self):
        state,target=self.fixture();state['identity']['action_scope']='allin';target['action_scope']='allin'
        state['digest']=m.digest({k:v for k,v in state.items() if k!='digest'})
        with self.assertRaisesRegex(ValueError,'lazy preflop'):m.rebind_latest_restore(state,target,allow_rebuilt_native=True)
        state['R']['r'][0]=99
        with self.assertRaisesRegex(ValueError,'state digest'):m.rebind_latest_restore(state,target,allow_rebuilt_native=True)
