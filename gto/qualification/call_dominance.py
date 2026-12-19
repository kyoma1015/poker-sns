"""Exact preflop terminal-call dominance, not a range/equilibrium heuristic.

For every disjoint NLH private pair, explicitly counted winning/tie board events
give equity >=1127/95128. Board ranks exclude private ranks as specified below;
max2 board cards per suit prevents any opponent flush; opponent straights are
excluded. Each event therefore wins or ties regardless of private suit pattern.
All8281 legal rank-pair cases are enumerated; no Monte Carlo lower bound is used.

In HU chipEV/rake0/ante0 with opponent all-in, call-fold gain >=e_min*finalpot-cost.
If strictly positive, forcing call weakly dominates the old behavior against
EVERY legal opponent strategy under uniform52 chance. Replacing either player's
strategy this way cannot increase full-game zero-sum NashConv (opponent BR can
only decrease). This is NOT an absolute NashConv bound or a release certificate.
It does not apply to ICM, rake, postflop or an empirical finite-board chance law.
"""
import itertools,math
from functools import lru_cache
from fractions import Fraction
from pathlib import Path
from gto.qualification.native_mccfr import digest
from gto.qualification.policy import sha
from gto.qualification.multiplayer_scope import checked_config
FLOOR=Fraction(1127,95128)


def straight(ranks):
    s=set(ranks)
    if 14 in s:s.add(1)
    return any(set(range(lo,lo+5))<=s for lo in range(1,11))


@lru_cache(None)
def rank_patterns(private,opponent,special,k):
    free=[r for r in range(2,15) if r not in private]
    return sum(not straight(set(x)|set(opponent)|({special} if special else set())) for x in itertools.combinations(free,k))


def suit_ways(base,k):
    return sum(max([base.count(s)+x.count(s) for s in range(4)])<=2 for x in itertools.product(range(4),repeat=k))


def proof():
    ways0,ways1,ways2=suit_ways((),5),suit_ways((0,),4),suit_ways((0,1),3)
    assert (ways0,ways1,ways2)==(600,150,42)
    rows=[]
    for h in itertools.combinations_with_replacement(range(2,15),2):
        for o in itertools.combinations_with_replacement(range(2,15),2):
            private=tuple(sorted(set(h+o)));opponent=tuple(sorted(set(o)))
            if h[0]==h[1]:
                r=h[0]
                if r not in o:twice=2*(2*ways1)*rank_patterns(private,opponent,r,4);kind='hero_trips'
                else:twice=ways0*rank_patterns(private,opponent,0,5)*(1 if o[0]==o[1] else 2);kind='shared_pair'
            elif o[0]!=o[1]:
                unique=[r for r in h if r not in o]
                if unique:twice=2*(3*ways1)*rank_patterns(private,opponent,unique[0],4);kind='hero_pair'
                else:twice=ways0*rank_patterns(private,opponent,0,5);kind='equal_ranks_tie'
            else:
                unique=[r for r in h if r not in o];twice=2*sum(3*ways2*rank_patterns(private,opponent,r,3) for r in unique);kind='trips_vs_pair'
            rows.append((twice,h,o,kind))
    lower=min(rows);den=2*math.comb(48,5)
    assert len(rows)==8281 and Fraction(lower[0],den)==FLOOR
    return dict(rank_cases=len(rows),min_twice_equity_board_count=lower[0],denominator=den,equity_lower_num=FLOOR.numerator,equity_lower_den=FLOOR.denominator,minimum_example=lower,suit_assignment_counts=[ways0,ways1,ways2],source_sha=sha(Path(__file__)),scope='uniform52 preflop showdown, every legal private rank/suit pairing; lower bound, not exact equity')


def eligible(o):
    if (len(o.live)!=2 or o.round!=0 or o.board or any(o.dead) or any(o.folded)
        or set(o.actions)!={0,1}):return False
    hero=o.actor;opp=1-hero
    if o.remaining[opp] or o.live!=o.street or o.price!=o.live[opp]:return False
    cost=min(o.remaining[hero],o.price-o.street[hero]);matched=o.live[hero]+cost
    return cost>0 and 2*matched*FLOOR.numerator>cost*FLOOR.denominator


class Policy:
    def __init__(self,base,game,*,chance_law,utility='chipEV'):
        c=checked_config(game)
        if len(c['stacks'])!=2 or c['rules']['bba'] or Fraction(c['rules']['rake_rate']) or chance_law!='uniform52' or utility!='chipEV':raise ValueError('uniform52 HU chipEV, zero ante/rake proof only')
        self.base=base;self.config=c;self.native=getattr(base,'native',None);self.rules=getattr(base,'rules',None)
        self.policy_digest=digest(dict(base=base.policy_digest,game=c,chance=chance_law,utility=utility,source=sha(Path(__file__)),equity_floor=[FLOOR.numerator,FLOOR.denominator]))
    def row(self,o,average=False):
        if len(o.live)!=2 or any(o.live[i]+o.remaining[i]+o.dead[i]!=self.config['stacks'][i] for i in (0,1)):raise ValueError('dominance game identity')
        if eligible(o):return [float(a==1) for a in o.actions]
        return self.base.row(o,True)


def worst_case_boards():
    """Oracle only: H=4c5d vs4d4h, enumerate the minimum winning event."""
    own=[8,13];opp=[9,10];r=5;free=[x for x in range(2,15) if x not in (4,5)];remaining=[c for c in range(12,16) if c not in own+opp]
    for ranks in itertools.combinations(free,3):
        if straight(set(ranks)|{4,5}):continue
        for pair in itertools.combinations(remaining,2):
            for suits in itertools.product(range(4),repeat=3):
                if max(sum(c%4==s for c in pair)+suits.count(s) for s in range(4))>2:continue
                yield own,opp,list(pair)+[(rank-2)*4+suit for rank,suit in zip(ranks,suits)]
