"""Evaluate the served terminal-dominance completion in the private-vector game.

The base active rows must already be aligned with the native provider. Only
the two explicitly proved terminal Call replacements are applied here. Future
cards never enter preflop replacement decisions. This is a finite support/
catalog diagnostic; neither missing sizes nor the full chance law are certified.
"""
import numpy as np
from pathlib import Path
from gto.qualification.policy import sha
from gto.qualification import call_dominance, nut_completion, stream_measure
from gto.qualification.native_mccfr import betting
from gto.qualification.policy import act
from gto.qualification.public_response import observe


def observation(nodes,k,rules,own,board):
    b=betting(rules)
    for history in nodes[k]['native_prefix']:
        while b.round<history[0]:b.next_round()
        action=history[2]
        act(b,action if action in (0,1) else 3 if action==-3 else action+2)
    while b.round<nodes[k]['round']:b.next_round()
    return observe(b,tuple(map(int,own)),board[:(0,3,4,5)[b.round]])


class Rows:
    def __init__(self,q,provider,rules):
        if type(provider) is not nut_completion.Policy:raise ValueError('explicit terminal dominance provider required')
        self.q,self.provider,self.rules=q,provider,rules
        self.cache={};self.equity={};self.changed=0;self.checked=0

    def __call__(self,k,base):
        n=self.q.nodes[k]
        # No legal terminal Call replacement is possible at other support nodes.
        if n['round'] not in (0,3) or set(n['native_actions'])!={0,1}:return base
        if k not in self.cache:
            mask=np.zeros(base.shape[:2],dtype=bool)
            for b,block in enumerate(self.q.blocks):
                o=observation(self.q.nodes,k,self.rules,block['holes'][0],block['board'])
                if set(o.actions)!={0,1}:continue
                if call_dominance.eligible(o):mask[b,:]=True
                elif (n['round']==3 and not any(o.dead) and not any(o.folded)
                      and not o.remaining[1-o.actor]):
                    cost=min(o.remaining[o.actor],o.price-o.street[o.actor])
                    if cost<=0:continue
                    board=tuple(block['board'])
                    if board not in self.equity:
                        # Exact rank/card-removal result, shared across public
                        # betting histories. No equity bucketing or rounding.
                        self.equity[board]=np.asarray([int(2*self.provider.minimum_equity(tuple(map(int,hole)),board)) for hole in block['holes']],dtype=np.int8)
                    matched=min(o.live[o.actor]+cost,o.live[1-o.actor])
                    mask[b]=self.equity[board].astype(np.int64)*matched>cost
            self.cache[k]=mask
        mask=self.cache[k]
        out=base.copy();out[mask]=0;out[:,:,n['native_actions'].index(1)][mask]=1
        return out

    def audit(self,*,stride=101):
        """Independent provider comparison, including unmodified support nodes.

        Fail closed on any positive mass outside the declared tree. Returning a
        renormalized projection would silently change the evaluated policy.
        """
        if type(stride) is not int or stride<1:raise ValueError('positive audit stride')
        pi=self.q.policy();maximum=0.;outside=0.
        for k,n in enumerate(self.q.nodes):
            if n['actor']<0:continue
            count=len(n['children']);base=pi[self.q.active[:,k,:,None]+np.arange(count)];actual=self(k,base)
            for b,block in enumerate(self.q.blocks):
                for h in range(0,len(block['holes']),stride):
                    o=observation(self.q.nodes,k,self.rules,block['holes'][h],block['board'])
                    native=dict(zip(o.actions,self.provider.row(o,True)))
                    error=max(abs(actual[b,h,a]-native[action]) for a,action in enumerate(n['native_actions']))
                    missing=sum(p for a,p in native.items() if a not in n['native_actions'])
                    maximum=max(maximum,error);outside=max(outside,missing);self.checked+=1
                    self.changed+=bool(np.max(abs(actual[b,h]-base[b,h]))>1e-12)
        if maximum>1e-11 or outside>1e-12:raise ValueError('served policy differs from completed vector rows')
        return dict(checked_rows=self.checked,changed_rows=self.changed,max_probability_error=maximum,outside_support_mass=outside)


def measure(q,provider,rules,*,audit_stride=101,action_nodes=(),best_response=True,conditional_components=False):
    rows=Rows(q,provider,rules);audit=rows.audit(stride=audit_stride)
    result=stream_measure.measure(q,True,probabilities=rows,action_nodes=action_nodes,best_response=best_response,conditional_components=conditional_components)
    result.update(policy_digest=provider.policy_digest,completion_audit=audit,
        evaluator_source_SHA=sha(Path(__file__)),BR_source_SHA=sha(Path(stream_measure.__file__)),
        scope='same served policy on finite private-pair/catalog/public support; full native chance and omitted actions UNKNOWN')
    return result
