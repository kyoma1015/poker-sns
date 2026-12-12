"""Offline search/display preparation; NEVER issues a release certificate.

This research transport cannot enter rangeCatalog.ts. Formal promotion remains
sealReviewedCandidate()/findIntegrityCheckedRange() with trusted reviewed inputs.
No asset IO, strategy learning, registry writes or specification approval.
"""
from fractions import Fraction as F
import hashlib,json,re
from pathlib import Path
from gto.hand169 import CLASSES
from gto.qualification.multiplayer_scope import checked_config

STAGES=('rfi','vs_open','vs_3bet','vs_4bet')
IDENTITY=('policy_digest','source_sha256','build_sha256','config_sha256')
SHA=re.compile(r'^[0-9a-f]{64}$')

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def _number(value):
    if isinstance(value,bool) or not isinstance(value,(int,float,str,F)):raise ValueError('finite rational numeric value required')
    try:q=F(value)
    except (ValueError,ZeroDivisionError,OverflowError):raise ValueError('finite rational numeric value required') from None
    return q

def _ev(row,target,reach):
    if row is None:return dict(status='UNMEASURED',value_bb=None,interval_bb=None)
    if not isinstance(row,dict) or row.get('target')!=target:raise ValueError('actual and counterfactual EV targets must match')
    allowed={'MEASURED','EXACT','ZERO_REACH','UNMEASURED','UNKNOWN'}
    status=row.get('status')
    if status not in allowed:raise ValueError('explicit EV evidence status required')
    value=row.get('value_bb');interval=row.get('interval_bb')
    if target=='actual' and not reach:
        if status!='ZERO_REACH' or value is not None or interval is not None:raise ValueError('actual zero reach is undefined, not an EV number')
    if status in ('ZERO_REACH','UNKNOWN','UNMEASURED'):
        if value is not None or interval is not None:raise ValueError('unknown/undefined EV cannot be filled')
        if status=='ZERO_REACH' and (target!='actual' or reach):raise ValueError('zero reach status requires actual zero reach')
        return dict(status=status,value_bb=None,interval_bb=None)
    if value is None or not isinstance(interval,(list,tuple)) or len(interval)!=2:raise ValueError('measured EV interval required')
    value,a,b=map(_number,(value,*interval))
    if not a<=value<=b or (status=='EXACT' and a!=b):raise ValueError('EV point/interval inconsistent')
    # Transport these numbers; this is NOT independent validation of a claimed CI.
    return dict(status=status,value_bb=str(value),interval_bb=[str(a),str(b)],
                evidence_scope=row.get('evidence_scope','UNSPECIFIED'),formal_precision_verified=False)

def prepare(native,game,*,stage,prefix,identity,expected_identity,frequencies,reach_mass,ev_evidence=None,mode):
    """Bind one native preflop query and all169 frequency rows for review.

    Frequencies cover EVERY native legal action (not just trained support).
    Frequencies/evidence must already be computed for expected_identity. This
    validates transport binding, not a solver digest's provenance or GTO quality.
    EV evidence is optional; absent cells stay UNMEASURED, never zero-filled.
    """
    config=checked_config(game);n=len(config['stacks'])
    if stage not in STAGES or mode not in ('mtt','ring'):raise ValueError('explicit research stage and mode required')
    if stage=='rfi' and any(a!=0 for a in prefix):raise ValueError('RFI means unopened, not an unraised limped pot')
    if not isinstance(identity,dict) or identity!=expected_identity or set(identity)!=set(IDENTITY):raise ValueError('complete exact source/build/policy/config identity required')
    if any(not isinstance(identity[k],str) or not SHA.fullmatch(identity[k]) for k in IDENTITY):raise ValueError('SHA256 identities required')
    if identity['config_sha256']!=hashlib.sha256(game._public_config_json.encode()).hexdigest():raise ValueError('native configuration identity differs')
    module=Path(native.__file__);h=hashlib.sha256()
    with module.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1048576),b''):h.update(chunk)
    if identity['build_sha256']!=h.hexdigest():raise ValueError('loaded native build identity differs')
    if not isinstance(prefix,(tuple,list)) or any(type(a) is not int for a in prefix):raise ValueError('explicit native history required')
    s=native.NativeState(game)
    for c in range(2*n):s.apply_action(c)
    raises=0
    for a in prefix:
        if s.is_terminal() or s.is_chance_node() or a not in s.legal_actions():raise ValueError('illegal public history')
        if s.audit()['round']!=0:raise ValueError('preflop history only')
        raises+=a>1;s.apply_action(a)
    if s.is_terminal() or s.is_chance_node() or s.audit()['round']!=0 or raises!=STAGES.index(stage):raise ValueError('history/stage differs from native decision')
    actor=s.current_player();actions=tuple(s.legal_actions());bb=config['rules']['bb']
    if set(frequencies)!=set(CLASSES) or set(reach_mass)!=set(CLASSES):raise ValueError('exact169 frequency and reach rows required')
    ev_evidence={} if ev_evidence is None else ev_evidence
    if ev_evidence and (ev_evidence.get('identity')!=identity or ev_evidence.get('prefix')!=list(prefix) or ev_evidence.get('stage')!=stage):raise ValueError('EV evaluated identity/history mismatch')
    cells=ev_evidence.get('hands',{})
    if set(cells)-set(CLASSES):raise ValueError('unknown hand label')
    hands={};counts={k:0 for k in ('MEASURED','EXACT','ZERO_REACH','UNMEASURED','UNKNOWN')}
    for h in CLASSES:
        row=frequencies[h]
        if not isinstance(row,(tuple,list)) or len(row)!=len(actions):raise ValueError('frequency row must cover all native actions')
        probabilities=list(map(_number,row));reach=_number(reach_mass[h])
        if reach<0 or any(x<0 or x>1 for x in probabilities) or abs(float(sum(probabilities))-1)>1e-10:raise ValueError('nonnegative normalized frequency/reach required')
        hand_cells=cells.get(h,{})
        if not isinstance(hand_cells,dict) or set(hand_cells)-{'actual','counterfactual'}:raise ValueError('EV target names are explicit')
        output={}
        for target in ('actual','counterfactual'):
            data=hand_cells.get(target,{})
            if not isinstance(data,dict) or set(data)-{str(a) for a in actions}:raise ValueError('EV evidence has an illegal action')
            values={}
            for a in actions:
                entry=data.get(str(a))
                if target=='actual' and not reach and entry is None:entry=dict(target='actual',status='ZERO_REACH',value_bb=None,interval_bb=None)
                values[str(a)]=_ev(entry,target,reach)
                if target=='actual':counts[values[str(a)]['status']]+=1
            output[target]=values
        hands[h]=dict(combinations=4 if h.endswith('s') else 12 if h.endswith('o') else 6,
                      frequencies=[str(p) for p in probabilities],reach_mass=str(reach),ev=output)
    def describe(a):
        return dict(id=a,kind='fold' if a==0 else 'call_or_check' if a==1 else 'raise',
                    raise_to_bb=None if a<=1 else str(F(1 if a==3 else a-2,bb)))
    result=dict(schema='pokerid-offline-query-preview-v1',status='BLOCKED_UNVERIFIED',
        ordinary_registry_admission=False,equilibriumVerified=False,formal_profile_approved=False,
        identity=dict(identity),provenance_assurance='config and native module bytes verified; source/policy pins asserted by caller, not independent provenance proof',query=dict(stage=stage,mode=mode,players=n,actor=actor,position=positions(n)[actor],seat_labels=positions(n),
            stacks_bb=[str(F(x,bb)) for x in config['stacks']],bb_ante_bb=str(F(config['rules']['bba'],bb)),
            native_rules=dict(config['rules']),history=list(prefix)),actions=[describe(a) for a in actions],
        hands=hands,coverage=dict(hands=169,combinations=1326,legal_actions=len(actions)),
        actual_cell_status_counts=counts,formal_precision_cells=0,
        blockers=['UNAPPROVED_FORMAL_PROFILE','FULL_NATIVE_QUALITY_NOT_CERTIFIED','EV_PRECISION_NOT_FORMALLY_CERTIFIED'],
        formal_promotion_path='existing sealReviewedCandidate and findIntegrityCheckedRange; independent trusted review required')
    result['payload_sha256']=digest(result)
    return result

def positions(players):
    if type(players) is not int or not 2<=players<=9:raise ValueError('2..9 players required')
    if players==2:return ['BTN / SB','BB']
    early={3:['BTN'],4:['CO','BTN'],5:['HJ','CO','BTN'],6:['UTG','HJ','CO','BTN'],
           7:['UTG','UTG+1','HJ','CO','BTN'],8:['UTG','UTG+1','LJ','HJ','CO','BTN'],
           9:['UTG','UTG+1','UTG+2','LJ','HJ','CO','BTN']}
    return ['SB','BB']+early[players]

def find_preview(payload,*,identity,stage,prefix,mode):
    """Opt-in preview only; exact identity, condition and content lookup."""
    if not isinstance(payload,dict):return None
    body={k:v for k,v in payload.items() if k!='payload_sha256'}
    if payload.get('schema')!='pokerid-offline-query-preview-v1' or payload.get('status')!='BLOCKED_UNVERIFIED' or payload.get('ordinary_registry_admission') is not False or payload.get('equilibriumVerified') is not False or payload.get('formal_profile_approved') is not False:return None
    try:
        q=payload['query']
        if payload['identity']!=identity or (q['stage'],q['history'],q['mode'])!=(stage,list(prefix),mode) or payload.get('payload_sha256')!=digest(body):return None
    except (KeyError,TypeError,ValueError):return None
    return payload
