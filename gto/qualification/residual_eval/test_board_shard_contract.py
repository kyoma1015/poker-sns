import copy
import unittest
from fractions import Fraction as F
from unittest.mock import patch
from . import board_shard_contract as c


class Shards(unittest.TestCase):
    def plan(self, **kw):
        args=dict(den={'AA':1,'KK':0},terminal={'AA':'1/2','KK':0},terminal_mass={'AA':'1/4','KK':0},eligible={'AA':'1/2','KK':0},support=(-50,50))
        return c.prepare('a'*64,'b'*64,**dict(args,**kw))

    def shard(self,p,start,stop,m,v):
        return c.shard(p,start,stop,{'AA':m,'KK':0},{'AA':v,'KK':0})

    def test_disjoint_out_of_order_with_gap(self):
        p=self.plan();s=[self.shard(p,2,4,'1/8','1/4'),self.shard(p,0,1,'1/8','-1/4')]
        r=c.compose(p,s,verify=lambda p,s:True)
        self.assertEqual(r['boards_integrated'],3)
        self.assertEqual(r['rows']['AA']['interval'],['-49/2','51/2'])
        self.assertEqual(r['rows']['AA']['residual'],'1/2')
        self.assertIsNone(r['rows']['KK']);self.assertFalse(r['full_board_coverage']);self.assertFalse(r['formal_pass'])

    def test_overlap_duplicate_and_wrong_law(self):
        p=self.plan();s=self.shard(p,0,2,'1/8',0);t=self.shard(p,1,3,'1/8',0)
        for bad in ([s,s],[s,t]):
            with self.assertRaises(ValueError):c.compose(p,bad,verify=lambda p,s:True)
        q=c.prepare('c'*64,'b'*64,den=p['den'],terminal=p['terminal'],terminal_mass=p['terminal_mass'],eligible=p['eligible'],support=p['support'])
        with self.assertRaises(ValueError):c.compose(q,[s],verify=lambda p,s:True)

    def test_full_coverage_does_not_remove_other_betting_mass(self):
        with patch.object(c,'TOTAL',4):
            p=self.plan();s=[self.shard(p,0,2,'1/4',1),self.shard(p,2,4,'1/4',-1)]
            r=c.compose(p,s,verify=lambda p,s:True)
            self.assertTrue(r['full_board_coverage']);self.assertEqual(r['rows']['AA']['residual'],'1/4')
            self.assertEqual(r['rows']['AA']['interval_width'],'25')
            with self.assertRaises(ValueError):c.compose(p,[s[0],self.shard(p,2,4,'1/8',0)],verify=lambda p,s:True)

    def test_no_evidence_no_credit_and_forged_hash(self):
        p=self.plan();s=self.shard(p,0,1,'1/8',0)
        self.assertEqual(c.compose(p,[],verify=lambda p,s:False)['rows']['AA']['interval_width'],'75')
        with self.assertRaises(ValueError):c.compose(p,[s],verify=lambda p,s:False)
        bad=copy.deepcopy(s);bad['mass']['AA']='1/4'
        with self.assertRaises(ValueError):c.compose(p,[bad],verify=lambda p,s:True)
        bad=copy.deepcopy(p);bad['eligible']['AA']='3/4'
        with self.assertRaises(ValueError):c.compose(bad,[],verify=lambda p,s:True)

    def test_aggregate_mass_cap_and_exact_large_fraction(self):
        p=self.plan();s=self.shard(p,0,1,'1/2',0);t=self.shard(p,1,2,'1/8',0)
        with self.assertRaises(ValueError):c.compose(p,[s,t],verify=lambda p,s:True)
        x=F(1,(1<<16000)+1);s=self.shard(p,0,1,x,0)
        r=c.compose(p,[s],verify=lambda p,s:True)
        self.assertEqual(c.number(r['rows']['AA']['integrated']),x)
        for start,stop in ((-1,1),(0,4097),(1,1),(0,c.TOTAL+1),(True,2)):
            with self.assertRaises(ValueError):self.shard(p,start,stop,0,0)

    def test_verifier_mutation_cannot_change_arithmetic(self):
        p=self.plan();s=self.shard(p,0,1,'1/8',0)
        def verify(p,s):
            p['den']['AA']='0';s['mass']['AA']='1';return True
        self.assertEqual(c.compose(p,[s],verify=verify)['rows']['AA']['integrated'],'1/8')

if __name__=='__main__':unittest.main()
