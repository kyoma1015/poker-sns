import copy,hashlib,os,unittest
from pathlib import Path
from gto.qualification import release_profile_identity as p,release_query_payload as q
from gto.qualification.build import load
from gto.native.training import NativeGame
from gto.hand169 import CLASSES
@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class Binding(unittest.TestCase):
 @classmethod
 def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
 def test_all_player_positions_and_profile_dimensions_bind_without_defaults(self):
  for n in range(2,10):
   game=NativeGame([12+2*i for i in range(n)],bba=2,rake_num=1,rake_den=20)
   for seat in range(n):
    b=p.bind(game,mode='ring',seat=seat,stage='rfi',prefix=[])
    self.assertEqual(b['query']['position'],q.positions(n)[seat]);self.assertFalse(b['formal_pass'])
   a=p.bind(game,mode='mtt',seat=0,stage='rfi',prefix=[])
   b=p.bind(game,mode='ring',seat=0,stage='rfi',prefix=[])
   self.assertNotEqual(a['profile_sha256'],b['profile_sha256'])
 def test_untrusted_claim_never_approves_and_trusted_spec_is_not_strategy(self):
  game=NativeGame([20,30,40]);args=dict(mode='mtt',seat=2,stage='rfi',prefix=[],approval_reference={'approved':True})
  b=p.bind(game,**args);self.assertEqual(b['spec_status'],'USER_CANDIDATE_UNAPPROVED')
  record=dict(profile_sha256=b['profile_sha256'],config_sha256=b['profile']['config_sha256'],mode='mtt',status='APPROVED_SPEC',approval_id='synthetic-trusted-test-only')
  a=p.bind(game,**args,trusted_resolver=lambda ref:record)
  self.assertEqual(a['spec_status'],'TRUSTED_SPEC_APPROVED');self.assertFalse(a['ordinary_registry_admission']);self.assertFalse(a['formal_pass'])
  record['mode']='ring'
  with self.assertRaises(ValueError):p.bind(game,**args,trusted_resolver=lambda ref:record)
 def test_existing_native169_preview_matches_exact_mode_actor_and_unequal_config(self):
  game=NativeGame([20,30,40]);s=self.native.NativeState(game)
  for c in range(6):s.apply_action(c)
  actions=s.legal_actions();actor=s.current_player()
  ident=dict(policy_digest='a'*64,source_sha256='b'*64,build_sha256=hashlib.sha256(Path(self.native.__file__).read_bytes()).hexdigest(),config_sha256=hashlib.sha256(game._public_config_json.encode()).hexdigest())
  payload=q.prepare(self.native,game,stage='rfi',prefix=[],mode='mtt',identity=ident,expected_identity=ident,frequencies={h:[int(a==1) for a in actions] for h in CLASSES},reach_mass={h:1 for h in CLASSES})
  b=p.bind(game,mode='mtt',seat=actor,stage='rfi',prefix=[])
  self.assertIsNotNone(p.connect_preview(b,payload,identity=ident))
  for wrong in (p.bind(game,mode='ring',seat=actor,stage='rfi',prefix=[]),p.bind(game,mode='mtt',seat=(actor+1)%3,stage='rfi',prefix=[]),p.bind(NativeGame([40,30,20]),mode='mtt',seat=actor,stage='rfi',prefix=[])):
   self.assertIsNone(p.connect_preview(wrong,payload,identity=ident))
  changed=copy.deepcopy(b);changed['formal_pass']=True;changed['binding_sha256']=q.digest({k:v for k,v in changed.items() if k!='binding_sha256'})
  self.assertIsNone(p.connect_preview(changed,payload,identity=ident))
if __name__=='__main__':unittest.main()
