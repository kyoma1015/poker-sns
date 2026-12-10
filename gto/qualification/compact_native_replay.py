"""Read-only validation of latest protected 9max checkpoints. No training entrypoint."""
import copy
import gzip
import hashlib
import json
from pathlib import Path

ARCHIVES = {
    (17124101, 'iid'): (3304537, '435c39eff479ae9db1139b181ab0fe39724cd0d4'),
    (17124101, 'stratified'): (3344080, 'f8c385d6cd4364f8fab6fe221e98b91b55221f67'),
    (17124102, 'iid'): (3259413, 'cd7d88b244cb6e27a839cd4f0d2d7f5f649ebd59'),
    (17124102, 'stratified'): (3337922, 'caf0e5faac6fdf2d1902556ac3d428513c653bed'),
}
ARCHIVE_ROOT = Path('docs/qa/stream-subgame-20261127/multiplayer9')
MAX_DECODED_BYTES = 256 * 1024**2


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def payload(state):
    return {k: v for k, v in state.items() if k not in ('identity', 'digest')}


def checked_state(state):
    if digest({k: v for k, v in state.items() if k != 'digest'}) != state.get('digest'):
        raise ValueError('checkpoint state digest mismatch')
    return state


def decode_archive(raw, *, size, blob_sha):
    if len(raw) != size or hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() != blob_sha:
        raise ValueError('pinned Git archive identity mismatch')
    with gzip.GzipFile(fileobj=__import__('io').BytesIO(raw)) as stream:
        data = stream.read(MAX_DECODED_BYTES + 1)
    if len(data) > MAX_DECODED_BYTES:
        raise ValueError('bounded decoded checkpoint size exceeded')
    return checked_state(json.loads(data))


def load_archive(seed, mode, root=ARCHIVE_ROOT):
    size, blob = ARCHIVES[(seed, mode)]
    path = Path(root) / f'9max-{seed}-{mode}.json.gz'
    with path.open('rb') as f:
        raw = f.read(size + 1)
    return decode_archive(raw, size=size, blob_sha=blob)


def rebind(state, identity, *, allow_rebuilt_native=False):
    """Only permit a declared binary rebuild, never change the game or sources."""
    checked_state(state)
    old = state['identity']
    if {k:v for k,v in old.items() if k != 'native_binary_sha256'} != {k:v for k,v in identity.items() if k != 'native_binary_sha256'}:
        raise ValueError('checkpoint source/game/proposal identity mismatch')
    if not old.get('native_binary_sha256') or not identity.get('native_binary_sha256'):
        raise ValueError('native binary identity missing')
    exact = old['native_binary_sha256'] == identity['native_binary_sha256']
    if not exact and allow_rebuilt_native is not True:
        raise ValueError('native binary differs; exact replay not established')
    rebound = {**copy.deepcopy(payload(state)), 'identity': copy.deepcopy(identity)}
    return {**rebound, 'digest':digest(rebound)}, exact



PARENT_ROOT = Path('docs/qa/integrated-audit-20261126/multiplayer')
PARENT_ARCHIVES = {
    17124101: (2742218, 'e5b258305028b95ed064075726a70b5b4f9c6086'),
    17124102: (2706999, '82c5b35eb0ab0967a0f7170aa8988e0238ad7218'),
}


def historical_migration(seed, identity, root=PARENT_ROOT):
    """Authenticate ancestry only; never reinterpret an obsolete optimizer."""
    size, blob = PARENT_ARCHIVES[seed]
    path = Path(root) / f'9max-{seed}-iid.json.gz'
    with path.open('rb') as f:
        raw = f.read(size + 1)
    parent = decode_archive(raw, size=size, blob_sha=blob)
    if parent['identity']['config'] != identity['config'] or parent['identity']['seed'] != identity['seed']:
        raise ValueError('historical migration game or seed mismatch')
    expected = dict(old_archive_sha256=hashlib.sha256(raw).hexdigest(),
                    old_identity_digest=digest(parent['identity']),
                    target_game_unchanged=True, optimizer_R_A_RNG_unchanged=True)
    if identity.get('migration') != expected:
        raise ValueError('historical migration receipt mismatch')
    return expected


def fresh_reference(native, seed, mode, identity):
    """Construct the latest archive's game; do not restore the older parent."""
    from fractions import Fraction
    from gto.native.training import NativeGame
    from gto.qualification.integrated_solver import Multiplayer
    from gto.qualification.stream_multiplayer import Stratified
    if mode not in ('iid', 'stratified') or identity.get('seed') != seed:
        raise ValueError('latest archive seed/proposal mismatch')
    config = identity['config']
    rules = config['rules']
    rate = Fraction(rules['rake_rate'])
    game = NativeGame(config['stacks'], bb=rules['bb'], bba=rules['bba'],
                      rake_num=rate.numerator, rake_den=rate.denominator,
                      rake_cap=rules['rake_cap'])
    if game.num_players() != 9:
        raise ValueError('latest archive must be nine-seat')
    cls = Multiplayer if mode == 'iid' else Stratified
    old = cls(native, game, seed=seed, chance_batch=2, average_mode='lazy',
              max_nodes=20000, max_seconds=5, max_infosets=20000)
    old.identity['migration'] = historical_migration(seed, identity)
    return old, game


def restore_pair(native, seed, mode, *, max_infosets, row_budget_bytes, allow_rebuilt_native=False):
    """Restore newest archive into both solvers; never call step or write bytes."""
    from gto.qualification.compact_nine import candidate_class
    archived = load_archive(seed, mode)
    old, game = fresh_reference(native, seed, mode, archived['identity'])
    # Report mismatched identity field names, never dump policy rows.
    changed = sorted(k for k in set(archived['identity']) | set(old.identity)
                     if k != 'native_binary_sha256' and archived['identity'].get(k) != old.identity.get(k))
    if changed:
        raise ValueError('latest checkpoint identity fields differ: ' + ','.join(changed))
    rebound, binary_exact = rebind(archived, old.identity, allow_rebuilt_native=allow_rebuilt_native)
    old.restore(rebound)
    cls = candidate_class(mode)
    q = cls(native, game, seed=old.identity['seed'], chance_batch=old.chance_batch,
            average_mode='lazy', max_nodes=old.max_nodes, max_seconds=old.max_seconds,
            max_infosets=max_infosets, row_budget_bytes=row_budget_bytes)
    q.identity['migration'] = copy.deepcopy(old.identity['migration'])
    if {k:v for k,v in q.identity.items() if k != 'compact_candidate'} != old.identity:
        raise ValueError('candidate source/game/proposal identity mismatch')
    q.identity['compact_candidate'].update(parent_state_digest=archived['digest'],
        archived_native_binary_sha256=archived['identity']['native_binary_sha256'], native_binary_exact=binary_exact)
    candidate = {**copy.deepcopy(payload(archived)), 'identity':q.identity}
    q.restore({**candidate, 'digest':digest(candidate)})
    expected = digest(payload(archived))
    if digest(payload(old.state())) != expected or digest(payload(q.state())) != expected:
        raise ValueError('restored optimizer payload changed')
    report = dict(seed=seed, mode=mode, infosets=len(archived['actions']), iteration=archived['t'],
                  payload_sha256=expected, native_binary_exact=binary_exact,
                  R_A_RNG_and_all_other_state_exact=True, nextstep_verified=False,
                  learning_updates=0, formal_pass=False)
    return old, q, report
