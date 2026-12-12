import os,itertools,unittest
from types import SimpleNamespace
import numpy as np
from fractions import Fraction as F
from gto.qualification import river_frontier as r
from gto.qualification.interval_br import enclose


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native build required')
class CompleteRiverOracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        cls.rules,cls.native=load(os.environ['QUALIFICATION_BUILD'])

    def test_all_native_actions_private_removal_and_interval_path_oracle(self):
        for stacks in [(100,100),(100,101)]:
            game=r.River(self.rules,self.native,[0,5,10,15,20],pool=[24,29,34,39,44,49],stacks=stacks)
            counts={k:[[1+(h%3),4-(1+h%3)] if len(n['children'])==2 else [1]*len(n['children']) for h in range(game.H)] for k,n in enumerate(game.nodes) if n['actor']>=0}
            # Every row uses the SAME Q, including native fold/check/jam3-way rows.
            Q=8
            for k,rows in counts.items():
                for h,row in enumerate(rows):rows[h]=r.quantize(row,Q)
            worlds=[(h,g) for h,a in enumerate(game.hands) for g,b in enumerate(game.hands) if not set(a)&set(b)]
            self.assertEqual(len(worlds),90);nodes=[];pi={}
            from gto.native.training import NativeGame
            from gto.qualification.range_continuation import history_action
            # Independent C++ State, every terminal/private pair and all public
            # legal branches; includes unequal stacks and native short all-ins.
            for node in game.nodes:
                for h,g in (worlds if node['actor']<0 else worlds[:1]):
                    cards=list(game.hands[h])+list(game.hands[g])+game.board
                    cards += [c for c in range(52) if c not in cards]
                    native=self.native.NativeState(NativeGame(list(stacks)))
                    for c in cards[:4]:native.apply_action(c)
                    for entry in node['state'].history:
                        while native.is_chance_node() and not native.is_terminal():native.apply_action(cards[4+len(native.audit()['board'])])
                        native.apply_action(history_action(entry))
                    while native.is_chance_node() and not native.is_terminal():native.apply_action(cards[4+len(native.audit()['board'])])
                    if node['actor']<0:
                        for owner in (0,1):
                            own,opp=(h,g) if owner==0 else (g,h);at=0 if game.rank[own]<game.rank[opp] else 2 if game.rank[own]>game.rank[opp] else 1
                            self.assertEqual(native.returns()[owner]/2,float(node['payoff'][owner][at]))
                    else:self.assertEqual(native.legal_actions(),node['actions'])
            for k,n in enumerate(game.nodes):
                if n['actor']<0:
                    utility=np.array([[float(n['payoff'][p][(0 if game.rank[w[p]]<game.rank[w[1-p]] else 2 if game.rank[w[p]]>game.rank[w[1-p]] else 1)]) for p in (0,1)] for w in worlds])
                    nodes.append(dict(actor=-1,children=[],utility=utility))
                else:
                    p=n['actor'];keys=[(k,game.hands[w[p]]) for w in worlds]
                    for w,key in zip(worlds,keys):pi[key]=np.array(counts[k][w[p]])/Q
                    nodes.append(dict(actor=p,children=n['children'],keys=keys))
            q=SimpleNamespace(N=2,W=len(worlds),weights=[1/len(worlds)]*len(worlds),nodes=nodes)
            for owner in (0,1):
                exact=enclose(q,pi,owner)
                result=game.bound(counts,[[1]*game.H]*2,Q,owner)
                for key in ('BR_interval','EV_interval','gain_interval'):
                    np.testing.assert_allclose(exact[key],result[key],rtol=0,atol=2e-12)
                widths=[]
                for cut in [game.nodes[0]['children'],[],]:
                    upper=game.bound(counts,[[1]*game.H]*2,Q,owner,cut)
                    self.assertLessEqual(upper['BR_interval'][0],result['BR_interval'][0]+1e-12)
                    self.assertGreaterEqual(upper['BR_interval'][1],result['BR_interval'][1]-1e-12)
                    widths.append(upper['BR_interval'][1]-upper['BR_interval'][0])
                self.assertLessEqual(widths[1],widths[0]+1e-12)
                self.assertIsNone(result['full_root_native_BR_upper'])

    def test_prefix_policy_only_observes_own_hole_public_board_and_actions(self):
        game=r.River(self.rules,self.native,[0,5,10,15,20],pool=[24,29,34,39,44,49])
        class P:
            def row(self,o,average=False):
                selftest.assertEqual(len(o.own),2)
                selftest.assertEqual(len(o.board),0 if o.round==0 else o.round+2)
                return [1.]*len(o.actions)
        selftest=self;tables,ranges,Q=game.policy(P(),256)
        self.assertGreater(game.mass(ranges),0)
        for owner in (0,1):self.assertEqual(game.bound(tables,ranges,Q,owner)['arithmetic_error_upper'],0)
        with self.assertRaisesRegex(ValueError,'zero conditional range'):game.policy(P(),8)

    def test_outward_probability_and_original_policy_transfer(self):
        from gto.qualification.native_mccfr import betting
        from gto.qualification.policy import act
        from gto.qualification.public_response import observe
        from gto.qualification.range_continuation import history_action
        game=r.River(self.rules,self.native,[0,5,10,15,20],pool=[24,29,34,39,44,49])
        class P:
            def row(self,o,average=False):return [1.+.1*((o.own[0]+2*o.own[1]+a+len(o.history))%7) for a in o.actions]
        p=P();counts,ranges,Q=game.policy(p,256);transfer=game.transfer(ranges)
        exact_prior=[[F(1)]*game.H for _ in (0,1)];b=betting(self.rules)
        for entry in game.root.history:
            action=history_action(entry)
            for h,own in enumerate(game.hands):
                o=observe(b,own,game.board[:0 if b.round==0 else b.round+2]);raw=p.row(o);v=[F.from_float(x) for x in raw];exact_prior[b.actor][h]*=v[o.actions.index(action)]/sum(v)
                for (lo,hi),x in zip(r.probabilities(raw),v):self.assertLessEqual(F.from_float(lo),x/sum(v));self.assertGreaterEqual(F.from_float(hi),x/sum(v))
            act(b,action)
        worlds=[(h,g) for h,a in enumerate(game.hands) for g,b in enumerate(game.hands) if not set(a)&set(b)]
        weights=[exact_prior[0][h]*exact_prior[1][g] for h,g in worlds];z=sum(weights);weights=[x/z for x in weights]
        qweights=[F(ranges[0][h]*ranges[1][g],game.mass(ranges)) for h,g in worlds]
        trueTV=sum(abs(a-b) for a,b in zip(weights,qweights))/2
        self.assertLessEqual(float(trueTV),transfer['conditional_private_TV_upper'])
        nodes=[];pi={}
        for k,n in enumerate(game.nodes):
            if n['actor']<0:
                nodes.append(dict(actor=-1,children=[],utility=np.array([[float(n['payoff'][owner][0 if game.rank[w[owner]]<game.rank[w[1-owner]] else 2 if game.rank[w[owner]]>game.rank[w[1-owner]] else 1]) for owner in (0,1)] for w in worlds])))
            else:
                keys=[(k,game.hands[w[n['actor']]]) for w in worlds]
                for w,key in zip(worlds,keys):
                    row=np.array(p.row(observe(n['state'],game.hands[w[n['actor']]],game.board)));pi[key]=row/row.sum()
                nodes.append(dict(actor=n['actor'],children=n['children'],keys=keys))
        q=SimpleNamespace(N=2,W=len(worlds),weights=[float(x) for x in weights],nodes=nodes)
        for owner in (0,1):
            oracle=enclose(q,pi,owner);quantized=game.bound(counts,ranges,Q,owner)
            self.assertLessEqual(oracle['BR_interval'][1],quantized['BR_interval'][1]+transfer['original_BR_transfer_error_upper'][owner]+1e-11)
