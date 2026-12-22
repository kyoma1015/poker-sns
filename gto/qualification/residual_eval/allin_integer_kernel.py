"""Exact scaled-integer private rank integral, preserving the original law.

Normalize each reach vector once per leaf, not once per public board. The
integer prefix accumulators avoid Fraction normalization in the inner loop.
"""
from fractions import Fraction as F
from math import lcm
from types import MappingProxyType

MAX_BITS = 65536


def scaled(weights):
    if len(weights)>1326:
        raise ValueError('bounded physical private vector')
    values={}
    den=1
    for h,v in weights.items():
        if type(h) is not tuple or len(h)!=2 or any(type(c) is not int for c in h) or not 0<=h[0]<h[1]<52 or type(v) not in (int,F):
            raise ValueError('exact physical private weight required')
        v=F(v)
        if v<0 or max(v.numerator.bit_length(),v.denominator.bit_length())>MAX_BITS:
            raise ValueError('bounded nonnegative weight required')
        if v:
            values[h]=v;den=lcm(den,v.denominator)
            if den.bit_length()>MAX_BITS:raise ValueError('common reach denominator cap')
    ints={h:v.numerator*(den//v.denominator) for h,v in values.items()}
    if any(v.bit_length()>MAX_BITS for v in ints.values()):raise ValueError('scaled reach integer cap')
    return MappingProxyType(ints),den


class Prepared:
    def __init__(self,own,opponent,groups,c0,c1):
        if type(c0) not in (int,F) or type(c1) not in (int,F) or c1<0:
            raise ValueError('exact showdown coefficients required')
        self.own,self.od=scaled(own);self.op,self.pd=scaled(opponent)
        self.groups=tuple(groups);labels={}
        for k,hs in groups.items():
            for h in hs:
                if h in labels or type(h) is not tuple or len(h)!=2 or any(type(c) is not int for c in h) or not 0<=h[0]<h[1]<52:
                    raise ValueError('disjoint physical classes required')
                labels[h]=k
        self.labels=MappingProxyType(labels);self.c0,self.c1=F(c0),F(c1)

    def evaluate(self,holes,ranks):
        holes,ranks=tuple(holes),tuple(ranks)
        if len(holes)!=len(ranks) or len(holes)>1081 or len(set(holes))!=len(holes) or any(type(r) is not int for r in ranks) or list(ranks)!=sorted(ranks):
            raise ValueError('unique sorted native ranks')
        if any(type(h) is not tuple or len(h)!=2 or any(type(c) is not int for c in h) or not 0<=h[0]<h[1]<52 for h in holes):
            raise ValueError('physical holes required')
        weights=[self.op.get(h,0) for h in holes];total=sum(weights);cards=[0]*52
        for (a,b),w in zip(holes,weights):cards[a]+=w;cards[b]+=w
        mass={k:0 for k in self.groups};wins=mass.copy();below=0;before=[0]*52;i=0
        while i<len(holes):
            j=i+1
            while j<len(holes) and ranks[j]==ranks[i]:j+=1
            tie=sum(weights[i:j]);tc={}
            for (a,b),w in zip(holes[i:j],weights[i:j]):
                if w:tc[a]=tc.get(a,0)+w;tc[b]=tc.get(b,0)+w
            for x in range(i,j):
                h=holes[x];k=self.labels.get(h);w=self.own.get(h,0)
                if k is None or not w:continue
                a,b=h;m=total-cards[a]-cards[b]+weights[x]
                twice_win=2*(below-before[a]-before[b])+tie-tc.get(a,0)-tc.get(b,0)+weights[x]
                if not 0<=twice_win<=2*m:raise ValueError('exact blocker/tie integral')
                mass[k]+=w*m;wins[k]+=w*twice_win
            below+=tie
            for c,w in tc.items():before[c]+=w
            i=j
        scale=self.od*self.pd
        if scale.bit_length()>2*MAX_BITS:raise ValueError('joint integer scale cap')
        m={k:F(v,scale) for k,v in mass.items()}
        ev={k:self.c0*m[k]+self.c1*F(wins[k],2*scale) for k in m}
        return m,ev
