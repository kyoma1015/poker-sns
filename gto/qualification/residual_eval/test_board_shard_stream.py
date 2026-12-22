import unittest
from fractions import Fraction as F
from . import board_shard_contract as c
from .board_shard_stream import compose_stream

class StreamTest(unittest.TestCase):
    def setUp(self):
        self.plan=c.prepare('a'*64,'b'*64,den={'AA':1},terminal={'AA':0},terminal_mass={'AA':0},eligible={'AA':F(3,4)},support=(-2,2))
    def receipt(self,a,b):
        m=F(3*(b-a),4*c.TOTAL)
        return c.shard(self.plan,a,b,{'AA':m},{'AA':m/2})
    def verify(self,p,s):
        return p==self.plan and s==self.receipt(s['start'],s['stop'])
    def compose(self,rs,**kw):
        return compose_stream(self.plan,rs,verify=kw.get('verify',self.verify),check=kw.get('check',lambda:True))
    def test_full_default_shard_size(self):
        r=self.compose(self.receipt(a,min(a+256,c.TOTAL)) for a in range(0,c.TOTAL,256))
        self.assertEqual(r['shard_count'],10153)
        self.assertEqual(r['boards_integrated'],2598960)
        self.assertTrue(r['full_board_coverage']);self.assertFalse(r['formal_pass'])
        self.assertEqual(r['rows']['AA']['residual'],'1/4')
        self.assertEqual(r['rows']['AA']['interval'],['-1/8','7/8'])
    def test_previous_cap(self):
        with self.assertRaises(ValueError):c.compose(self.plan,[None]*4097,verify=self.verify)
    def test_partial_equivalence_and_gaps(self):
        rs=[self.receipt(0,256),self.receipt(512,768)]
        self.assertEqual(self.compose(iter(rs)),c.compose(self.plan,rs,verify=self.verify))
    def test_duplicate_and_unsorted(self):
        for pairs in [[(0,10),(0,10)],[(10,20),(0,10)],[(0,10),(9,20)]]:
            with self.assertRaises(ValueError):self.compose(self.receipt(a,b) for a,b in pairs)
    def test_verifier_rejection(self):
        with self.assertRaises(ValueError):self.compose([self.receipt(0,10)],verify=lambda p,s:False)
    def test_guard_rejection(self):
        checks=iter([True,True,False])
        with self.assertRaises(ValueError):self.compose([self.receipt(0,10)],check=lambda:next(checks))
    def test_tampered_receipt(self):
        r=self.receipt(0,10);r['ev']['AA']='0'
        with self.assertRaises(ValueError):self.compose([r])
    def test_false_full_mass(self):
        rs=(c.shard(self.plan,a,min(a+4096,c.TOTAL),{'AA':0},{'AA':0}) for a in range(0,c.TOTAL,4096))
        with self.assertRaises(ValueError):self.compose(rs,verify=lambda p,s:True)
    def test_zero_den(self):
        p=c.prepare('a'*64,'b'*64,den={'AA':0},terminal={'AA':0},terminal_mass={'AA':0},eligible={'AA':0},support=(-2,2))
        self.assertIsNone(compose_stream(p,[],verify=lambda p,s:True,check=lambda:True)['rows']['AA'])
