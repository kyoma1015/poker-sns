"""Fixed program dispatch for one predeclared, disjoint read-only unit."""
from gto.qualification import fixed_eval_plan as plan

def run(native,game,policy,seed,task,checked_stage):
    unit=plan.unit(seed,task)
    if policy.policy_digest!=unit['policy_digest']:
        raise ValueError('fixed plan policy identity mismatch')
    kind=unit['kind']
    result=dict(seed=seed,task=task,kind=kind,plan_sha256=plan.identity(),
                policy_digest=policy.policy_digest,learning_updates=0,formal_pass=False)
    if kind=='jam':
        from gto.qualification import planned_jam_ev
        ctx=unit['context']
        r=planned_jam_ev.evaluate(native,game,policy,ctx,unit['jam_labels'],
            expected_digest=unit['policy_digest'],completed=plan.DONE,
            max_samples=unit['max_samples'],seed=seed+202612150000)
        if set(r['rows'])!=set(unit['jam_labels']) or r['samples']!=r['planned_samples'] or r['samples']>unit['max_samples']:
            raise ValueError('fixed jam coverage or sample budget')
        checked_stage('jam',jam=dict(contexts={ctx:r},samples=r['samples'],precision_cells=r['precision_cells']))
        result.update(context=ctx,requested_cells=len(unit['jam_labels']),samples=r['samples'],
            precision_cells=r['precision_cells'],unknown_cells=sum(x['EV'] is None for x in r['rows'].values()),
            max_halfwidth=max((x['halfwidth'] for x in r['rows'].values() if 'halfwidth' in x),default=None))
    elif kind=='action':
        from gto.qualification import fixed_action_ev
        r=fixed_action_ev.evaluate(native,game,policy,unit)
        ctx=unit['context'];rows=r['contexts'][ctx]['rows']
        if set(rows)!=set(unit['labels']) or r['paths']>unit['max_paths']:
            raise ValueError('fixed action coverage or path budget')
        actions=r['contexts'][ctx]['legal_actions']
        native=tuple(a for a in actions if a not in (0,102))
        expected={str(native[i]) for i in unit['action_indices']}
        if (len(actions)!=plan.ACTIONS[ctx] or len(set(actions))!=len(actions) or 0 not in actions or 102 not in actions
            or r['response_rows']>unit['max_response_rows']):
            raise ValueError('fixed native response coverage or budget')
        for label,row in rows.items():
            cells=row['EVs']
            if cells is not None and set(cells)!=(expected|({'0'} if label in unit['fold_labels'] else set())):
                raise ValueError('missing or repeated native action cell')
        checked_stage('action',action=r)
        values=[x for row in rows.values() for x in (row['EVs'] or {}).values()]
        result.update(context=ctx,requested_classes=len(unit['labels']),cells=len(values),paths=r['paths'],response_rows=r['response_rows'],
            precision_nonfold_cells=sum(x['proposal_precision_pass'] for row in rows.values() for k,x in (row['EVs'] or {}).items() if k!='0'),
            precision_cells=sum(x['proposal_precision_pass'] for x in values),
            exact_fold_cells=sum('0' in (r['EVs'] or {}) for r in rows.values()),
            unknown_classes=sum(r['EVs'] is None for r in rows.values()))
    elif kind=='br':
        from gto.qualification import paired_native_br
        r=paired_native_br.evaluate(native,game,policy,expected_digest=unit['policy_digest'],
            owner=unit['owner'],n=unit['n'],seed=seed+202612160000+unit['owner'],
            max_expansions=unit['max_expansions'],max_edges=unit['max_edges'],delta=float(plan.BR_DELTA))
        checked_stage('br',br=r)
        result.update({k:r[k] for k in ('owner','n','gain_upper','paired_gain_upper','marginal_gain_upper',
            'mean_paired_gain_upper','BR_relaxed_upper','baseline_EV_lower','confidence')})
    else:raise ValueError('unknown fixed work unit')
    return result
