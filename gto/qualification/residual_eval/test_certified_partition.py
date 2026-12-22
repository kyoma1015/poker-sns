import copy
import unittest
from fractions import Fraction as F
from . import certified_partition as p


class Partition(unittest.TestCase):
    def plan(self, **kw):
        identity=dict(policy_digest='a'*64,source_sha256='b'*64,build_sha256='c'*64,config_sha256='d'*64,prefix=[8],action=23,label='AA',target='actual')
        args=dict(denominator='1',terminal_mass='1/4',terminal_value='1/2',masses={0:'1/2',1:'1/4'},physical_support=['-50','50'])
        return p.prepare(identity,**dict(args,**kw))

    def cert(self,plan,k,lo,hi,delta='0'):
        return dict(plan_sha256=plan['plan_sha256'],leaf_id=k,mass=plan['masses'][str(k)],interval=[lo,hi],family_error=delta,kind='deterministic' if delta=='0' else 'confidence',evidence_sha256='e'*64)

    def test_exact_width_reduction_with_missing_stratum(self):
        q=self.plan();base=p.enclose(q,[],verify=lambda c:False)
        r=p.enclose(q,[self.cert(q,0,'2','3')],verify=lambda c:True)
        self.assertEqual(F(base['width']),75)
        self.assertEqual(F(r['width']),F(51,2))
        self.assertEqual(F(r['unverified_mass']),F(1,4))
        self.assertFalse(r['formal_pass'])

    def test_full_exact_integral(self):
        q=self.plan();r=p.enclose(q,[self.cert(q,0,'2','2'),self.cert(q,1,'-4','-4')],verify=lambda c:True)
        self.assertEqual(r['interval'],['1/2','1/2']);self.assertTrue(r['proposed_width_met'])
        self.assertFalse(r['ordinary_registry_admission']);self.assertEqual(r['formal_precision_cells'],0)

    def test_family_union_bound_and_rejection(self):
        q=self.plan();cs=[self.cert(q,0,'0','1','1/2000'),self.cert(q,1,'0','1','1/2000')]
        r=p.enclose(q,cs,verify=lambda c:True);self.assertEqual(r['family_error_upper'],'1/1000')
        with self.assertRaises(ValueError):p.enclose(q,cs,verify=lambda c:True,max_family_error='1/2000')

    def test_missing_duplicate_wrong_mass_and_identity(self):
        q=self.plan();c=self.cert(q,0,'0','1')
        for bad in ([c,c],[dict(c,mass='1/4')],[dict(c,plan_sha256='f'*64)],[dict(c,leaf_id=2)],[dict(c,interval=['-51','1'])]):
            with self.subTest(bad=bad),self.assertRaises(ValueError):p.enclose(q,bad,verify=lambda c:True)
        with self.assertRaises(ValueError):p.enclose(q,[c],verify=lambda c:False)

    def test_partition_tamper_and_invalid_terminal(self):
        q=self.plan();bad=copy.deepcopy(q);bad['identity']['action']=38
        with self.assertRaises(ValueError):p.enclose(bad,[],verify=lambda c:True)
        for kw in (dict(masses={0:'1/2'}),dict(terminal_value='13'),dict(masses={0:'-1/4',1:'1'})):
            with self.subTest(kw=kw),self.assertRaises(ValueError):self.plan(**kw)

    def test_zero_reach_is_undefined(self):
        q=self.plan(denominator='0',terminal_mass='0',terminal_value='0',masses={})
        r=p.enclose(q,[],verify=lambda c:True);self.assertIsNone(r['interval']);self.assertEqual(r['status'],'ZERO_ACTUAL_REACH')

    def test_existing_mixture_bridge_and_identity(self):
        from types import SimpleNamespace
        q=self.plan()
        m=SimpleNamespace(digest='a'*64,label='AA',z=F(1),terminal_mass=F(1,4),terminal=F(1,2),residual=F(3,4),mass={0:F(1,2),1:F(1,4)})
        self.assertEqual(p.from_mixture(q['identity'],m,physical_support=['-50','50']),q)
        with self.assertRaises(ValueError):p.from_mixture(dict(q['identity'],label='KK'),m,physical_support=['-50','50'])
        m.residual=F(1,2)
        with self.assertRaises(ValueError):p.from_mixture(q['identity'],m,physical_support=['-50','50'])

    def test_large_rationals_and_forged_evidence(self):
        q=self.plan();d=(1<<16000)+1;x=F(1,d)
        from . import rational_wire as w
        r=p.enclose(q,[self.cert(q,0,w.text(x),w.text(x))],verify=lambda c:True)
        self.assertEqual(F(25),w.parse(r['width']))
        with self.assertRaises(ValueError):p.enclose(q,[dict(self.cert(q,0,'0','1'),evidence_sha256='not-proof')],verify=lambda c:True)

if __name__=='__main__':unittest.main()
