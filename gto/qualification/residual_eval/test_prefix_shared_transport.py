import os,time,unittest
from fractions import Fraction as F
from gto.abstract import model
from gto.qualification import nonterminal_ev as n
from gto.qualification.nonterminal_cell_contract import aggregate_cells
from gto.qualification.residual_eval.prefix_shared_transport import PrefixContext,package
from gto.qualification.residual_eval.aggregate_frames import decode


def save_synthetic_result(result,directory=None):
    import json,tempfile
    from pathlib import Path
    with tempfile.NamedTemporaryFile(mode='w',dir=directory,prefix='gto-prefix-result-',suffix='.json',delete=False) as out:
        json.dump(result,out,indent=2);out.write('\n')
    return Path(out.name)

class ArtifactPersistence(unittest.TestCase):
    def test_new_measurements_never_overwrite_existing_evidence(self):
        import tempfile,json
        from pathlib import Path
        with tempfile.TemporaryDirectory() as directory:
            old=Path(directory)/'d_prefix_result.json';old.write_bytes(b'original-evidence')
            first=save_synthetic_result({'new':1},directory);second=save_synthetic_result({'new':2},directory)
            self.assertNotEqual(first,second);self.assertNotIn(old,(first,second))
            self.assertEqual(old.read_bytes(),b'original-evidence');self.assertEqual(json.loads(first.read_text()),{'new':1})


class Synthetic:
    policy_digest='synthetic-fixed-prefix-not-original'
    def __init__(self):self.rows=0
    def row(self,o,average=False):
        self.rows+=1
        assert not o.board and not hasattr(o,'holes')
        if not o.history:
            selected=1 if model.hand_class([model.card_name(c) for c in o.own])=='K7s' else 8
            return [F(int(a==selected)) for a in o.actions]
        if len(o.history)==1:return [F(int(a==23)) for a in o.actions]
        return [F(1,2) if a in (0,1) else F(0) for a in o.actions]


@unittest.skipUnless(os.environ.get('QUALIFICATION_BUILD'),'native fixture required')
class NativeSharedOracle(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from gto.qualification.build import load
        from gto.native.training import NativeGame
        _,cls.native=load(os.environ['QUALIFICATION_BUILD']);cls.game=NativeGame([100,100])

    def test_two_actions_all169_match_independent_decomposition_and_transport(self):
        ordinary=Synthetic();shared=Synthetic();start=time.process_time()
        ctx=PrefixContext(self.native,self.game,shared,(8,23),target='actual',verify_unchanged=lambda:True)
        preparation=time.process_time()-start;self.assertEqual(ctx.preparation_rows,1326)
        rows=[];budget=dict(max_nodes=8,max_edges=128,max_response_rows=12000,max_seconds=20)
        for action in (1,38):
            tick=time.process_time()
            independent=n.decompose(self.native,self.game,ordinary,(8,23),action,expected_digest=ordinary.policy_digest,labels=model.CLASSES,target='actual',**budget)
            reference=aggregate_cells(independent.enclose()['rows']);baseline_CPU=time.process_time()-tick
            tick=time.process_time();analysis,proof=ctx.decompose(action,**budget);packet=package(analysis);shared_CPU=time.process_time()-tick
            self.assertEqual(packet['cells'],reference)
            self.assertEqual(len(reference),169)
            self.assertEqual(reference['K7s']['status'],'ZERO_ACTUAL_REACH');self.assertIsNone(reference['K7s']['EV'])
            restored=decode(packet['frames'],expected_sha=packet['manifest']['canonical_SHA'])
            self.assertEqual(restored['cells'],reference)
            self.assertFalse(restored['array_rng_verified_in_child'])
            self.assertFalse(packet['existing_runtime_publishable'])
            self.assertFalse(proof['own_reach_shared']);self.assertFalse(proof['action_frontier_shared'])
            # Existing API deliberately labels caller-supplied private laws as
            # fixtures; a wrapper cannot silently relabel this a certificate.
            self.assertIn('fixture',analysis.scope)
            rows.append(dict(action=action,rows=169,positive=168,zero=1,ordinary_CPU=baseline_CPU,shared_decompose_and_package_CPU=shared_CPU,**packet['manifest']))
        self.assertEqual(ordinary.rows-shared.rows,1326)
        import json
        result=dict(scope='NEW synthetic fixed native policy only; not original48 evaluation',prefix=[8,23],actions=[1,38],rows_per_action=169,all_exact_rational_aggregate_rows_equal=True,
            ordinary_policy_rows=ordinary.rows,shared_policy_rows=shared.rows,posterior_policy_rows_saved=ordinary.rows-shared.rows,
            prefix_preparation_CPU=preparation,own_reach_shared=False,action_frontier_shared=False,
            original_policy_precision_cells=0,formal_precision_cells=0,rows=rows)
        output=save_synthetic_result(result)
        print('SYNTHETIC_PREFIX_RESULT_PATH',str(output),flush=True)
        print('SYNTHETIC_PREFIX_SHARED',json.dumps(result),flush=True)

    def test_identity_change_and_identity_argument_override_fail_before_action(self):
        policy=Synthetic();ctx=PrefixContext(self.native,self.game,policy,(8,23),target='actual',verify_unchanged=lambda:True)
        before=policy.rows
        with self.assertRaisesRegex(ValueError,'cannot be overridden'):ctx.decompose(1,private_law=((),()))
        ctx.target='counterfactual'
        with self.assertRaisesRegex(ValueError,'identity'):ctx.decompose(1)
        self.assertEqual(policy.rows,before)


class PartitionTransport(unittest.TestCase):
    def fixture(self):
        cell=dict(status='UNRESOLVED_CONTINUATION',interval=['-50','50'],reach_mass='1/7',resolved_mass='1/3',residual_mass='2/3',mass_partition_verified=True,interval_width='100',EV=None)
        return dict(status='COMPLETED',cells={k:dict(cell) for k in model.CLASSES},array_rng_verified_in_child=False,RSS_scope='new synthetic context A')

    def test_169_partition_complete_canonical_roundtrip_and_bounds(self):
        from gto.qualification.residual_eval.aggregate_frames import encode_partition,decode_partition,Limits,PartitionBudget,canonical
        reply=self.fixture();limits=Limits(frame_bytes=256,decoded_bytes=4096);budget=PartitionBudget()
        m,parts=encode_partition(reply,expected_labels=model.CLASSES,limits=limits,budget=budget)
        self.assertGreater(len(parts),1);self.assertEqual(len(m['labels']),169)
        out=decode_partition(m,parts,expected_sha=m['canonical_SHA'],expected_labels=model.CLASSES,limits=limits,budget=budget)
        self.assertEqual(canonical(out),canonical(reply));self.assertFalse(out['array_rng_verified_in_child'])
        self.assertTrue(all(c['canonical_bytes']<=4096 for c in m['chunks']))
        for bad in (parts[:-1],parts+(parts[-1],),parts[::-1]):
            with self.assertRaises(ValueError):decode_partition(m,bad,expected_sha=m['canonical_SHA'],expected_labels=model.CLASSES,limits=limits,budget=budget)
        with self.assertRaises(ValueError):encode_partition(reply,expected_labels=model.CLASSES[:-1],limits=limits,budget=budget)
        with self.assertRaises(ValueError):encode_partition(reply,expected_labels=model.CLASSES,limits=limits,budget=PartitionBudget(parts=1))
        with self.assertRaises(ValueError):encode_partition(reply,expected_labels=model.CLASSES,limits=limits,budget=PartitionBudget(decoded_bytes=1024))

    def test_partition_rejects_duplicate_labels_and_context_mixing(self):
        import copy
        from gto.qualification.residual_eval.aggregate_frames import encode_partition,decode_partition,encode,Limits
        reply=self.fixture();limits=Limits(frame_bytes=256,decoded_bytes=4096)
        m,parts=encode_partition(reply,expected_labels=model.CLASSES,limits=limits)
        bad=copy.deepcopy(m);bad['chunks'][1]['labels'].append(bad['chunks'][0]['labels'][0])
        with self.assertRaisesRegex(ValueError,'labels'):decode_partition(bad,parts,expected_sha=m['canonical_SHA'],expected_labels=model.CLASSES,limits=limits)
        subset=dict(reply,cells={k:reply['cells'][k] for k in m['chunks'][1]['labels']},RSS_scope='different synthetic context B')
        cm,cf=encode(subset,limits);bad=copy.deepcopy(m);bad['chunks'][1].update(cm)
        payload=list(parts);payload[1]=cf
        with self.assertRaisesRegex(ValueError,'mixed context'):decode_partition(bad,payload,expected_sha=m['canonical_SHA'],expected_labels=model.CLASSES,limits=limits)

    def test_existing_raise_on_mismatch_callback_adapter_is_explicit(self):
        from gto.qualification.residual_eval.witness_adapter import strict_witness
        seen=[]
        def check():seen.append(True)
        self.assertIs(strict_witness(check)(),True);self.assertEqual(seen,[True])
        with self.assertRaises(ValueError):strict_witness(lambda:False)()

    def test_partition_rejects_partial_frames_single_large_cell_and_false_totals(self):
        import copy
        from gto.qualification.residual_eval.aggregate_frames import encode_partition,decode_partition,Limits,PartitionBudget
        reply=self.fixture();limits=Limits(frame_bytes=128,decoded_bytes=4096)
        m,parts=encode_partition(reply,expected_labels=model.CLASSES,limits=limits,budget=PartitionBudget(frames=256))
        badparts=list(parts);badparts[0]=badparts[0][:-1]
        with self.assertRaises(ValueError):decode_partition(m,badparts,expected_sha=m['canonical_SHA'],expected_labels=model.CLASSES,limits=limits,budget=PartitionBudget(frames=256))
        bad=copy.deepcopy(m);bad['total_decoded_work_bytes']=1
        with self.assertRaisesRegex(ValueError,'totals'):decode_partition(bad,parts,expected_sha=m['canonical_SHA'],expected_labels=model.CLASSES,limits=limits,budget=PartitionBudget(frames=256))
        reply['cells']['AA']['reach_mass']='9'*5000
        with self.assertRaisesRegex(ValueError,'single cell'):encode_partition(reply,expected_labels=model.CLASSES,limits=limits,budget=PartitionBudget(frames=256))

    def test_partitioned_package_reuses_one_decomposition_and_keeps_witness_false(self):
        from gto.qualification.residual_eval.prefix_shared_transport import package_partitioned
        from gto.qualification.residual_eval.aggregate_frames import Limits,decode_partition
        groups={k:[tuple(sorted(h)) for h in hs] for k,hs in zip(model.CLASSES,model.classes())}
        own={(0,1):F(1,2),(48,49):F(3,5)};pairs=((2,3),(4,5),(50,51));opponent=(F(1),F(2),F(3))
        den=n.weighted_mass(groups,pairs,opponent,own)
        terminal_mass={k:z/3 for k,z in den.items()};terminal={k:2*z/3 for k,z in den.items()}
        leaves=[n.Leaf(0,(),{h:w*F(2,3) for h,w in own.items()},opponent,'postflop_continuation')]
        q=n.Decomposition('new-isolated-algebra-fixture',0,groups,pairs,den,terminal,terminal_mass,leaves,2,(F(-50),F(50)), 'actual','fixture only',0,0);q.identity=None
        expected=aggregate_cells(q.enclose()['rows']);limits=Limits(frame_bytes=256,decoded_bytes=4096)
        packet=package_partitioned(q,limits=limits)
        self.assertEqual(packet['cells'],expected);self.assertGreater(len(packet['parts']),1)
        restored=decode_partition(packet['manifest'],packet['parts'],expected_sha=packet['manifest']['canonical_SHA'],expected_labels=model.CLASSES,limits=limits)
        self.assertEqual(restored['cells'],expected);self.assertFalse(restored['array_rng_verified_in_child'])
        self.assertFalse(packet['existing_runtime_publishable'])
