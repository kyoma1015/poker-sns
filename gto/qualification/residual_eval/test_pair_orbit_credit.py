"""Independent synthetic native full-private-orbit tests; no frozen asset access."""
import copy
import ctypes as C
import itertools
import os
import random
import subprocess
import tempfile
import unittest
from fractions import Fraction as F
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from gto.qualification.build import load
from . import pair_orbit_credit as b, residual_rollout as old, estimator_plan as e
from . import live,raise_plan,residual_pipeline

class PairOrbitCredit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _,cls.native=load(os.environ.get('QUALIFICATION_BUILD','/tmp/native-qualification'))
        cls.temp=tempfile.TemporaryDirectory(prefix='pair-orbit-fixture-')
        cls.addClassCleanup(cls.temp.cleanup)
        cls.path=Path(cls.temp.name)/'precision.so'
        subprocess.run(['c++','-O2','-std=c++20','-fno-fast-math','-ffp-contract=off','-shared','-fPIC',str(b.SOURCE),'-o',str(cls.path)],check=True)
        cls.lib=C.CDLL(str(cls.path))

    def pins(self):
        return patch.multiple(b,ACTIVE_SHA=b.batch.sha(self.path),NATIVE_SHA=b.batch.sha(self.native.__file__),MAX_ORBITS=1)

    def fixture(self,hero=0):
        from .test_board_complement import BoardComplement
        f=BoardComplement();f.native=self.native
        game,p,q=f.fixture(hero)
        p.base=SimpleNamespace(base=SimpleNamespace(q=SimpleNamespace(lib=self.lib)))
        return game,p,q

    def test_canonical_matches_independent_24_permutation_oracle(self):
        rng=random.Random(607);perms=tuple(itertools.permutations(range(4)))
        pairs=[tuple(rng.sample(range(52),4)) for _ in range(1000)]
        pairs.extend(((48,49,50,51),(48,44,49,45),(48,45,49,46),(0,1,4,5)))
        for private in pairs:
            h,o=tuple(sorted(private[:2])),tuple(sorted(private[2:]))
            def transform(p):return tuple(sorted(4*(c//4)+p[c%4] for c in h)+sorted(4*(c//4)+p[c%4] for c in o))
            want=min(transform(p) for p in perms)
            self.assertEqual(b.canonical(h,o),want)

    def test_fast_kernel_flop_exact_counts_against_native_rank_and_full_population(self):
        rng=random.Random(608)
        with self.pins():
            k=b.EquityKernel(self.native,self.path)
            for private,flop in [((48,49,44,45),(0,5,10)),((0,5,2,7),(48,49,50)),(tuple(rng.sample(range(52),7)[:4]),())]:
                if not flop:
                    counts=k.counts(private)
                    self.assertEqual(sum(counts),b.BOARD_COUNT)
                    self.assertEqual(k.counts(private[2:]+private[:2]),counts[::-1])
                    continue
                expected=[0,0,0]
                for tail in itertools.combinations([c for c in range(52) if c not in private+flop],2):
                    a,c=(tuple(self.native.rank7(list(private[2*i:2*i+2]+flop+tail))) for i in (0,1))
                    expected[0 if a>c else 1 if a==c else 2]+=1
                self.assertEqual(tuple(expected),k.counts(private,flop))
        with patch.object(b,'ACTIVE_SHA','0'*64):
            with self.assertRaisesRegex(ValueError,'pinned active'):b.EquityKernel(self.native,self.path)

    def test_exact_high_mass_transfer_preserves_arbitrary_weights_and_complement(self):
        for hero in (0,1):
            game,p,q=self.fixture(hero)
            with self.pins():
                credit=b.capture(self.native,game,p,q,verify=lambda:True)
                meta,selected,leaves,m,v=credit;self.assertEqual(len(selected),1)
                k=b.bind(self.native,p);leaf=q.leaves[0];mass=ev=F(0)
                for h,w in leaf.own.items():
                    for o,ow in zip(q.pairs,leaf.opponent):
                        if set(h)&set(o) or b.canonical(h,o) not in selected:continue
                        win,tie,loss=k.counts(h+o)
                        mass+=w*ow;ev+=50*w*ow*F(win-loss,b.BOARD_COUNT)
                self.assertEqual((m['X'],v['X']),(mass,ev))
                self.assertGreater(mass/q.den['X'],F(1,5))
                prepared=b.PreparedPairCredit(self.native,game,p,q,'X',expected_digest=p.policy_digest,
                    verify_unchanged=lambda:True,conditioned={},max_runouts=44,pair_credit=credit)
                self.assertEqual(prepared.mixture.residual,q.den['X']-mass)
                self.assertEqual(prepared.mixture.terminal,ev)
                rng=random.Random(609);budget=old.Budget(seconds=5,max_paths=32)
                for _ in range(32):
                    world=prepared._sample_world(rng,budget)
                    own=tuple(sorted(world.deck[2*hero:2*hero+2]));op=tuple(sorted(world.deck[2*(1-hero):2*(1-hero)+2]))
                    self.assertNotIn(b.canonical(own,op),selected)
                fold=dict(provider_rows=0,extracted_leaves=0,original_unresolved_leaves=1,formal_pass=False,
                          rows={'X':dict(resolved_before='0',resolved_after='0',terminal_before='0',terminal_after='0'),'Z':None})
                cells={'X':dict(status='RESIDUAL_STATISTICAL_INTERVAL',reach_mass=b.wire.text(q.den['X']),
                        residual_mass=b.wire.text(1-mass/q.den['X']),terminal_contribution=b.wire.text(ev/q.den['X'])),
                        'Z':dict(status='ZERO_ACTUAL_REACH')}
                self.assertTrue(b.verify_aggregate(meta,fold,cells,1,b.wire.parse))
                bad=copy.deepcopy(cells);bad['X']['residual_mass']='1'
                with self.assertRaises(ValueError):b.verify_aggregate(meta,fold,bad,1,b.wire.parse)
                bad=copy.deepcopy(meta);bad['covered_orbits']=0
                with self.assertRaises(ValueError):b.checked(bad)

    def test_mixed_leaf_keeps_non_allin_mass_and_complete_coverage_is_exact(self):
        game,p,q=self.fixture()
        leaf=q.leaves[0]
        with self.pins(),patch.object(b,'MAX_ORBITS',64):
            full=b.capture(self.native,game,p,q,verify=lambda:True)
            self.assertEqual(full[0]['covered_orbits'],full[0]['eligible_orbits'])
            self.assertEqual(full[3],q.den)
            sampler=b.PreparedPairCredit(self.native,game,p,q,'X',expected_digest=p.policy_digest,
                verify_unchanged=lambda:True,conditioned={},max_runouts=44,pair_credit=full)
            self.assertEqual(sampler.mixture.residual,0)
            from gto.qualification.nonterminal_ev import Leaf
            q.leaves=[leaf,Leaf(7,(8,1),leaf.own,leaf.opponent,'postflop_continuation')]
            q.den={k:2*v for k,v in q.den.items()}
            mixed=b.capture(self.native,game,p,q,verify=lambda:True)
            self.assertEqual(mixed[3]['X'],q.den['X']/2)
            sampler=b.PreparedPairCredit(self.native,game,p,q,'X',expected_digest=p.policy_digest,
                verify_unchanged=lambda:True,conditioned={},max_runouts=44,pair_credit=mixed)
            rng=random.Random(610);budget=old.Budget(seconds=5,max_paths=32)
            for _ in range(32):self.assertEqual(sampler._sample_world(rng,budget).leaf,7)

    def test_live_child_uses_private_orbit_credit_not_board_credit(self):
        game,p,q=self.fixture()
        unit=dict(seed=17120101,context='vs_3bet10p5',prefix=[8,23],action=38,labels=['X','Z'],target='actual',policy_digest=p.policy_digest)
        ctx=SimpleNamespace(actions=(0,1,38,100),decompose=lambda *a,**k:(q,{}))
        actual=residual_pipeline.evaluate
        def short(prepared,**kwargs):
            self.assertIsInstance(prepared,b.PreparedPairCredit)
            kwargs.update(looks=(2,4),time_stop=False)
            return actual(prepared,**kwargs)
        plan=e.PAIR_ORBIT
        with self.pins(),patch.object(live.prefix_shared_transport,'PrefixContext',return_value=ctx),patch.object(residual_pipeline,'evaluate',side_effect=short):
            ident=live.identity(self.native,game,p)
            options=dict(plan_name=plan,frontier_budgets=raise_plan.budget_manifest(plan),looks=list(e.DEEP_LOOKS),
                looks_by_context=e.look_manifest(plan),pair_policy=b.manifest(),plan_SHA='2'*64,unit_seconds=28,
                max_RSS_bytes=live.MAX_AS,estimator=e.FRONTIER_RB,family_delta=F(1,1000),family_cells=24,
                half_width_goal=F(1,20),method='empirical_bernstein')
            r=live.one(self.native,game,p,unit,lambda:True,ident,options)
        self.assertEqual(r['status'],'COMPLETED')
        self.assertNotIn('board_complement',r);self.assertEqual(r['pair_orbit']['covered_orbits'],1)
        self.assertLess(F(r['cells']['X']['residual_mass']),F(4,5))
        self.assertEqual(r['cells']['X']['report']['samples'],4)
        self.assertEqual(r['flop_runout_counts']['X'],4)

    def mirrored_fixture(self,hero=0):
        from gto.qualification import nonterminal_ev as n
        game,p,q=self.fixture(hero);leaf=q.leaves[0]
        a,k,l=(48,49),(44,45),(0,1)
        q.groups={'A':[a],'K':[k],'Z':[(10,11)]}
        q.pairs=(a,k,l);own={a:F(2,3),k:F(5,7)}
        op=(F(7,3),F(11,5),F(1,10**6))
        q.leaves=[n.Leaf(leaf.ident,leaf.prefix,own,op,leaf.kind,leaf.coefficients)]
        q.den=n.weighted_mass(q.groups,q.pairs,op,own)
        q.terminal={h:F(0) for h in q.groups};q.terminal_mass=q.terminal.copy()
        return game,p,q

    def test_one_native_board_population_credits_both_orientations(self):
        for hero in (0,1):
            game,p,q=self.mirrored_fixture(hero)
            with self.pins():
                prior=b.capture(self.native,game,p,q,verify=lambda:True)
                credit=b.capture(self.native,game,p,q,verify=lambda:True,direct=True)
                meta,selected,allin,m,v=credit
                self.assertEqual(meta['kernel_evaluations'],1)
                self.assertEqual(meta['covered_orbits'],2)
                self.assertEqual(prior[0]['covered_orbits'],1)
                self.assertEqual(sum(bool(x) for x in prior[3].values()),1)
                self.assertEqual(sum(bool(x) for x in m.values()),2)
                k=b.bind(self.native,p);leaf=q.leaves[0]
                for label in ('A','K'):
                    h=q.groups[label][0];o=q.groups['K' if label=='A' else 'A'][0]
                    win,tie,loss=k.counts(h+o)
                    w=leaf.own[h]*leaf.opponent[q.pairs.index(o)]
                    self.assertEqual(m[label],w)
                    self.assertEqual(v[label],50*w*F(win-loss,b.BOARD_COUNT))
                    self.assertGreater(w/q.den[label],F(999999,1000000))
                    prepared=b.PreparedDirectPairCredit(self.native,game,p,q,label,
                        expected_digest=p.policy_digest,verify_unchanged=lambda:True,
                        conditioned={},max_runouts=44,pair_credit=credit)
                    self.assertEqual(prepared.mixture.residual,q.den[label]-w)
                    class CountingRandom(random.Random):
                        shuffles=0
                        def sample(self,*args,**kwargs):
                            self.shuffles+=1;return super().sample(*args,**kwargs)
                    rng=CountingRandom(123);budget=old.Budget(seconds=5,max_paths=32)
                    for _ in range(32):
                        world=prepared._sample_world(rng,budget)
                        self.assertEqual(tuple(sorted(world.deck[2*(1-hero):2*(1-hero)+2])),(0,1))
                    self.assertEqual(rng.shuffles,32)
                bad=copy.deepcopy(meta);bad['kernel_evaluations']=0
                with self.assertRaises(ValueError):b.checked(bad,direct=True)
                with self.assertRaises(ValueError):b.checked(meta)
                with self.assertRaises(ValueError):b.checked(prior[0],direct=True)

    def test_direct_complement_exact_marginals_collision_mixed_leaves_guard(self):
        from .pair_complement import DirectComplement,DirectRow
        from .residual_mixture import ResidualMixture
        from gto.qualification import nonterminal_ev as n
        game,p,q=self.fixture()
        leaf=q.leaves[0]
        q.leaves.append(n.Leaf(7,(8,1),leaf.own,leaf.opponent,'postflop_continuation'))
        q.den={h:2*w for h,w in q.den.items()}
        original=ResidualMixture(q,'X',expected_digest=p.policy_digest,bounded_collision=True)
        h=(48,49);o=(50,51);selected={b.canonical(h,o)}
        wanted={};excluded=F(0)
        for l in q.leaves:
            for h,w in l.own.items():
                for o,v in zip(q.pairs,l.opponent):
                    if set(h)&set(o):continue
                    if l.ident==leaf.ident and b.canonical(h,o) in selected:excluded+=w*v;continue
                    wanted[(l.ident,h,o)]=w*v
        direct=DirectComplement(original,selected,{leaf.ident},excluded,canonical=b.canonical)
        truth=sum(wanted.values(),F(0));self.assertEqual(direct.residual,truth)
        for ident,m in direct.marginals.items():
            for h,w in m.items():
                self.assertEqual(w,sum((x for (i,a,_),x in wanted.items() if (i,a)==(ident,h)),F(0)))
                if not w:continue
                ex=direct.excluded.get(h,()) if ident==leaf.ident else ()
                row=DirectRow(original._op_cdfs[ident],h,ex,lambda:None)
                previous=0
                for o,c in zip(row.items,row.cdf):
                    self.assertEqual(F(c-previous,row.total),wanted[ident,h,o]/w)
                    previous=c
        rng=random.Random(77)
        for _ in range(300):
            i,h,o,_=direct.draw(rng);self.assertIn((i,h,o),wanted)
        with self.assertRaisesRegex(ValueError,'partition'):
            DirectComplement(original,selected,{leaf.ident},excluded/2,canonical=b.canonical)
        with self.assertRaises(TimeoutError):
            DirectComplement(original,selected,{leaf.ident},excluded,canonical=b.canonical,check=lambda:False)
        with self.assertRaises(TimeoutError):direct.draw(rng,lambda:False)

    def test_direct_native_child_uses_new_kernel_count_and_exact_complement(self):
        game,p,q=self.mirrored_fixture()
        unit=dict(seed=17120101,context='vs_3bet10p5',prefix=[8,23],action=38,labels=['A','K','Z'],target='actual',policy_digest=p.policy_digest)
        ctx=SimpleNamespace(actions=(0,1,38,100),decompose=lambda *a,**k:(q,{}))
        actual=residual_pipeline.evaluate
        def short(prepared,**kwargs):
            self.assertIsInstance(prepared,b.PreparedDirectPairCredit)
            kwargs.update(looks=(2,4),time_stop=False,half_width_goal=F(1,10**12))
            return actual(prepared,**kwargs)
        plan=e.PAIR_DIRECT
        with self.pins(),patch.object(live.prefix_shared_transport,'PrefixContext',return_value=ctx),patch.object(residual_pipeline,'evaluate',side_effect=short):
            ident=live.identity(self.native,game,p)
            options=dict(plan_name=plan,frontier_budgets=raise_plan.budget_manifest(plan),looks=list(e.DEEP_LOOKS),
                looks_by_context=e.look_manifest(plan),pair_policy=b.manifest(True),plan_SHA='2'*64,unit_seconds=28,
                max_RSS_bytes=live.MAX_AS,estimator=e.FRONTIER_RB,family_delta=F(1,1000),family_cells=24,
                half_width_goal=F(1,20),method='empirical_bernstein')
            r=live.one(self.native,game,p,unit,lambda:True,ident,options)
        self.assertEqual(r['status'],'COMPLETED')
        self.assertEqual(r['pair_orbit']['kernel_evaluations'],1)
        self.assertEqual(r['pair_orbit']['covered_orbits'],2)
        for label in ('A','K'):
            self.assertLess(F(r['cells'][label]['residual_mass']),F(1,10**6))
            self.assertEqual(r['cells'][label]['report']['samples'],4)
            self.assertEqual(r['flop_runout_counts'][label],4)

    def test_population_native_capture_matches_exact_complete_mass(self):
        game,p,q=self.mirrored_fixture()
        with self.pins(),patch.object(b,'POPULATION_KERNELS',64):
            direct=b.capture(self.native,game,p,q,verify=lambda:True,direct=True,population=True)
            meta,selected,allin,m,v=direct
            self.assertEqual(meta['covered_orbits'],meta['eligible_orbits'])
            self.assertEqual(meta['population_witnesses'],4)
            self.assertEqual(m,q.den)
            self.assertEqual(len(meta['population_binary_SHA']),64)
            slow=b.bind(self.native,p);leaf=q.leaves[0]
            for label in q.groups:
                want=F(0)
                for h in q.groups[label]:
                    for o,ow in zip(q.pairs,leaf.opponent):
                        w=leaf.own.get(h,F(0))*ow
                        if not w or set(h)&set(o):continue
                        win,tie,loss=slow.counts(h+o)
                        want+=50*w*F(win-loss,b.BOARD_COUNT)
                self.assertEqual(v[label],want)
            prepared=b.PreparedDirectPairCredit(self.native,game,p,q,'A',expected_digest=p.policy_digest,
                verify_unchanged=lambda:True,conditioned={},max_runouts=44,pair_credit=direct,population=True)
            self.assertEqual(prepared.mixture.residual,0)
            with self.assertRaises(ValueError):b.checked(meta,direct=True)

    def test_population_zero_eligible_does_not_compile_or_credit(self):
        from gto.qualification.nonterminal_ev import Leaf
        game,p,q=self.fixture()
        leaf=q.leaves[0]
        q.leaves=[Leaf(leaf.ident,(8,1),leaf.own,leaf.opponent,'postflop_continuation')]
        with self.pins(),patch.object(b.rank_population,'Kernel',side_effect=AssertionError('empty population compiled')):
            credit=b.capture(self.native,game,p,q,verify=lambda:True,direct=True,population=True)
            meta,selected,allin,m,v=credit
            self.assertEqual((meta['population_witnesses'],meta['population_binary_SHA']),(0,None))
            self.assertEqual(meta['eligible_orbits'],0)
            self.assertFalse(selected or allin or any(m.values()) or any(v.values()))
            sampler=b.PreparedDirectPairCredit(self.native,game,p,q,'X',expected_digest=p.policy_digest,
                verify_unchanged=lambda:True,conditioned={},max_runouts=44,pair_credit=credit,population=True)
            self.assertEqual(sampler.mixture.residual,q.den['X'])

    def test_population_child_all_three_contexts_use_exact_transfer(self):
        plan=e.PAIR_POPULATION
        game,p,q=self.mirrored_fixture()
        with self.pins(),patch.object(b,'POPULATION_KERNELS',64):
            for context,prefix,action in raise_plan.CONTEXTS:
                unit=dict(seed=17120101,context=context,prefix=list(prefix),action=action,
                          labels=['A','K','Z'],target='actual',policy_digest=p.policy_digest)
                ctx=SimpleNamespace(actions=(0,1,action,100),decompose=lambda *a,**k:(q,{}))
                with patch.object(live.prefix_shared_transport,'PrefixContext',return_value=ctx):
                    ident=live.identity(self.native,game,p)
                    options=dict(plan_name=plan,frontier_budgets=raise_plan.budget_manifest(plan),
                        looks=list(e.DEEP_LOOKS),looks_by_context=e.look_manifest(plan),
                        pair_policy=b.manifest(True,True),plan_SHA='3'*64,unit_seconds=28,
                        max_RSS_bytes=live.MAX_AS,estimator=e.FRONTIER_RB,family_delta=F(1,1000),
                        family_cells=24,half_width_goal=F(1,20),method='empirical_bernstein')
                    result=live.one(self.native,game,p,unit,lambda:True,ident,options)
                self.assertEqual(result['pair_orbit']['population_witnesses'],4)
                self.assertEqual(result['pair_orbit']['covered_orbits'],result['pair_orbit']['eligible_orbits'])
                for h in ('A','K'):
                    self.assertEqual(result['cells'][h]['status'],'EXACT_TERMINAL_SUM')
                    self.assertEqual(result['cells'][h]['report']['samples'],0)
                self.assertEqual(result['cells']['Z']['status'],'ZERO_ACTUAL_REACH')


    def test_street_credit_child_routes_all_contexts_without_global_mass_promotion(self):
        self._street_credit_child_routes(e.PAIR_STREET)

    def test_live_frontier_child_routes_all_contexts_without_global_mass_promotion(self):
        self._street_credit_child_routes(e.PAIR_REUSE)

    def test_river_credit_child_routes_without_global_mass_promotion(self):
        self._street_credit_child_routes(e.PAIR_RIVER)

    def test_rank_recovery_child_routes_original_fourbet_and_exact_two_context_view(self):
        self._street_credit_child_routes(e.PAIR_FAST_RIVER)

    def _street_credit_child_routes(self,plan):
        from gto.qualification.nonterminal_ev import Leaf
        from .test_street_terminal_credit import Policy
        from . import street_terminal_credit as credit
        game,_,q=self.fixture()
        p=Policy()
        if plan in (e.PAIR_RIVER,e.PAIR_FAST_RIVER):
            class River(Policy):
                policy_digest='synthetic-child-river'
                def row(self,o,average=False):
                    if o.round==3 and o.history[-1][0]==3 and o.price==0:
                        return [F(2,3) if a==1 else F(1,3) if a==4 else F(0) for a in o.actions]
                    if o.round==3 and o.price:
                        return [F(1,4) if a==0 else F(3,4) if a==1 else F(0) for a in o.actions]
                    return [F(int(a==1)) for a in o.actions]
            p=River()
        if plan==e.PAIR_FAST_RIVER:
            from gto.qualification import nut_completion
            p=nut_completion.Policy(p,game,native=self.native)
        q.digest=p.policy_digest
        leaf=q.leaves[0];q.leaves=[Leaf(0,(8,23,38,1),leaf.own,leaf.opponent,'postflop_continuation')]
        def shorten(prepared,**kwargs):
            self.assertIsInstance(prepared,b.PreparedDirectPairCredit)
            if plan==e.PAIR_FAST_RIVER:
                if context in live.river_rank_recovery.CONTEXTS:
                    self.assertIsInstance(prepared.policy,live.river_rank_recovery._View)
                    self.assertEqual(prepared.policy.policy_digest,p.policy_digest)
                else:
                    self.assertIs(prepared.policy,p)
                    self.assertIsInstance(prepared,b.PreparedRiverCredit)
            kwargs.update(looks=(4,8),time_stop=False)
            return original(prepared,**kwargs)
        original=residual_pipeline.evaluate
        with self.pins(),patch.object(residual_pipeline,'evaluate',side_effect=shorten):
            # Synthetic empty all-in population does not need a rank kernel;
            # live normally provides the pinned frozen kernel for runouts.
            # supply a usable fixture kernel rather than any protected asset.
            with patch.object(b,'bind',return_value=b.EquityKernel(self.native,self.path)):
                for context,prefix,action in raise_plan.CONTEXTS:
                    unit=dict(seed=17120101,context=context,prefix=list(prefix),action=action,labels=['X','Z'],target='actual',policy_digest=p.policy_digest)
                    def decompose(action_id,*,labels,**budget):
                        self.assertEqual(action_id,action)
                        self.assertEqual(tuple(labels),('X','Z'))
                        self.assertEqual(budget,raise_plan.budget_for(plan,unit))
                        return q,{}
                    ctx=SimpleNamespace(actions=(0,1,action,100),decompose=decompose)
                    with patch.object(live.prefix_shared_transport,'PrefixContext',return_value=ctx):
                        ident=live.identity(self.native,game,p)
                        options=dict(plan_name=plan,frontier_budgets=raise_plan.budget_manifest(plan),
                            looks=list(e.DEEP_LOOKS),looks_by_context=e.look_manifest(plan),pair_policy=b.manifest(True,True),
                            street_policy=live.street_manifest(plan),plan_SHA='4'*64,unit_seconds=20,max_RSS_bytes=live.MAX_AS,
                            estimator=e.FRONTIER_RB,family_delta=F(1,1000),family_cells=24,half_width_goal=F(1,20),method='empirical_bernstein')
                        if plan==e.PAIR_FAST_RIVER:options['river_rank_recovery']=live.river_rank_recovery.manifest()
                        result=live.one(self.native,game,p,unit,lambda:True,ident,options)
                    self.assertEqual(result['cells']['X']['residual_mass'],'1')
                    self.assertEqual(result['cells']['X']['terminal_contribution'],'0')
                    self.assertEqual(result['cells']['X']['report']['samples'],8)
                    if context==credit.CONTEXT:
                        self.assertEqual(result['street_stats']['X']['draws'],8)
                        self.assertGreater(result['street_stats']['X']['conditional_mass_grid_lower_sum'],0)
                    else:self.assertEqual(result['street_stats']['X'],credit.empty_stats())
                    self.assertTrue(live.street_check(plan,result['street_stats']['X'],8))
                    self.assertEqual(result['street_stats']['Z'],credit.empty_stats())
                    self.assertEqual(result['pair_orbit']['eligible_orbits'],0)
                    self.assertEqual(result['cells']['Z']['status'],'ZERO_ACTUAL_REACH')
