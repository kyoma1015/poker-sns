"""BR-continuation priorities and reset-only control for active streamed CFR+.
Immutable old modules/checkpoints remain source-identical. Local CF is weighted
by exact opponent/chance reach/card removal; own reach is diagnostic, not an
incorrect extra counterfactual multiplier. Features include causal nut-suit
blockers/draw potential; full own selected history is retained.
"""
import numpy as np
from gto.abstract import model
from gto.qualification import stream_features,cf_refine as cf

def reset_only(q,selected,parent):
    """Same coarse game, reset every descendant old row affected by new memory.
    New fine rows have no valid historical accumulators; this control resets the
    corresponding coarse rows without granting any additional information.
    """
    selected=set(map(tuple,selected));r=cf.change(q,[],parent);pi=q.policy();count=0
    for st,t,n,k in r.rows:
        ancestors=[];cur=k
        # Use explicit tree ancestry, not future/private information.
        if not hasattr(r,'_reset_parents'):
            r._reset_parents={c:a for a,node in enumerate(r.nodes) for c in node['children']}
        while True:
            if r.nodes[cur]['actor']==r.nodes[k]['actor']:ancestors.append(cur)
            if cur==0:break
            cur=r._reset_parents[cur]
        round=r.nodes[k]['round']
        for j,key in enumerate(r.keys[k]):
            if any((a,cf.ancestor_code(key[0],round,r.nodes[a]['round'])) in selected for a in ancestors):
                at=st+j*n;r.prior[at:at+n]=pi[at:at+n];r.R[at:at+n]=0;r.A[at:at+n]=0;r.visits[at:at+n]=0;count+=1
    r.reset_rows=count;return r

def scores(q,rounds=(2,3),*,diagnostics=None):
    """BR-continuation CF heterogeneity against frozen sigma. Not a BR bound.
    Opponent reach/card removal/chance are exact on the declared finite catalog.
    New feature partitions refine full OLD keys, never merge previous memory.
    """
    B=len(q.blocks);H=1081;pi=q.policy();ptr=lambda x:x.ctypes.data_as(model.DP)
    holes=[model.ints(b['holes'].ravel()) for b in q.blocks];ranks=[model.ints(b['ranks']) for b in q.blocks];features={};groups={};physical={};answer=[];root_values=[]
    for r in rounds:
        lookup={};ids=[]
        for b in q.blocks:
            for f in stream_features.features(b['holes'],b['board'][:(0,3,4,5)[r]]):ids.append(lookup.setdefault(f,len(lookup)))
        features[r]=(np.asarray(ids),len(lookup))
    for owner in (0,1):
        def walk(k,reach,own):
            n=q.nodes[k]
            if n['actor']<0:
                v=np.empty((B,H))
                for b,block in enumerate(q.blocks):
                    m=np.empty(H);w=np.empty(H);p=np.ascontiguousarray(reach[b]);rc=q.lib.pcs_terminal(H,holes[b],ranks[b],ptr(p),ptr(m),ptr(w))
                    if rc:raise ValueError('independent terminal CF')
                    c0=n.get('c0',0);c1=n.get('c1',0);v[b]=block['weight']/1070190*(c0*m+c1*w if owner==0 else -(c0+c1)*m+c1*w)
                return v
            count=len(n['children']);probs=pi[q.active[:,k,:,None]+np.arange(count)];values=[]
            for a,c in enumerate(n['children']):values.append(walk(c,reach if n['actor']==owner else reach*probs[:,:,a],own*probs[:,:,a] if n['actor']==owner else own))
            if n['actor']!=owner:return np.sum(values,axis=0)
            r=n['round']
            if r in rounds:
                tag=(id(q.keys[k]),r)
                if tag not in groups:
                    old=((q.active[:,k]-q.base[k])//count).ravel();fid,F=features[r];pairs,inv=np.unique(np.stack((old,fid),axis=1),axis=0,return_inverse=True);groups[tag]=(old,pairs[:,0],inv)
                old,coarse,inv=groups[tag];cf=np.stack([v.ravel() for v in values],axis=1);fine=np.stack([np.bincount(inv,weights=cf[:,a],minlength=len(coarse)) for a in range(count)],axis=1)
                total=np.stack([np.bincount(old,weights=cf[:,a],minlength=len(q.keys[k])) for a in range(count)],axis=1)
                gaps=np.bincount(coarse,weights=fine.max(axis=1),minlength=len(q.keys[k]))-total.max(axis=1)
                aggregated={}
                for j,g in enumerate(gaps):
                    c=q.keys[k][j][0]
                    if (k,c) not in q.splits and g>1e-12:aggregated[c]=aggregated.get(c,0.)+float(g)
                live=np.empty((B,H))
                for b,block in enumerate(q.blocks):
                    h=block['holes'];cards=np.bincount(h.ravel(),weights=np.repeat(reach[b],2),minlength=52)
                    mass=reach[b].sum()-cards[h[:,0]]-cards[h[:,1]]+reach[b]
                    live[b]=block['weight']/1070190*mass*own[b]
                byrow=np.bincount(old,weights=live.ravel(),minlength=len(q.keys[k]))
                codes=np.asarray([key[0] for key in q.keys[k]]);unique,ci=np.unique(codes,return_inverse=True)
                reaches=np.bincount(ci,weights=byrow,minlength=len(unique));fine_count=np.bincount(ci[coarse],minlength=len(unique));old_count=np.bincount(ci[np.unique(old)],minlength=len(unique));loc={int(c):i for i,c in enumerate(unique)}
                for c,g in aggregated.items():
                    i=loc[c];answer.append(dict(node=k,coarse=c,round=r,owner=owner,CF_gap=g,BR_continuation_gap=g,on_policy_reach=float(reaches[i]),additional_scalars=int(max(0,fine_count[i]-old_count[i])*count)))
            # A legal fine-information BR: aggregate identical OWN hole/visible board
            # before argmax, never expose opponent hole or future runout.
            if r not in physical:
                lookup={};idx=[]
                for block in q.blocks:
                    board=tuple(block['board'][:(0,3,4,5)[r]])
                    for h in block['holes']:idx.append(lookup.setdefault((tuple(map(int,h)),board),len(lookup)))
                physical[r]=(np.asarray(idx),len(lookup))
            idx,t=physical[r];cf=np.stack([x.ravel() for x in values],axis=1)
            val=np.stack([np.bincount(idx,weights=cf[:,a],minlength=t) for a in range(count)],axis=1)
            chosen=np.argmax(val,axis=1)[idx]
            return cf[np.arange(B*H),chosen].reshape(B,H)
        root_values.append(float(walk(0,np.ones((B,H)),np.ones((B,H))).sum()))
    if diagnostics is not None:diagnostics.update(root_BR=root_values,root_fine_BR_sum=sum(root_values))
    for row in answer:
        row['priority']=row['CF_gap']/(1+row['additional_scalars']/4096)
        row['root_fine_BR_sum']=sum(root_values)
        row['scope']='finite-catalog BR continuation; local gaps not additive global native bound'
    return sorted(answer,key=lambda x:x['priority'],reverse=True)
