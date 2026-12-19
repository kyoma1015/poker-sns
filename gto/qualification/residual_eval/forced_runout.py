"""Exact postflop forced showdown, with no remaining decision or chance sampling."""
from fractions import Fraction as F
from itertools import combinations
from math import comb


def value(native, state, private, *, hero, stacks, bb, max_runouts, check, kernel=None):
    """Return exact conditional BB payoff or None when not eligible.

    Caller must establish HU zero ante/rake scope and original private law.
    No result after an interrupted integral; no mutation of native state.
    """
    if type(max_runouts) is not int or not 0 <= max_runouts <= 990 or not callable(check):
        raise ValueError('explicit bounded runout budget')
    if type(hero) is not int or hero not in (0, 1) or type(bb) is not int or bb <= 0:
        raise ValueError('native HU units')
    def guard():
        if check() is not True:raise ValueError('runout witness failed')
    guard()
    if not max_runouts or state.is_terminal() or not state.is_chance_node():return None
    a=state.audit();board=tuple(a['board'])
    if len(board) not in (3,4):return None
    live,remaining,dead,folded=(a[k] for k in ('live','remaining','dead','folded'))
    if any(len(x)!=2 for x in (live,remaining,dead,folded)) or any(dead) or any(folded):
        raise ValueError('unsupported native showdown ledger')
    if any(type(x) is not int or x<0 for x in (*live,*remaining)) or any(live[i]+remaining[i]!=stacks[i] for i in (0,1)):
        raise ValueError('native contribution conservation')
    if sum(x>0 for x in remaining)>=2:return None
    private=tuple(private);seen=private+board
    if len(private)!=4 or len(set(seen))!=len(seen) or any(type(c) is not int or not 0<=c<52 for c in seen):
        raise ValueError('disjoint physical cards')
    deck=[c for c in range(52) if c not in seen];need=5-len(board)
    count=comb(len(deck),need)
    if count>max_runouts:return None
    matched=min(live);score=0;done=0
    if kernel is not None and len(board)==3:
        # The full legal flop continuation has exactly 990 unordered tails.
        # The bound/pin is established by the separately gated live plan.
        win,tie,loss=kernel.counts(private,board)
        guard()
        if any(type(x) is not int or x<0 for x in (win,tie,loss)) or win+tie+loss!=count:
            raise ValueError('complete bounded flop integral')
        return F(matched*(win-loss)*(1 if hero==0 else -1),bb*count)
    def rank(cards):
        r=native.rank7(list(cards))
        if type(r) not in (list,tuple) or not 1<=len(r)<=16 or any(type(x) is not int for x in r):
            raise ValueError('native rank vector required')
        return tuple(r)
    for tail in combinations(deck,need):
        guard();full=board+tail
        x=rank(private[2*hero:2*hero+2]+full)
        y=rank(private[2*(1-hero):2*(1-hero)+2]+full)
        score+=(x>y)-(x<y);done+=1
    guard()
    if done!=count:raise ValueError('complete runout enumeration required')
    return F(matched*score,bb*count)
