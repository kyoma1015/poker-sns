"""Explicit candidate profile→offline query binding; no defaults or admission."""
import hashlib
from gto.qualification.multiplayer_scope import checked_config
from gto.qualification.release_query_payload import digest,positions,find_preview,STAGES

def bind(game,*,mode,seat,stage,prefix,approval_reference=None,trusted_resolver=None):
    config=checked_config(game);n=len(config['stacks'])
    if mode not in ('mtt','ring') or type(seat) is not int or not 0<=seat<n or stage not in STAGES:raise ValueError('explicit mode/seat/stage required')
    if not isinstance(prefix,(list,tuple)) or any(type(a) is not int for a in prefix):raise ValueError('explicit native action prefix required')
    config_sha=hashlib.sha256(game._public_config_json.encode()).hexdigest()
    profile=dict(mode=mode,config_sha256=config_sha,config=config)
    profile_sha=digest(profile);status='USER_CANDIDATE_UNAPPROVED';approval=None
    # Caller text/boolean is never an authority. Only a separately configured
    # trusted approval resolver may identify SPEC approval (not strategy quality).
    if approval_reference is not None and trusted_resolver is not None:
        if not callable(trusted_resolver):raise ValueError('trusted resolver must be callable')
        record=trusted_resolver(approval_reference)
        if not isinstance(record,dict) or record.get('profile_sha256')!=profile_sha or record.get('mode')!=mode or record.get('config_sha256')!=config_sha:raise ValueError('approval does not cover exact mode/native profile')
        if record.get('status')!='APPROVED_SPEC' or not isinstance(record.get('approval_id'),str) or not record['approval_id']:raise ValueError('explicit trusted spec approval required')
        status='TRUSTED_SPEC_APPROVED';approval=record['approval_id']
    result=dict(schema='offline-profile-query-binding-v1',profile=profile,profile_sha256=profile_sha,
        spec_status=status,approval_id=approval,approval_reference_is_authority=False,
        query=dict(players=n,seat=seat,position=positions(n)[seat],stage=stage,prefix=list(prefix)),
        ordinary_registry_admission=False,formal_strategy_verified=False,
        formal_precision_cells=0,formal_pass=False)
    result['binding_sha256']=digest(result);return result

def connect_preview(binding,payload,*,identity):
    """Match existing169 preview without approving/copying any strategy."""
    if not isinstance(binding,dict):return None
    body={k:v for k,v in binding.items() if k!='binding_sha256'}
    if binding.get('binding_sha256')!=digest(body) or binding.get('schema')!='offline-profile-query-binding-v1':return None
    if binding.get('ordinary_registry_admission') is not False or binding.get('formal_strategy_verified') is not False or binding.get('formal_pass') is not False:return None
    try:
        q=binding['query'];p=binding['profile']
        if digest(p)!=binding['profile_sha256'] or p['config_sha256']!=identity['config_sha256']:return None
        found=find_preview(payload,identity=identity,stage=q['stage'],prefix=q['prefix'],mode=p['mode'])
        if found is None:return None
        actual=found['query']
        if (actual['players'],actual['actor'],actual['position'])!=(q['players'],q['seat'],q['position']):return None
    except (KeyError,TypeError,ValueError):return None
    return dict(binding=binding,preview=found,ordinary_registry_admission=False,formal_pass=False)
