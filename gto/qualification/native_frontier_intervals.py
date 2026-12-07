"""Native all-action finite-game continuation envelopes for interval BR.

Envelopes are derived from actual descendant terminal payoffs, not an assumed
physical utility cap or a continuation policy's mean. Every player's future
legal action is covered by the enumerated game. The supplied finite deck law is
explicit; uniform52 completion remains a separate, mandatory obligation.
"""
import numpy as np
import math
from fractions import Fraction
from gto.qualification.interval_br import enclose


def envelopes(q,owner,cuts):
    if q.action_scope!='native':raise ValueError('all native legal actions required')
    if not 0<=owner<q.N:raise ValueError('owner')
    cuts=tuple(cuts)
    if len(set(cuts))!=len(cuts) or any(type(k) is not int or not 0<=k<len(q.nodes) for k in cuts):raise ValueError('frontier cuts')
    memo={}
    bb=q.identity['config']['rules']['bb']
    if type(bb) is not int or bb<=0:raise ValueError('integer BB cashflow unit')
    def visit(k):
        if k not in memo:
            node=q.nodes[k]
            if node['actor']<0:
                chips=node.get('utility_chips')
                if chips is None:raise ValueError('exact native chip settlement required')
                pairs=[]
                for value in chips[:,owner]:
                    exact=Fraction(int(value),bb);rounded=float(exact)
                    lo=math.nextafter(rounded,-math.inf) if Fraction.from_float(rounded)>exact else rounded
                    hi=math.nextafter(rounded,math.inf) if Fraction.from_float(rounded)<exact else rounded
                    pairs.append((lo,hi))
                memo[k]=np.asarray(pairs)
            else:
                child=[visit(c) for c in node['children']]
                memo[k]=np.stack((np.min([c[:,0] for c in child],axis=0),np.max([c[:,1] for c in child],axis=0)),axis=1)
        return memo[k]
    return {k:visit(k) for k in cuts}


def bound(q,pi,owner,cuts):
    # Even uncut terminal leaves use rational native chip/BB envelopes, not
    # rounded point payoffs. Do not add shadowed descendants of a chosen cut.
    cuts=tuple(cuts);selected=set(cuts);leaves=[]
    def visit(k):
        if k in selected:return
        node=q.nodes[k]
        if node['actor']<0:leaves.append(k)
        else:
            for child in node['children']:visit(child)
    visit(0)
    frontier=envelopes(q,owner,list(cuts)+leaves)
    result=enclose(q,pi,owner,frontier)
    result.update(native_legal_action_scope_complete=True,
        frontier_nodes=list(frontier),frontier_world_widths={str(k):(v[:,1]-v[:,0]).tolist() for k,v in frontier.items()},
        chance_scope='declared finite whole-deck worlds ONLY',full_native_BR_upper=None,
        arithmetic_scope='exact integer native chips/BB with outward rational endpoints and rational sequence-plan propagation',
        all_chance_error_upper=None,full_native_NashConv_upper=None,
        scope='native complete-action finite-chance interval BR; not uniform52 NLH certificate')
    return result
