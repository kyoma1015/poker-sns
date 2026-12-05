import os,unittest
from types import SimpleNamespace
from gto.qualification import river_frontier as r,river_checkfold as safe


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class SafeRiver(unittest.TestCase):
    def test_complete_private_BR_improves_and_latent_check_branch_does_not_call(self):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        from gto.qualification.public_response import observe
        rules,native=load(os.environ['QUALIFICATION_BUILD']);game=r.River(rules,native,[0,5,10,15,20],pool=[24,29,34,39,44,49])
        base=SimpleNamespace(rules=rules,native=native,policy_digest='test-dyadic',row=lambda o,a=False:[.5,.25,.25] if len(o.actions)==3 else [.5,.5])
        policy=safe.Policy(base,NativeGame([100,100]));before,prior,Q=game.policy(base,1024,prior_mode='intervened');after,_,_=game.policy(policy,1024,prior_mode='intervened')
        old=sum(game.bound(before,prior,Q,p)['BR_interval'][1] for p in (0,1));new=sum(game.bound(after,prior,Q,p)['BR_interval'][1] for p in (0,1))
        self.assertLess(new,old-1)
        root=game.nodes[0]['state'];o=observe(root,game.hands[0],game.board);self.assertEqual(policy.row(o)[o.actions.index(0)],0.)
        # Always-free-fold baseline: after transformed check, all own private mass
        # is in safe mode, hence facing the opponent's jam the response is fold.
        foldbase=SimpleNamespace(rules=rules,policy_digest='always-fold',row=lambda o,a=False:[float(x==0) for x in o.actions]);p=safe.Policy(foldbase,NativeGame([100,100]))
        import copy
        from gto.qualification.policy import act
        b=copy.deepcopy(root);actor=b.actor;act(b,1);act(b,max(b.legal_actions()) if hasattr(b,'legal_actions') else max(__import__('gto.qualification.policy',fromlist=['legal']).legal(b)))
        self.assertEqual(b.actor,actor);obs=observe(b,game.hands[0],game.board);self.assertEqual(p.row(obs),[float(a==0) for a in obs.actions])
        self.assertIsNone(policy.certificate()['full_native_BR_upper'])
        with self.assertRaises(ValueError):safe.Policy(base,NativeGame([100]*3))
