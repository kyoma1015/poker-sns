import gzip
import hashlib
import json
import os
import unittest
from gto.qualification.compact_native_replay import decode_archive, digest, payload, rebind, restore_pair, ARCHIVES


class ArchiveIdentity(unittest.TestCase):
    def fixture(self):
        state = dict(identity={'config':{'stacks':[4]*9},'native_binary_sha256':'original','source_sha256':'pinned'},
                     R={'a':[1.,2.]}, A={'a':[3.,4.]}, rng=[1,2], t=4)
        state['digest'] = digest(state)
        return state
    def test_pinned_archive_and_payload(self):
        state = self.fixture()
        raw = gzip.compress(json.dumps(state).encode())
        sha = hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        self.assertEqual(decode_archive(raw,size=len(raw),blob_sha=sha),state)
        with self.assertRaisesRegex(ValueError,'Git archive identity'):
            decode_archive(raw+b'x',size=len(raw),blob_sha=sha)
        state['R']['a'][0]=99
        altered=gzip.compress(json.dumps(state).encode())
        altered_sha=hashlib.sha1(f'blob {len(altered)}\0'.encode()+altered).hexdigest()
        with self.assertRaisesRegex(ValueError,'state digest'):
            decode_archive(altered,size=len(altered),blob_sha=altered_sha)
    def test_explicit_rebuilt_native_and_protected_identity(self):
        state=self.fixture(); before=digest(state)
        rebound,exact=rebind(state,state['identity']);self.assertTrue(exact)
        self.assertEqual(payload(rebound),payload(state))
        changed=dict(state['identity'],native_binary_sha256='rebuilt')
        with self.assertRaisesRegex(ValueError,'native binary differs'):rebind(state,changed)
        rebound,exact=rebind(state,changed,allow_rebuilt_native=True)
        self.assertFalse(exact);self.assertEqual(payload(rebound),payload(state))
        with self.assertRaisesRegex(ValueError,'source/game/proposal'):
            rebind(state,dict(changed,source_sha256='other'),allow_rebuilt_native=True)
        self.assertEqual(digest(state),before)


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class NativeCandidate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        _,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def test_latest_four_archives_restore_only(self):
        for seed,mode in ARCHIVES:
            with self.subTest(seed=seed,mode=mode):
                old,q,report=restore_pair(self.native,seed,mode,max_infosets=40000,
                    row_budget_bytes=256*1024**2,allow_rebuilt_native=True)
                self.assertEqual(digest(payload(old.state())),digest(payload(q.state())))
                self.assertTrue(report['R_A_RNG_and_all_other_state_exact'])
                self.assertEqual(report['learning_updates'],0)
                self.assertFalse(report['nextstep_verified'])
                self.assertFalse(report['formal_pass'])
    def test_fresh_nine_seat_step_and_failed_batch_rollback(self):
        from gto.native.training import NativeGame
        from gto.qualification.integrated_solver import Multiplayer
        from gto.qualification.stream_multiplayer import Stratified
        from gto.qualification.compact_nine import candidate_class
        game=NativeGame([4]*9)
        args=dict(seed=12020261211,decks=[list(range(52))],weights=[1.],chance_batch=1,
                  average_mode='lazy',max_nodes=100000,max_seconds=30,max_infosets=20000)
        for mode,base in [('iid',Multiplayer),('stratified',Stratified)]:
            with self.subTest(mode=mode):
                old=base(self.native,game,**args);cls=candidate_class(mode)
                q=cls(self.native,game,**args,row_budget_bytes=64*1024**2)
                old.step();q.step()
                self.assertGreater(len(q.actions),0)
                self.assertEqual(digest(payload(old.state())),digest(payload(q.state())))
                r=cls(self.native,game,**args,row_budget_bytes=64*1024**2)
                r.restore(q.state());q.step();r.step();old.step()
                self.assertEqual(q.state(),r.state())
                self.assertEqual(digest(payload(old.state())),digest(payload(q.state())))
                blocked=cls(self.native,game,**args,row_budget_bytes=1)
                before=blocked.state()
                with self.assertRaisesRegex(ValueError,'row byte budget'):blocked.step()
                self.assertEqual(blocked.state(),before)


class TransientRollback(unittest.TestCase):
    def test_failed_parent_batch_preserves_transient_state(self):
        from gto.qualification.compact_nine import CompactLazyMixin
        class Parent:
            def step(self):
                self.batch = ['new chance batch']
                raise ValueError('compact row byte budget; incompletebatch')
        class Fixture(CompactLazyMixin, Parent):
            pass
        q=object.__new__(Fixture)
        q.batch=['previous chance batch'];before=q.batch
        q._compact_step=False;q.row_budget_bytes=1;q.max_infosets=20000
        q.identity={'compact_candidate':{'row_budget_bytes':1,'max_infosets':20000}}
        with self.assertRaisesRegex(ValueError,'row byte budget'):q.step()
        self.assertIs(q.batch,before)
        self.assertFalse(q._compact_step)
