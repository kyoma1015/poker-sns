"""One reviewed UI-only evidence transition; never a strategy certificate.

The old numerical evidence and verifier remain unchanged. Exact UI evidence
is bound to the previously tested source tree, with only the four enumerated
migration paths or the exact five-file reviewed hotpath bundle in addition. Future source changes need new evidence;
no automatic updates of pins and no training or registry writes.
"""
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Transition:
    tested_head: str
    historical_release_head: str
    historical_matched_head: str
    release_manifest_blob: str
    matched_manifest_blob: str
    ui_sha256: dict
    workflow_sha256: dict
    solver_sha256: dict = field(default_factory=dict)


RELEASE = 'docs/qa/preflop-release-20261116'
MATCHED = 'docs/qa/matched-history-20261116'
RELEASE_UI = frozenset({'src/GtoPreflop.tsx'})
MATCHED_UI = frozenset({'src/GtoPreflop.tsx', 'src/gto/rangeCatalog.ts'})
MIGRATION_FILES = frozenset({
    '.github/workflows/gto-preflop-release.yml',
    '.github/workflows/gto-matched-history.yml',
    'gto/release/verify_ui_transition.py',
    'tests/test_ui_transition.py',
})
CORE_FILES = frozenset(('gto/qualification/frozen_all_action_ev.py', 'gto/qualification/nonterminal_ev.py', 'gto/qualification/residual_eval/residual_mixture.py', 'gto/qualification/residual_eval/residual_rollout.py', 'gto/qualification/residual_eval/residual_pipeline.py'))
# Independently inspected successful run 49243997828/job 151497194143.
# Checkout aef8351b5404f2f03fcec7d9046dd5b0ad539d4e; GitHub compare against
# b1eabd7d3f04730aa2a2f00199c9343f7ae7cceb returned zero changed files.
# These are reviewed source pins, not an automatically trusted external receipt.
PIN = Transition(
    tested_head='b1eabd7d3f04730aa2a2f00199c9343f7ae7cceb',
    historical_release_head='9f5a5139ec50b9de45b790dcc10dc6816c158b9e',
    historical_matched_head='25142ce7a17f6713787c5e8365ec50073f8ef23b',
    release_manifest_blob='9e5fb2e79c83479d39e15faf2d96311efd9cc5f0',
    matched_manifest_blob='7a90128aa4ebb227bb5a37d5f40013ce4ba9fbd0',
    ui_sha256={
        'src/GtoPreflop.tsx': '5d48f3fc96097eba8eae5febb300b37e1ae0264b6c5276085a196502dbb02eb4',
        'src/gto/releaseDisplay.ts': '087435dbd4c3bcda92e3522ecb81284b2e7a1f6b2162350ec9350664b3f83b7e',
        'tests/test_release_display.mjs': '0ffdec602621659921af6cb2f4e42632c60a614dc9e7ffc1bbfc9a024dffcd90',
        '.github/workflows/gto-range-ui.yml': 'e073a39acbdf07eb8117972e3086bcdcb0a6666a403e26d45a7bd16a11ead248',
        'src/gto/rangeCatalog.ts': '2311e105c1f63d29e0df7e766e7ffd7e2ac545eb2905779ed7e2b6e595ea712d',
        'src/gto/rangeIntegrity.ts': '4d9e04ebcd336212800c618fd3d8bacf2ee6e70d48812daf1a0aa9b7c94df18c',
        'src/gto/verifiedCatalog.ts': '92225f8926df3068dac33b78c2294db21d04ed994bcc5ac0b4e2467d52ae64d5',
        'tests/gto-browser.mjs': '302268652adf588f8cf98181a78b33e0d2e4d29aeb5d528f15d97c32ffa3f573',
    },
    workflow_sha256={
        '.github/workflows/gto-matched-history.yml': 'd7d48ec93ed72de04b8146782da0631af027f6ad89b3b2d2a28e0682d3bc6430',
        '.github/workflows/gto-preflop-release.yml': 'cee1fc794cbc46da8ca5deaffc9ca074cc7fe9c62798b16dfa4f2264e87d768c',
    },
    solver_sha256={
        'gto/qualification/frozen_all_action_ev.py': ('97d3a048802751c73b9955e223a5dc11b25cac61ee9217d60263f1d0a0279ad2', 'ef1bf5f48d7fc5b36367b4e5d6914114cc72bcbb7171e2e39d1ea2074684456b'),
        'gto/qualification/nonterminal_ev.py': ('6a39f94593791762211836b52e202aebc5bff9a816f7e2bab9e338ae512094a8', '232e4d8e3986669a6372079e92e964155bd9511fb3427e83b66b8fd9d0d5723b'),
        'gto/qualification/residual_eval/residual_mixture.py': ('ab46d8187b38b3b735a0cd425c46b2e4022f8c841d20ca208fda3e9f72134c7e', 'aaa554a29cb6daa1bc5e27ad86d4fab385f9902c9a94591d334d7c0eaed0a01b'),
        'gto/qualification/residual_eval/residual_rollout.py': ('21e2bb0b65fc5d741edc13ad6005e9c1db6556a1433f055d6c7e1980b5f19399', '523472839f3bd1f009dc87774de4f46f11704cdd0a608cb3d826a779186ef6d5'),
        'gto/qualification/residual_eval/residual_pipeline.py': ('1e01f67e9ecb8ed70975b9a2a5e688821966c37d53bf5c51e286bb9b665b7390', '0dc5f50374879ca2c8f1e6e7abb28773a91c4fe13d5346c0e59b1173676727e1'),
    },
)


def _git(root, *args):
    return subprocess.check_output(['git', *args], cwd=root)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _blob(data):
    return hashlib.sha1(f'blob {len(data)}\0'.encode() + data).hexdigest()


def _require(actual, expected, message):
    if actual != expected:
        raise ValueError(message)


def _read(root, name):
    relative = Path(name)
    if relative.is_absolute() or '..' in relative.parts or not relative.parts:
        raise ValueError('unsafe pinned path')
    path = root / relative
    # Git tracks symlinks separately; refuse redirected evidence.
    if path.resolve() != path or not path.is_file():
        raise ValueError('missing or redirected pinned file: ' + name)
    return path.read_bytes()


def _at(root, rev, name):
    return _git(root, 'show', rev + ':' + name)


def _manifest(root, name, pin):
    raw = _read(root, name + '/manifest.json')
    _require(_blob(raw), pin, 'immutable historical manifest changed: ' + name)
    return json.loads(raw)


def _evidence(root, directory, manifest):
    for name, expected in manifest['evidence_sha256'].items():
        _require(_sha(_read(root, directory + '/' + name)), expected,
                 'historical numerical evidence changed: ' + name)


def verify_transition(root, spec):
    """Explicit pinned review input for local tests; CI uses only PIN below."""
    root = Path(root).resolve()
    _require(Path(_git(root, 'rev-parse', '--show-toplevel').decode().strip()), root,
             'repository root required')
    for rev in (spec.tested_head, spec.historical_release_head, spec.historical_matched_head):
        _git(root, 'cat-file', '-e', rev + '^{commit}')
    # Compare ALL tracked source and dependency paths against the tested head.
    # Both staged and unstaged working-tree changes are included.
    changed = frozenset(x.decode('utf-8') for x in _git(
        root, 'diff', '--name-only', '--no-renames', '-z', spec.tested_head, '--').split(b'\0') if x)
    # Two explicitly enumerated trees only: UI migration alone, or the same
    # migration plus the complete reviewed core hotpath bundle. No BR module,
    # learning, UI/lockfile change or arbitrary numerical source is permitted.
    core = frozenset(spec.solver_sha256)
    if core and core != CORE_FILES:
        raise ValueError('incomplete reviewed core pin set')
    solver_changed = changed - MIGRATION_FILES
    if changed != MIGRATION_FILES and (not core or changed != MIGRATION_FILES | core):
        raise ValueError('unexpected change outside exact evidence migration or complete core bundle')
    if solver_changed:
        for name in sorted(core):
            before, after = spec.solver_sha256[name]
            _require(_sha(_at(root, spec.tested_head, name)), before, 'core preimage differs: ' + name)
            _require(_sha(_read(root, name)), after, 'core candidate differs: ' + name)
            _git(root, 'ls-files', '--error-unmatch', '--', name)
            # Preserve file mode as well as bytes. Refuse index symlinks.
            old_mode = _git(root, 'ls-tree', spec.tested_head, '--', name).split()[0]
            staged_mode = _git(root, 'ls-files', '-s', '--', name).split()[0]
            _require(staged_mode, old_mode, 'core file mode differs: ' + name)
            if old_mode not in (b'100644', b'100755'):
                raise ValueError('regular core file required')
            actual_mode = b'100755' if (root / name).stat().st_mode & 0o100 else b'100644'
            _require(actual_mode, old_mode, 'core working-tree mode differs: ' + name)
    if _git(root, 'ls-files', '--others', '--exclude-standard', '-z'):
        raise ValueError('untracked files outside reviewed tree')
    for name in MIGRATION_FILES:
        _read(root, name)
        _git(root, 'ls-files', '--error-unmatch', '--', name)
    _require(frozenset(spec.workflow_sha256), MIGRATION_FILES - {
        'gto/release/verify_ui_transition.py', 'tests/test_ui_transition.py'}, 'migration workflow coverage')
    for name, expected in spec.workflow_sha256.items():
        _require(_sha(_read(root, name)), expected, 'migration workflow changed: ' + name)
    for name, expected in spec.ui_sha256.items():
        _require(_sha(_read(root, name)), expected, 'tested UI source changed: ' + name)
        _require(_sha(_at(root, spec.tested_head, name)), expected, 'tested UI source pin differs: ' + name)
    release = _manifest(root, RELEASE, spec.release_manifest_blob)
    matched = _manifest(root, MATCHED, spec.matched_manifest_blob)
    # Require old manifests to match the actual pre-transition repository too.
    for name, blob in ((RELEASE, spec.release_manifest_blob), (MATCHED, spec.matched_manifest_blob)):
        _require(_blob(_at(root, spec.historical_release_head, name + '/manifest.json')), blob,
                 'historical manifest origin differs: ' + name)
    if core.intersection(release['source_sha256']) or core.intersection(matched['source_sha256']):
        raise ValueError('core bundle overlaps historical evidence source')
    _evidence(root, RELEASE, release)
    _evidence(root, MATCHED, matched)
    release_changes = RELEASE_UI | frozenset(spec.workflow_sha256)
    for name, expected in release['source_sha256'].items():
        actual = _sha(_read(root, name))
        if actual == expected:
            continue
        if name not in release_changes:
            raise ValueError('historical release source changed: ' + name)
        _require(_sha(_at(root, spec.historical_release_head, name)), expected,
                 'historical release source origin differs: ' + name)
        _require(actual, (spec.workflow_sha256 if name in spec.workflow_sha256 else spec.ui_sha256)[name],
                 'unreviewed release transition: ' + name)
    for name, expected in matched['source_sha256'].items():
        actual = _sha(_read(root, name))
        if actual == expected:
            continue
        if name not in MATCHED_UI:
            raise ValueError('historical matched numerical source changed: ' + name)
        _require(_sha(_at(root, spec.historical_matched_head, name)), expected,
                 'historical matched source origin differs: ' + name)
        _require(actual, spec.ui_sha256[name], 'unreviewed matched UI transition: ' + name)
    _require(release['formal_acceptance_before_after'], [0, 0], 'old formal status changed')
    _require(release['ordinary_catalog_added'], 0, 'old catalog status changed')
    return {'historical_evidence_preserved': True, 'reviewed_ui_source_match': True,
            'formal_pass': False, 'ordinary_registry_admission': False,
            'tested_head': spec.tested_head, 'migration_paths': sorted(MIGRATION_FILES),
            'solver_candidate_paths': sorted(solver_changed),
            'solver_candidate_bytes_match': bool(solver_changed),
            'solver_quality_verified': False}


def verify():
    result = verify_transition(Path(__file__).resolve().parents[2], PIN)
    print('PASS historical evidence + exact reviewed UI transition/core identity; no strategy promotion')
    return result


if __name__ == '__main__':
    verify()
