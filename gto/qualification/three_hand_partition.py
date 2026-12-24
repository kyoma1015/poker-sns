"""Exact dense three-seat disjoint-hand partition by occupancy inclusion-exclusion.
For two opponent seats let Z be their disjoint assignment mass, L[c] the mass
whose union contains c, and L[c,d] whose union contains both. Removing the hero
hand {c,d} leaves Z-L[c]-L[d]+L[c,d]. Both occupancies include same-hand and
cross-hand events. No independent marginal approximation or sampling is used.
"""
import math,time
from fractions import Fraction as F

class PartitionBudget(ValueError):pass


def complement(left,right,*,seconds=10,max_scale_bits=8192,check=lambda:None):
    if not 0<seconds<=60 or type(max_scale_bits) is not int or not 1<=max_scale_bits<=8192:raise ValueError('bounded exact occupancy work')
    start=time.monotonic();deadline=start+seconds;ops=0
    def guard():
        check()
        if time.monotonic()>=deadline:raise PartitionBudget('dense three-seat deadline')
    def integer(row):
        den=1;values={}
        for h,w in row.items():
            guard();q=F(w)
            if len(h)!=2 or not 0<=h[0]<h[1]<52 or q<0:raise ValueError('physical nonnegative hand factors')
            den=math.lcm(den,q.denominator)
            if den.bit_length()>max_scale_bits:raise PartitionBudget('exact factor common-denominator budget')
            values[h]=q
        a=[[0]*52 for _ in range(52)]
        for (c,d),q in values.items():a[c][d]=a[d][c]=q.numerator*(den//q.denominator)
        return a,den
    guard();B,db=integer(left);C,dc=integer(right);den=db*dc
    sb=list(map(sum,B));sc=list(map(sum,C));tb=sum(sb)//2;tc=sum(sc)//2
    def remainder(t,s,a,c,d):return t-s[c]-s[d]+a[c][d]
    Z=sum(B[c][d]*remainder(tc,sc,C,c,d) for c in range(52) for d in range(c+1,52))
    L=[0]*52
    for c in range(52):
        guard()
        L[c]=sum(B[c][x]*remainder(tc,sc,C,c,x)+C[c][x]*remainder(tb,sb,B,c,x) for x in range(52) if x!=c)
    masses={}
    for c in range(52):
        guard()
        for d in range(c+1,52):
            cross=(sb[c]-B[c][d])*(sc[d]-C[c][d])+(sb[d]-B[c][d])*(sc[c]-C[c][d])
            cross-=sum(B[c][x]*C[d][x]+B[d][x]*C[c][x] for x in range(52))
            both=B[c][d]*remainder(tc,sc,C,c,d)+C[c][d]*remainder(tb,sb,B,c,d)+cross
            value=Z-L[c]-L[d]+both
            if value<0 or value>Z:raise ValueError('occupancy partition bounds')
            masses[c,d]=F(value,den);ops+=52
    guard()
    return masses,dict(method='exact-three-seat-occupancy-v1',pair_complements=len(masses),cross_dot_terms=ops,common_denominator_bits=[db.bit_length(),dc.bit_length()],wall_seconds=time.monotonic()-start,sampled_private_assignments=0)


def matching_interval(rows,*,check=lambda:None):
    """Exact Bonferroni partition bounds for 2–9 weighted seats, not a BR bound.
    Subtract the union bound of pairwise shared-card events from independent
    assignment mass. Independence is only the reference product measure; the
    returned target is the disjoint matching partition, never product marginals.
    """
    if not 2<=len(rows)<=9:raise ValueError('two to nine seats')
    totals=[];degrees=[]
    for row in rows:
        check();d=[F(0)]*52;t=F(0)
        for h,w in row.items():
            w=F(w)
            if len(h)!=2 or not 0<=h[0]<h[1]<52 or w<0:raise ValueError('physical nonnegative hand factors')
            t+=w
            for c in h:d[c]+=w
        totals.append(t);degrees.append(d)
    product=math.prod(totals);penalty=F(0);pairs=[]
    for i in range(len(rows)):
        for j in range(i+1,len(rows)):
            check();collision=sum((a*b for a,b in zip(degrees[i],degrees[j])),F(0))-sum((F(w)*F(rows[j].get(h,0)) for h,w in rows[i].items()),F(0))
            charge=collision*math.prod(t for k,t in enumerate(totals) if k not in (i,j));penalty+=charge
            pairs.append((i,j,charge))
    return (max(F(0),product-penalty),product),dict(independent_reference_mass=product,pair_collision_union_bound=penalty,pair_contributions=pairs,target='unnormalized disjoint private assignment mass; not strategic BR')
