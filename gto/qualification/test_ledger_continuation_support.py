import itertools,os,unittest
from gto.qualification.build import load
from gto.qualification.ledger_continuation_support import checkdown_support
from fractions import Fraction
@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'reference native build required')
class Ledger(unittest.TestCase):
 @classmethod
 def setUpClass(cls):cls.rules,cls.native=load(os.environ['QUALIFICATION_BUILD'])
 def make(self):
  from pokerid_rules import Betting,Rules
  return Betting([100,80,60],Rules(bb=2,ante_order='ante_first',stack_basis='before_ante',dead_eligibility='all_live',rake_rate=Fraction(1,10),rake_cap=10,no_flop_no_drop=True,cap_scope='whole_hand',rounding='floor',rake_ante=True,bba=2))
 def audit(self,b):return {k:([-1 if v is None else v for v in b.seen] if k=='seen' else getattr(b,k)) for k in ('live','dead','remaining','street','folded','round','n','actor','done','price','last_full','initial','seen','history')}
 def test_sidepot_refund_rake_extreme_rank_support_encloses_all_ties(self):
  b=self.make();b.live=[10,6,2];b.dead=[0,2,0];b.remaining=[90,72,58];b.street=[0]*3;b.price=0;b.round=3;b.actor=None
  for folded in ([False]*3,[False,True,False]):
   b.folded=folded
   for hero in range(3):
    r=checkdown_support(b,self.audit(b),hero,policy_digest='a'*64,future_action_support=(1,),game=self.game())
    import copy
    t=copy.deepcopy(b);t.next_round()
    values=[t.settle(list(ranks),True)['net'][hero] for ranks in itertools.product(range(3),repeat=3)]
    self.assertEqual(r['interval_chips'],[min(values),max(values)])
    self.assertLess(r['ledger_width_chips'],sum(b.initial));self.assertIsNone(r['full_native_BR_upper'])
 def test_outstanding_call_and_unproved_support_rejected(self):
  b=self.make()
  with self.assertRaises(ValueError):checkdown_support(b,self.audit(b),0,policy_digest='a'*64,future_action_support=(1,),game=self.game())
  with self.assertRaises(ValueError):checkdown_support(b,self.audit(b),0,policy_digest='a'*64,future_action_support=(0,1),game=self.game())

 def game(self):
  from gto.native.training import NativeGame
  return NativeGame([100,80,60],bba=2,rake_num=1,rake_den=10,rake_cap=10)
 def test_real_native_checkdown_ledger_and_price_actor_mismatch(self):
  b=self.make();g=self.game();s=self.native.NativeState(g)
  for c in range(6):s.apply_action(c)
  while b.round==0:
   if b.actor is None:
    b.next_round()
    while s.is_chance_node():s.apply_action(6+len(s.audit()['board']))
    break
   b.act(1);s.apply_action(1)
  a=s.audit()
  result=checkdown_support(b,a,0,policy_digest='a'*64,future_action_support=(1,),game=g)
  type(self).native_example=result
  self.assertLess(result['ledger_width_chips'],sum(b.initial))
  for key in ('price','actor'):
   broken=dict(a);broken[key]=(a[key] or 0)+1
   with self.assertRaises(ValueError):checkdown_support(b,broken,0,policy_digest='a'*64,future_action_support=(1,),game=g)
