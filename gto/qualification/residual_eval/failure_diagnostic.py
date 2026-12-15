"""Failure-only allowlist; never forward raw exception text or captured output."""
import json

MARKER='RESIDUAL_FAILURE='
STAGES=frozenset(('resource_setup','restore_or_evaluate','postcheck','resource_reserve','child_limits','prefix','decompose','prepare','sample','post_witness','serialize','child_protocol','child_exit','child_deadline'))
CONTEXTS=frozenset(('none','rfi','vs_open3','vs_3bet10p5'))
KINDS=frozenset(('timeout','memory','integrity','value','type','os','protocol','other','reply_cap','json_value','rational_wire_cap','integer_digits','rb_size','rb_ledger','policy_row','sample_support','path_budget'))


def kind(exc):
    if isinstance(exc,TimeoutError):return 'timeout'
    if isinstance(exc,MemoryError):return 'memory'
    if isinstance(exc,TypeError):return 'type'
    if isinstance(exc,ValueError):
        # Compare only trusted fixed messages; never emit the exception string.
        message=exc.args[0] if len(exc.args)==1 and type(exc.args[0]) is str else ''
        if message.startswith('Exceeds the limit (') and 'integer string conversion' in message:return 'integer_digits'
        if message=='residual rational wire size cap':return 'rational_wire_cap'
        if message in ('fold RB rational size cap','fold RB common denominator cap','fold RB integer size cap'):return 'rb_size'
        if message=='fold RB ledger proof unavailable':return 'rb_ledger'
        if message=='normalized legal frozen policy row':return 'policy_row'
        if message in ('sample outside certified support','rounded sample outside support','fold RB outside physical support'):return 'sample_support'
        if message=='residual path budget exhausted':return 'path_budget'
        return 'value'
    if isinstance(exc,OSError):return 'os'
    return 'other'


def record(stage,context='none',category='other'):
    if stage not in STAGES or context not in CONTEXTS or category not in KINDS:
        return dict(stage='child_protocol',context='none',category='protocol')
    return dict(stage=stage,context=context,category=category)


def validate(value):
    if not isinstance(value,dict) or set(value)!={'stage','context','category'}:
        return record('child_protocol',category='protocol')
    if any(type(x) is not str for x in value.values()):
        return record('child_protocol',category='protocol')
    return record(value['stage'],value['context'],value['category'])


class Failure(ValueError):
    def __init__(self,stage,context='none',category='other'):
        self.diagnostic=record(stage,context,category)
        super().__init__('residual evaluation failed')


def summarize(data,code,*,seed,digest):
    """Only one exact failure frame and a verified restore marker may contribute."""
    restored=False;frames=[]
    expected=dict(seed=seed,policy_digest=digest,stage='restore',array_rng_match=True,learning_updates=0,formal_pass=False)
    for line in data.splitlines():
        if line.startswith(b'READONLY_STAGE=') and len(line)<1024:
            try:restored=restored or json.loads(line.split(b'=',1)[1])==expected
            except (ValueError,UnicodeError,RecursionError):pass
        if line.startswith(MARKER.encode()) and len(line)<512:
            try:frames.append(validate(json.loads(line.split(b'=',1)[1])))
            except (ValueError,UnicodeError,RecursionError):frames.append(record('child_protocol',category='protocol'))
    result=frames[0] if len(frames)==1 else record('child_exit',category='protocol')
    result.update(restore_verified=restored,exit_code=code if type(code) is int and -255<=code<=255 else None)
    return json.dumps(result,sort_keys=True)
