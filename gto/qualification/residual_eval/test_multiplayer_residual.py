import hashlib,json,os,unittest
from fractions import Fraction
from gto.qualification.residual_eval.multiplayer_residual import JointDeck,NativeResidualAdapter
from gto.qualification.build import load
from gto.qualification.multiplayer_scope import OfflineProfile
from gto.native.training import NativeGame

def deck_with(prefix):return tuple(prefix+[c for c in range(52) if c not in prefix])
class SyntheticProvider:
    def __init__(self,mode):self.mode=mode;self.observations=[]
    def digest(self):return hashlib.sha256(('synthetic-all-seat:'+self.mode).encode()).hexdigest()
    def __call__(self,o):
        self.observations.append(o)
        if self.mode=='fold':a=0 if 0 in o.actions else 1
        elif self.mode=='call':a=1
        else:
            raises=[a for a in o.actions if a not in (0,1)];a=max(raises) if raises else 1
        return {a:1.}
    def profile(self,game):return OfflineProfile(game,self,players=game.num_players(),provider_digest=self.digest())

@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class SyntheticNResidual(unittest.TestCase):
    @classmethod
    def setUpClass(cls):_,cls.native=load(os.environ['QUALIFICATION_BUILD'])
    def make(self,game):
        a,b=SyntheticProvider('jam'),SyntheticProvider('fold')
        return NativeResidualAdapter(self.native,game,a.profile(game),b.profile(game),verify_target=a.digest,verify_control=b.digest),a,b
    def test_independent_three_seat_cashflow_sidepot_refund_ante_rake(self):
        # BB seat1 pays dead2, hence live20; live totals30/20/12.
        # Unmatched10 returns seat0. Main38, side16; floor5%*54 rake2
        # comes from main. Seat2AA wins36, seat1KK wins16, seat0QQ refund10.
        game=NativeGame([30,22,12],bba=2,rake_num=1,rake_den=20);q,_,_=self.make(game)
        deck=deck_with([40,41,44,45,48,49,0,5,10,15,20]);r=q.pair(deck,19)
        self.assertEqual(r['target_EV_bb'],(Fraction(-10),Fraction(-3),Fraction(12)))
        self.assertEqual(r['control_EV_bb'],(Fraction(-1,2),Fraction(1,2),Fraction(0)))
        self.assertEqual(r['target_rake_chips'],2);self.assertEqual(r['control_rake_chips'],0)
        self.assertEqual(r['target_refund_chips'],[10,0,0]);self.assertEqual(sum(r['residual_EV_bb']),-1)
        self.assertIsNone(r['full_native_BR_upper'])
    def test_finite_joint_exact_vector_identity_not_HU_product(self):
        q,_,_=self.make(NativeGame([30,22,12],bba=2,rake_num=1,rake_den=20))
        a=deck_with([40,41,44,45,48,49,0,5,10,15,20]);b=deck_with([48,49,44,45,40,41,0,5,10,15,20])
        worlds=(JointDeck(a,1,Fraction(1,3)),JointDeck(b,1,Fraction(2,3)))
        r=q.finite_joint(worlds)
        for t,c,d in zip(r['target_EV_bb'],r['control_EV_bb'],r['residual_EV_bb']):self.assertEqual(t,c+d)
        self.assertEqual(r['target_EV_bb'],(Fraction(22,3),Fraction(-25,3),Fraction(0)))
        self.assertIsNone(r['full52_chance_error_upper']);self.assertIsNone(r['conditional_action_EV'])
        with self.assertRaises(ValueError):q.finite_joint([dict(hero=[0,1],opponent=[2,3],weight=1)])
        with self.assertRaises(ValueError):q.finite_joint([JointDeck(a,1,Fraction(1,2))])
        with self.assertRaises(ValueError):JointDeck(list(a),1,Fraction(1))
        with self.assertRaises(ValueError):JointDeck(a,True,Fraction(1))
        with self.assertRaises(ValueError):JointDeck(a,1,.5)
    def test_six_nine_unequal_shortstacks_all_seat_information_and_native_limits(self):
        for n in (6,9):
            seen=set()
            # First vector permits every seat to act; second makes BB all-in
            # after ante+blind, so that seat legitimately has no policy query.
            for stacks in ([4*(p+1)+8 for p in range(n)],[2*(p+1) for p in range(n)]):
                game=NativeGame(stacks,bba=2,rake_num=1,rake_den=20)
                q,a,b=self.make(game);deck=tuple(range(52));r=q.pair(deck,31)
                self.assertEqual(len(r['residual_EV_bb']),n);seen|={o.actor for o in a.observations}
                for o in a.observations+b.observations:
                    self.assertEqual(o.own,tuple(sorted(deck[2*o.actor:2*o.actor+2])))
                    self.assertEqual(o.board,deck[2*n:2*n+(0,3,4,5)[o.round]])
                    self.assertFalse(set(vars(o))&{'holes','deck','world','future_board','opponent'})
                total=sum(game.stacks)
                for p,v in enumerate(r['target_EV_bb']):self.assertTrue(Fraction(-game.stacks[p],2)<=v<=Fraction(total-game.stacks[p],2))
            self.assertEqual(seen,set(range(n)))
            # All-street check/call keeps chips behind, so information checks
            # exercise actual flop/turn/river observations, not just preflop.
            game=NativeGame([20+2*p for p in range(n)],bba=2,rake_num=1,rake_den=20)
            passive=SyntheticProvider('call');control=SyntheticProvider('fold')
            q=NativeResidualAdapter(self.native,game,passive.profile(game),control.profile(game),verify_target=passive.digest,verify_control=control.digest)
            q.pair(tuple(range(52)),37)
            self.assertEqual({o.round for o in passive.observations},{0,1,2,3})
            for o in passive.observations:
                self.assertEqual(o.own,tuple(range(2*o.actor,2*o.actor+2)))
                self.assertEqual(o.board,tuple(range(2*n,2*n+(0,3,4,5)[o.round])))
                self.assertFalse(set(vars(o))&{'holes','deck','world','future_board','opponent'})
    def test_profiles_game_digest_card_removal_and_mutation_fail_closed(self):
        q,a,b=self.make(NativeGame([30,22,12]));a.mode='fold'
        with self.assertRaisesRegex(ValueError,'digest changed'):q.pair(tuple(range(52)),1)
        q,_,_=self.make(NativeGame([30,22,12]));bad=list(range(52));bad[1]=bad[0]
        with self.assertRaises(ValueError):q.pair(bad,1)
        with self.assertRaises(ValueError):NativeResidualAdapter(self.native,NativeGame([30]*6),q.target,q.control,verify_target=lambda:'x',verify_control=lambda:'x')
        for badstacks in ([1]*10,[1]):
            with self.assertRaises(ValueError):NativeGame(badstacks)
    def test_remaining_two_to_nine_counts_preserve_native_profile_contract(self):
        # Existing tests cover3/6/9. These additional synthetic fixtures fill
        # only2/4/5/7/8; fixture values are NOT formal stack/profile defaults.
        for n in (2,4,5,7,8):
            stacks=[12+2*p for p in range(n)]
            for ante,rake in ((0,0),(2,1)):
                game=NativeGame(stacks,bba=ante,rake_num=rake,rake_den=20)
                target=SyntheticProvider('call');control=SyntheticProvider('fold')
                q=NativeResidualAdapter(self.native,game,target.profile(game),control.profile(game),verify_target=target.digest,verify_control=control.digest)
                r=q.pair(tuple(range(52)),41)
                self.assertEqual(len(r['target_EV_bb']),n)
                self.assertEqual(sum(r['target_EV_bb']),Fraction(-r['target_rake_chips'],2))
                self.assertEqual(sum(r['residual_EV_bb']),Fraction(r['control_rake_chips']-r['target_rake_chips'],2))
                self.assertEqual({o.actor for o in target.observations},set(range(n)))
                self.assertEqual({o.round for o in target.observations},{0,1,2,3})
                for o in target.observations:
                    self.assertEqual(o.own,tuple(range(2*o.actor,2*o.actor+2)))
                    self.assertEqual(o.board,tuple(range(2*n,2*n+(0,3,4,5)[o.round])))
                # Same seat count does not authorize another unequal-stack
                # ordering: profile/game contract validation rejects transfer.
                wrong=NativeGame(list(reversed(stacks)),bba=ante,rake_num=rake,rake_den=20)
                with self.assertRaises(ValueError):
                    NativeResidualAdapter(self.native,wrong,q.target,q.control,verify_target=target.digest,verify_control=control.digest)
    def test_mutation_during_synthetic_replay_fails_postcheck(self):
        class Mutating(SyntheticProvider):
            def __call__(self,o):
                row=super().__call__(o);self.mode='fold';return row
        game=NativeGame([30,22,12]);a=Mutating('jam');b=SyntheticProvider('fold')
        q=NativeResidualAdapter(self.native,game,a.profile(game),b.profile(game),verify_target=a.digest,verify_control=b.digest)
        with self.assertRaisesRegex(ValueError,'digest changed'):q.pair(tuple(range(52)),3)
if __name__=='__main__':unittest.main()
