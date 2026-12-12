"""Conservative native BR completion over disjoint exact deal prefixes.
No sampling-mass substitution, strategy training or formal admission.
The complement uses the physical ledger envelope; it is usually very loose.
"""
from fractions import Fraction
import math


def outward(x, upper):
    value = float(x)
    if (Fraction.from_float(value) < x if upper else Fraction.from_float(value) > x):
        value = math.nextafter(value, math.inf if upper else -math.inf)
    return value


def prefix_mass(decks, players):
    if type(players) is not int or not 2 <= players <= 9:
        raise ValueError('explicit native player count')
    width = 2*players+5
    seen = set()
    for deck in decks:
        if len(deck) != 52 or any(type(c) is not int for c in deck) or set(deck) != set(range(52)):
            raise ValueError('complete physical deck required')
        prefix = tuple(deck[:width])
        if prefix in seen:
            raise ValueError('duplicate effective deal prefix')
        seen.add(prefix)
    if not seen:
        raise ValueError('nonempty exact prefix coverage required')
    return Fraction(len(seen), math.prod(range(52-width+1, 53)))


def complete_interval(mass, interval, support):
    if not isinstance(mass, Fraction) or not 0 <= mass <= 1:
        raise ValueError('exact rational target-law mass required')
    if len(interval)!=2 or len(support)!=2 or any(not math.isfinite(x) for x in interval) or interval[0]>interval[1]:
        raise ValueError('ordered finite interval required')
    lo, hi = support
    if not all(isinstance(x,Fraction) for x in support) or lo>hi:
        raise ValueError('exact physical payoff support required')
    a,b = max(lo,Fraction.from_float(float(interval[0]))), min(hi,Fraction.from_float(float(interval[1])))
    if a>b:
        raise ValueError('covered interval outside physical support')
    return [outward(mass*a+(1-mass)*lo,False),outward(mass*b+(1-mass)*hi,True)]


def evaluate(native, game, decks, pi_provider, owner, *, max_nodes, max_seconds, cuts=()):
    """Build all legal actions; exact uniform ordered prefix law, not sampled frequency.

    Bound applies to any fixed causal policy extension consistent with the
    supplied rows on covered prefixes, conditional on the native ledger rules.
    No guarantee that the supplied rows correspond to a particular frozen
    production policy; missing probability stays in the physical envelope.
    """
    from gto.qualification.multiplayer_joint import Joint
    from gto.qualification.multiplayer_scope import checked_config
    from gto.qualification.native_frontier_intervals import envelopes
    from gto.qualification.finite_br_candidate import enclose_streaming
    config=checked_config(game); players=len(config['stacks'])
    if type(owner) is not int or not 0<=owner<players or not callable(pi_provider):
        raise ValueError('explicit owner and fixed-policy provider required')
    decks=[list(d) for d in decks]; mass=prefix_mass(decks,players)
    q=Joint(native,game,decks,[1/len(decks)]*len(decks),max_nodes=max_nodes,
            max_seconds=max_seconds,action_scope='native')
    pi=pi_provider(q)
    cuts=tuple(cuts);selected=set(cuts);leaves=[]
    if len(cuts)!=len(selected) or any(type(k) is not int or not 0<=k<len(q.nodes) for k in cuts):
        raise ValueError('valid unique native cuts required')
    def visit(k):
        if k in selected:return
        n=q.nodes[k]
        if n['actor']<0:leaves.append(k)
        else:
            for child in n['children']:visit(child)
    visit(0)
    frontier=envelopes(q,owner,list(cuts)+leaves)
    finite=enclose_streaming(q,pi,owner,frontier)
    stacks=config['stacks']; bb=config['rules']['bb']
    support=(Fraction(-stacks[owner],bb),Fraction(sum(stacks)-stacks[owner],bb))
    br=complete_interval(mass,finite['BR_interval'],support)
    ev=complete_interval(mass,finite['EV_interval'],support)
    gain=outward(max(Fraction(0),Fraction.from_float(br[1])-Fraction.from_float(ev[0])),True)
    return dict(covered=finite,covered_prefixes=len(decks),prefix_probability=[mass.numerator,mass.denominator],
                missing_probability=[(1-mass).numerator,(1-mass).denominator],
                conditional_full_game_BR_interval=br,conditional_full_game_EV_interval=ev,
                conditional_gain_upper=gain,physical_complement=True,
                full_native_BR_upper=None,formal_pass=False,
                scope='conditional all-native-action bound with exact covered chance mass and physical complement; policy provenance not certified')
