"""One reviewed UI-only evidence transition; never a strategy certificate.

The old numerical evidence and verifier remain unchanged. Exact UI evidence
is bound to the previously tested source tree, with only the four enumerated
migration paths, the exact five-file hotpath bundle, or the exact full candidate blob set in addition. Future source changes need new evidence;
no automatic updates of pins and no training or registry writes.
"""
import hashlib
import json
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from gto.release import candidate_bundle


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
    candidate_blobs: dict = field(default_factory=dict)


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
    candidate_blobs={
        'gto/qualification/residual_eval/test_river_rank_recovery.py': 'a0da340740ef176aa91d11f0c8001064f0ec8203',
        'gto/qualification/residual_eval/river_rank_recovery.py': '1d0096b413024481b61dcd489051f99cac2309a4',
        'gto/qualification/residual_eval/test_rank_population.py': '568048e39e312735ee0f3391f35c026314db2079',
        'gto/qualification/residual_eval/rank_population.py': '919d0f9115e9148cc9b297f9d07c37f26805de95',
        'gto/qualification/residual_eval/rank_population.cc': '1a39f7810e90dda89bd98de13f171415bd932bb7',
        'gto/qualification/residual_eval/pair_complement.py': '8b1adfddffb8135c8f6d0a49a75d3ba4237ea14c',
        'gto/qualification/residual_eval/test_pair_orbit_credit.py': 'd77d3013e0b742db061a4857b59779fa096d1125',
        'gto/qualification/residual_eval/pair_orbit_credit.py': '6024401def27314773bb8eff05d6b0cecf735561',
        'gto/qualification/residual_eval/test_residual_confidence.py': 'bbb2498f8bf683e30ead2274865bf23167ec6cea',
        'gto/qualification/residual_eval/test_board_complement.py': 'ec32533c7b9fa4e6297e002a5eb4b5fe9a29e03a',
        'gto/qualification/residual_eval/board_complement.py': '9742bb058f96abd0cb7b6cf4236743ae979914f8',
        'gto/qualification/residual_eval/orbit_rank_oracle.py': '3b841426a4730db1f287109758a78edbe3a2b7fb',
        'gto/qualification/residual_eval/test_suit_orbit_rank.py': 'df1f325e4631d0ea05c2e1d3a35c9b7c52264b3f',
        'gto/qualification/residual_eval/suit_orbit_rank.py': '454285373a74a3e8b54fa07d03b195e4ae4c8f98',
        'gto/qualification/residual_eval/test_residual_rollout.py': '6a4158772400bbefc487f1e6ca4bbc41ebfd5600',
        'gto/qualification/residual_eval/forced_runout.py': '6436410c98acc2550b54d430a341ff1232e6375f',
        'gto/qualification/residual_eval/test_forced_runout.py': '8bf5d28adbae700fe596774da7c5446614cd76e8',
        'gto/qualification/residual_eval/native_rank_order.py': '695a72011b49562a32c756b4347aee3d74dd4484',
        'gto/qualification/residual_eval/test_native_rank_order.py': 'e0a8c378d42ed3980bd3b9ae4dd33d5cf18855d6',
        'gto/qualification/residual_eval/board_shard_driver.py': '4511e1c4ab13949e90709e5e2c9270944c73ce09',
        'gto/qualification/residual_eval/test_board_shard_driver.py': 'ddf6798e43b42594058519b650f4de5a01880e7a',
        'gto/qualification/residual_eval/board_shard_stream.py': 'f3b07dfec70dcda2af3b3f4f98c6b52a2bcf59ea',
        'gto/qualification/residual_eval/test_board_shard_stream.py': '4b6cbb11856e2cd59de3aa072792ba040b96a193',
        'gto/qualification/residual_eval/test_allin_integer_kernel.py': '204a2ff0cd4cb9163149344da69c4ed0002f5fd6',
        'gto/qualification/residual_eval/allin_integer_kernel.py': '7a31055a365370e3607dd48231ca65f029c48197',
        'gto/qualification/residual_eval/test_board_shard_contract.py': '6a1b76740d26f68249a53d112ff6b65efb9b81ec',
        'gto/qualification/residual_eval/board_shard_contract.py': '8e6ba1f01195e8e59c2b898cdf73cc67cbfe2a89',
        'gto/qualification/residual_eval/test_allin_board_batch.py': '9140aab62c8ecaae7821f5471fc43029ce67bdef',
        'gto/qualification/residual_eval/allin_board_batch.py': '7264abce9d15c0f48999465c8ce56dc35fc446f8',
        'gto/qualification/residual_eval/test_allin_board_math.py': '738a3782f800b7c8aaa7e54633b71d182e377487',
        'gto/qualification/residual_eval/allin_board_math.py': 'e1e9c98adab3b3758dfcbc84b6b3e9b5aafd0302',
        'gto/qualification/residual_eval/test_native_continuation_tree.py': 'e344b016c1ddbdd1c3b45585b63caf6b5e3f1951',
        'gto/qualification/residual_eval/native_continuation_tree.py': '4bcdb965077ebea35d601b7482cf9042569cca91',
        'gto/qualification/residual_eval/test_continuation_tree.py': '45f671d7d4c03831c4c5356a1427c95fa8694ed4',
        'gto/qualification/residual_eval/continuation_tree.py': 'd84872de0536bd4e06b70ad0877d4f8da072e48e',
        'gto/qualification/residual_eval/test_certified_partition.py': '088cc3687d7ea7471f08332c0a5c763c44291fed',
        'gto/qualification/residual_eval/certified_partition.py': '35eccb4de9456ec70dcf9b0a24cdd5b6e1ed7b62',
        'gto/qualification/residual_eval/test_frontier_deadline.py': 'a32510c137bbf086ecf51666a733ca2b316bdcea',
        'gto/qualification/residual_eval/test_frontier_fold.py': 'e9294040081a72a5efc87ae4d42b63c355e44a9d',
        'gto/qualification/residual_eval/frontier_fold.py': '35b8d4ecb212d36c1bd7882afe0f074a3907d48a',
        'gto/qualification/residual_eval/test_frontier_fold_math.py': 'fe46204ff749d52769b8baf4dcbb22b3b9f80ffa',
        'gto/qualification/residual_eval/frontier_fold_math.py': '812695c167cb363d1413f1a86028fd7078a674ae',
        'gto/qualification/residual_eval/test_estimator_plan.py': 'a8cdee28ec07b0770e5540d1557fcd8307fd2894',
        'gto/qualification/residual_eval/estimator_plan.py': '324c423f3b9bd922b339364c0dbd80f1c466d653',
        'gto/qualification/residual_eval/test_nonfold_partition.py': '2bcf3f4060d6abec9619cdc054528a7b18f1fdfc',
        'gto/qualification/residual_eval/nonfold_partition.py': 'cdb6279b2c13d409b5111ccaf1076878012ce179',
        'gto/qualification/residual_eval/test_nonfold_pipeline.py': 'dc955c415fed0bb4f4ef570128ef7a418e8d1c12',
        'gto/qualification/residual_eval/nonfold_prepared.py': '8f49b0cd74123b51e4ade89ab7e8de056a18897e',
        'gto/qualification/residual_eval/test_nonfold_expectation.py': 'ee6ec658f412a48095d42bfefdef440b14dc6e8a',
        'gto/qualification/residual_eval/nonfold_expectation.py': '1537763602588120031489c87328223961b9aabc',
        'gto/qualification/test_multiplayer_sparse_bridge.py': '23f2f84a3152f2cbb93093f193c9043c44ec1e34',
        'gto/qualification/multiplayer_eval_contract.py': 'fce3b18186d369d0c7033e3d6ff29ba6b2376dae',
        'gto/qualification/test_native_exact_witness.py': 'e9bfbbf23cd86e880dec2188fac744b84e4500c7',
        'gto/qualification/native_exact_witness.py': '1fc26fea19370d348a3bb7a4c9d128e23a97d28c',
        'gto/qualification/residual_eval/test_nonfold_numeric_bridge.py': '52c5fb05e9854385995ca69613140b1fae9986be',
        'gto/qualification/nonterminal_live_eval.py': '44a79153d2ee896ba6137465f7d87deb06121e01',
        'gto/qualification/residual_eval/test_rational_wire.py': '4efd227ca2c5cc1c5f4606bdb32294c02a28e23e',
        'gto/qualification/residual_eval/rational_wire.py': 'dddfb558d020ad293db56806935d51ca36b3a28a',
        'gto/qualification/residual_eval/test_wire.py': '5f02f90ea9f549ce30126ecc85f5e51227515026',
        'gto/qualification/residual_eval/wire.py': '3f07fbb334dd2d9833dc14bf3d9daf9aeb236f28',
        'gto/qualification/residual_eval/failure_diagnostic.py': '807e25734592f7fec7eee298fb45a34b2a5e7ce4',
        'gto/qualification/residual_eval/test_entry.py': 'ba17dfbd3d61c7068d06ce4f90868b6fcd68ba19',
        'gto/qualification/approved_nonterminal_eval.py': '671f64e5c5bb0f7dc00809b4122e69ada2ba938f',
        '.github/workflows/gto-native-qualification.yml': '2cb0d3f306137857ad8c2e2644de23ab7b5c3d2c',
        'gto/qualification/frozen_all_action_ev.py': 'a06eca465137f8ee2823d63b59fdf2eada459b24',
        'gto/qualification/frozen_original_eval.py': 'cd0307a04980e63a0d916e29af207b6ee420b294',
        'gto/qualification/nonterminal_ev.py': '002a6b3c4e249374b698219c5a450025bf7a5eaa',
        'gto/qualification/residual_eval/blocked_cdf.py': '9f0e659626f689c84d4f68a14ec38d0476db92da',
        'gto/qualification/residual_eval/entry.py': '198f10c3aeb3f4d11650d71793ee431cdb7a087f',
        'gto/qualification/residual_eval/fold_rb_weights.py': '16ab1922daeaee3ea3f677d649f5a42b78772f07',
        'gto/qualification/residual_eval/live.py': '4557bb87def4bfaebbb8f143f69f42827aaf2d7c',
        'gto/qualification/residual_eval/raise_plan.py': 'c0b47b13a16c7a64e766a34a0f0c2febb8cadd63',
        'gto/qualification/residual_eval/remote.py': 'ef40e77e66682e431dec2eab7a6ba973327424ea',
        'gto/qualification/residual_eval/residual_confidence.py': 'fa6bae1741bf906ec0f6373718ec3b4363936602',
        'gto/qualification/residual_eval/residual_mixture.py': 'ca4632c6fbb49b5f55fabc330685c2f2b0bb5165',
        'gto/qualification/residual_eval/residual_pipeline.py': 'ef63b45597903cbe4aedec255026e8f7d5a132db',
        'gto/qualification/residual_eval/residual_rollout.py': '1e09875b1e2197ad4647511d4edae64765e99beb',
        'gto/qualification/residual_eval/test_blocked_cdf.py': 'a8672d49f03cd21af973284f1c683916ad869cd8',
        'gto/qualification/residual_eval/test_fold_rb_contract.py': '344532812845ad8d28264b9cfe39cfb33f6d61df',
        'gto/qualification/residual_eval/test_fold_rb_weights.py': 'e49ae2fff52b8a77d2c5cd2f708e300ac01968d0',
        'gto/qualification/residual_eval/test_raise_plan.py': 'a6dc6af58e66efb2335cd1b131bdf2724a6c6a8a',
        'gto/qualification/residual_eval/test_live.py': 'e57a4a454c98a60b44768ed8d8196fae677f5381',
        'gto/qualification/residual_eval/test_remote.py': '4d92eb0f29d3204a47fc0cf2bbfa6479d9551cf8',
        'gto/release/candidate_bundle.py': '81029e7651899902784423133f09adc937f79cb6',
        'gto/release/test_candidate_bundle.py': 'e6473aaffff9df1325f4e53c58ba9eafc61223f6',
        'gto/qualification/residual_eval/street_terminal_credit.py': 'e15c79b7dfa9206db9eca3c2f78c8a44222185f0',
        'gto/qualification/residual_eval/test_street_terminal_credit.py': '5f9a357961db2f38b0d1263b977baf61e142e028',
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
    candidate=frozenset(spec.candidate_blobs)
    full_candidate=bool(candidate) and changed==MIGRATION_FILES|candidate
    if full_candidate:
        candidate_bundle.verify(root,spec.tested_head,changed,MIGRATION_FILES,spec.candidate_blobs)
    elif changed != MIGRATION_FILES and (not core or changed != MIGRATION_FILES | core):
        raise ValueError('unexpected change outside exact evidence migration or complete core bundle')
    if solver_changed and not full_candidate:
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
    if (core|candidate).intersection(release['source_sha256']) or (core|candidate).intersection(matched['source_sha256']):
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
            'full_candidate_blob_match': full_candidate,
            'solver_quality_verified': False}


def verify():
    result = verify_transition(Path(__file__).resolve().parents[2], PIN)
    print('PASS historical evidence + exact reviewed UI transition/core identity; no strategy promotion')
    return result


if __name__ == '__main__':
    verify()
