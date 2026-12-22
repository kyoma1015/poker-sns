"""Exact direct sampling of the uncredited private-orbit complement.

Orbit equivalence is used solely for the *payoff*; original physical posterior
weights are never averaged. Build the leaf and own-card marginals after removing
credited opponents, then draw a legal opponent directly. No full-world
rejection, no reweighting by acceptance rate, no policy or asset IO.
"""
from collections import OrderedDict
from fractions import Fraction as F
from itertools import permutations
from bisect import bisect_right

from .residual_mixture import ExactCDF

MAX_ORIENTED = 128
MAX_CACHE = 64
POPULATION_ORIENTED = 4096


def manifest(population=False):
    return dict(sampler='exact-physical-complement-cdf-v1',max_oriented=POPULATION_ORIENTED if population else MAX_ORIENTED,
                max_cached_rows=MAX_CACHE,weight_scope='original physical reach only')


def physical_exclusions(selected,canonical,*,population=False):
    selected=frozenset(selected)
    if type(population) is not bool or len(selected)>(POPULATION_ORIENTED if population else MAX_ORIENTED):raise ValueError('bounded exact orbit exclusions')
    rows={}
    for orbit in selected:
        if (type(orbit) is not tuple or len(orbit)!=4 or len(set(orbit))!=4
            or any(type(c) is not int or not 0<=c<52 for c in orbit)
            or canonical(orbit[:2],orbit[2:])!=orbit):
            raise ValueError('canonical selected private orbit')
        # Suit permutations change payoff representatives, never any reach.
        for p in permutations(range(4)):
            h=tuple(sorted(4*(c//4)+p[c%4] for c in orbit[:2]))
            o=tuple(sorted(4*(c//4)+p[c%4] for c in orbit[2:]))
            rows.setdefault(h,set()).add(o)
    return {h:frozenset(o) for h,o in rows.items()}


class DirectRow:
    """Filter the original exact integer opponent CDF once per hot row."""
    def __init__(self,source,own,excluded,check):
        self.items=[];self.cdf=[];total=previous=0
        if len(source.items)!=len(source.cdf):raise ValueError('opponent CDF shape')
        for i,(pair,end) in enumerate(zip(source.items,source.cdf)):
            if i%64==0:check()
            if type(end) is not int or end<previous:raise ValueError('opponent CDF order')
            w=end-previous;previous=end
            if w and own[0] not in pair and own[1] not in pair and pair not in excluded:
                total+=w;self.items.append(pair);self.cdf.append(total)
        check()
        if previous!=source.total or not total:raise ValueError('positive complement opponent row')
        self.items=tuple(self.items);self.cdf=tuple(self.cdf);self.total=total

    def draw(self,rng):
        return self.items[bisect_right(self.cdf,rng.randrange(self.total))]


class DirectComplement:
    def __init__(self,proposal,selected,allin,credit,*,canonical,check=lambda:None,population=False):
        if not callable(check) or type(credit) not in (F,int):raise ValueError('exact complement guard/credit')
        def guard():
            if check() is False:raise TimeoutError('direct complement preparation guard')
        guard()
        self.proposal=proposal;self.allin=frozenset(allin);self.excluded=physical_exclusions(selected,canonical,population=population)
        self.z,self.terminal,self.terminal_mass=proposal.z,proposal.terminal,proposal.terminal_mass
        self.pair_index={p:i for i,p in enumerate(proposal.pairs)}
        if len(self.pair_index)!=len(proposal.pairs):raise ValueError('unique physical opponent pairs')
        self.mass={};self.marginals={};self.own_cdfs={};self.op_totals={};self.cache=OrderedDict()
        for ident,(ow,op,marginal,prefix) in proposal.leaves.items():
            guard();m=dict(marginal)
            if ident in self.allin:
                for h,z in m.items():
                    blocked=sum((op[self.pair_index[o]] for o in self.excluded.get(h,()) if o in self.pair_index),F(0))
                    value=z-ow[h]*blocked
                    if not 0<=value<=z:raise ValueError('credited opponent outside original compatible mass')
                    m[h]=value
            z=sum(m.values(),F(0))
            if z:
                self.mass[ident]=z;self.marginals[ident]=m
                self.own_cdfs[ident]=ExactCDF(tuple(m),tuple(m.values()))
        self.residual=sum(self.mass.values(),F(0))
        if not 0<=credit<=proposal.residual or self.residual!=proposal.residual-credit:
            raise ValueError('independent exact residual complement partition')
        self.leaf_cdf=ExactCDF(tuple(self.mass),tuple(self.mass.values())) if self.residual else None
        guard()

    def draw(self,rng,check=None):
        if not self.residual:raise ValueError('zero residual has no conditional distribution')
        if check is not None and not callable(check):raise ValueError('direct complement draw guard')
        def guard():
            if check is not None and check() is False:raise TimeoutError('direct complement draw guard refused')
        guard();ident=self.leaf_cdf.draw(rng);h=self.own_cdfs[ident].draw(rng)
        own,op,_,prefix=self.proposal.leaves[ident];source=self.proposal._op_cdfs[ident]
        excluded=self.excluded.get(h,frozenset()) if ident in self.allin else frozenset()
        # No extra full-world rejection. For unaffected rows the existing
        # bounded collision sampler is exact and avoids unnecessary rebuilds.
        if not excluded:
            o=self.proposal._collision.draw(source,h,rng,guard)
        else:
            key=(ident,h);row=self.cache.get(key)
            if row is None:
                row=DirectRow(source,h,excluded,guard)
                if ident not in self.op_totals:self.op_totals[ident]=sum(op,F(0))
                exact=F(row.total,source.total)*self.op_totals[ident]*own[h]
                if exact!=self.marginals[ident][h]:raise ValueError('direct row / marginal identity')
                self.cache[key]=row
                if len(self.cache)>MAX_CACHE:self.cache.popitem(last=False)
            else:self.cache.move_to_end(key)
            guard();o=row.draw(rng)
        if o in excluded or h[0] in o or h[1] in o:raise ValueError('invalid complement draw')
        return ident,h,o,prefix
