"""Depth-first independent weighted private-vector BR on a finite public catalog.
Same game/infosets as stream_br, without B*N*H reach/value/BR matrices. Opponent
reach is propagated causally; each owner infoset integrates worlds BEFORE max.
No complete-native chance/action/abstraction certificate is implied.
"""
import numpy as np
from gto.abstract import model

def measure(q,physical=False,*,probabilities=None,action_nodes=(),best_response=True,conditional_components=False):
    if type(best_response) is not bool or type(conditional_components) is not bool:raise ValueError('explicit evaluator modes')
    B=len(q.blocks);H=1081;pi=q.policy();ptr=lambda x:x.ctypes.data_as(model.DP);groups={};results=[]
    holes=[model.ints(b['holes'].ravel()) for b in q.blocks];ranks=[model.ints(b['ranks']) for b in q.blocks]
    action_nodes=set(action_nodes);action_values={}
    if any(type(k) is not int or not 0<=k<len(q.nodes) or q.nodes[k]['actor']<0 or q.nodes[k]['round']!=0 for k in action_nodes):raise ValueError('explicit preflop decision nodes')
    classes=None
    if action_nodes:
        labels={label:i for i,label in enumerate(model.CLASSES)}
        classes=np.asarray([[labels[model.hand_class([model.card_name(int(c)) for c in h])] for h in b['holes']] for b in q.blocks])
    def capture(k,values,reach,own):
        # Values carry opponent/chance reach, never the owner's sequence reach.
        # Conditional action EV requires that own reach in BOTH numerator and
        # denominator; dividing CF values by an opponent-only mass is different.
        mass=np.empty((B,H))
        for b,block in enumerate(q.blocks):
            opponent=np.ascontiguousarray(reach[b]);m=np.empty(H)
            # A separate nonnegative marginal avoids inclusion/exclusion
            # cancellation at almost-zero histories. Bounded128*H tiles; never
            # materialize a whole public/private-pair game matrix.
            cards=np.asarray(block['holes'],dtype=np.uint64)
            masks=(np.uint64(1)<<cards[:,0])|(np.uint64(1)<<cards[:,1])
            for begin in range(0,H,128):
                compatible=(masks[begin:begin+128,None]&masks[None,:])==0
                m[begin:begin+128]=np.sum(np.where(compatible,opponent[None,:],0.),axis=1)
            mass[b]=block['weight']/1070190*m*own[b]
        ids=classes.ravel();den=np.bincount(ids,weights=mass.ravel(),minlength=169)
        if np.any(den<0):raise ValueError('negative conditional reach')
        numer=np.stack([np.bincount(ids,weights=(v*own).ravel(),minlength=169) for v in values],axis=1)
        result=np.divide(numer,den[:,None],out=np.full_like(numer,np.nan),where=den[:,None]>0)
        action_values[str(k)]=dict(owner=q.nodes[k]['actor'],classes=list(model.CLASSES),native_actions=q.nodes[k]['native_actions'],
            history_joint_mass=den.tolist(),action_EV_bb=[[float(v) if np.isfinite(v) else None for v in row] for row in result],
            status=['DEFINED_FINITE_CONDITIONAL' if d>0 else 'ZERO_REACH_FINITE_LAW_TARGET_UNKNOWN' for d in den],
            definition='E[net BB | own169 class, public history, do(action)] in declared finite catalog; includes own sequence reach',
            full_target_chance_interval=None,formal_precision_cells=0)
        if conditional_components:
            action_values[str(k)]['joint_action_value_bb']=numer.tolist()
            action_values[str(k)]['native_prefix']=q.nodes[k].get('native_prefix')
    def group(k):
        n=q.nodes[k];r=n['round'];tag=('physical',r) if physical else ('abstract',id(q.keys[k]))
        if tag not in groups:
            if physical:
                lookup={};ids=[]
                for b in q.blocks:
                    board=tuple(b['board'][:(0,3,4,5)[r]])
                    for h in b['holes']:
                        key=(tuple(map(int,h)),board);ids.append(lookup.setdefault(key,len(lookup)))
                groups[tag]=(np.asarray(ids),len(lookup))
            else:
                ids=((q.active[:,k]-q.base[k])//len(n['children'])).ravel();groups[tag]=(ids,len(q.keys[k]))
        return groups[tag]
    for owner in (0,1):
        def walk(k,reach,own):
            n=q.nodes[k]
            if n['actor']<0:
                v=np.empty((B,H))
                for b,block in enumerate(q.blocks):
                    mass=np.empty(H);win=np.empty(H);opponent=np.ascontiguousarray(reach[b]);rc=q.lib.pcs_terminal(H,holes[b],ranks[b],ptr(opponent),ptr(mass),ptr(win))
                    if rc:raise ValueError('independent CF terminal')
                    c0=n.get('c0',0);c1=n.get('c1',0);scale=block['weight']/1070190
                    v[b]=scale*(c0*mass+c1*win if owner==0 else -(c0+c1)*mass+c1*win)
                return v,v if best_response else None
            count=len(n['children']);probs=pi[q.active[:,k,:,None]+np.arange(count)]
            if probabilities is not None:
                probs=np.asarray(probabilities(k,probs),dtype=float)
                if probs.shape!=(B,H,count) or not np.all(np.isfinite(probs)) or np.any(probs<0) or not np.allclose(probs.sum(axis=2),1,rtol=0,atol=1e-12):raise ValueError('normalized causal policy rows')
            values=[];responses=[]
            for a,c in enumerate(n['children']):
                v,br=walk(c,reach if n['actor']==owner else reach*probs[:,:,a],own*probs[:,:,a] if action_nodes and n['actor']==owner else own);values.append(v)
                if best_response:responses.append(br)
            if n['actor']!=owner:return np.sum(values,axis=0),np.sum(responses,axis=0) if best_response else None
            if k in action_nodes:capture(k,values,reach,own)
            v=sum(probs[:,:,a]*x for a,x in enumerate(values))
            if not best_response:return v,None
            idx,t=group(k);scores=np.stack([np.bincount(idx,weights=x.ravel(),minlength=t) for x in responses],axis=1);choice=np.argmax(scores,axis=1)[idx];stack=np.stack(responses,axis=-1).reshape(B*H,count);best=stack[np.arange(B*H),choice].reshape(B,H)
            return v,best
        v,br=walk(0,np.ones((B,H)),np.ones((B,H)) if action_nodes else None);results.append((float(v.sum()),float(br.sum()) if best_response else None))
    if abs(results[0][0]+results[1][0])>1e-8:raise ValueError('independent zero-sum EV')
    nc=results[0][1]+results[1][1] if best_response else None
    if best_response and nc< -1e-8:raise ValueError('BR below on-policy value')
    result=dict(EV_bb=results[0][0],BR_SB_bb=results[0][1],BR_BB_bb=results[1][1],NashConv_bb=max(0,nc) if best_response else None,physical_infosets=physical,full_native_BR_upper=None,scope='exact finite-catalog/private-pair/public-support BR; full target chance error UNKNOWN')
    result['best_response_evaluated']=best_response
    if action_nodes:result['conditional_action_EV']=action_values
    return result

def refinement_envelope(q):
    coarse=measure(q);fine=measure(q,True);gaps=[fine['BR_SB_bb']-coarse['BR_SB_bb'],fine['BR_BB_bb']-coarse['BR_BB_bb']]
    if min(gaps)< -1e-8:raise ValueError('information refinement cannot lower BR')
    assert abs(fine['NashConv_bb']-coarse['NashConv_bb']-sum(gaps))<1e-8
    return dict(coarse=coarse,fine=fine,exact_same_policy_finite_information_gains=gaps,finite_fine_NC_upper=coarse['NashConv_bb']+sum(gaps),full_native_NC_upper=None,chance_error_upper=None,omitted_size_error_upper=None,continuation_error_upper=None)
