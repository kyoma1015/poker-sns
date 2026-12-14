# Residual fixed-policy integration (not a quality acceptance)

Base078df6188b774857ffb41ec997e31cdd621073ab. Original23-file MANIFEST and56
imported dependency blobs were verified. Original native binary SHA remains
b51805c9bdd56b65121c398be32cb0db54811cf511e90ecc89dde91cdec1b8a9.
The archived candidate-evidence is provenance ONLY; run the new namespace tests,
not archived candidate scripts. Full manifest/mapping is supplied alongside.

## Implemented
Existing latest_frozen_receipt -> frozen_original_eval residual_only (mutually
exclusive with old48/52/Jam/BR selectors) -> new guarded live process -> exact
residual sampling/native legal rollout -> family finite-look CI. Source/native,
parent/child array/RNG/digest checks, exact schema, no unknown raw output, one
absolute receive/decode/exit/reap deadline, seed-wide discard on any failure.
Private worker has no credential/network, CPU affinity1, parent CPU180s, per-unit
CPU180s and min(12GiB,postrestore VM+512MiB) AS ceiling, process RSS12GiB ceiling,
1GiB available reserve. Parent capture includes cleanup in900s/1MiB budget.

New remote GET->pinned36 inventory->private capture->final inventory/approval/
source checks->temporary cleanup->APPROVED_RESIDUAL only at the end. Exact-SHA
GTO_PR120_APPROVED_RESIDUAL_SHA must match; old READ/NONTERMINAL/LEARNING approvals
must differ. The new workflow is dormant; no variable is created/changed and no
evaluation is dispatched. Existing old workflows/transport entrypoints unchanged.
The existing GET methods/redirect restriction/mutation refusal are reused; new
constructor does not reenter old nonterminal or write gate.

Full169 posterior sharing/action-separated frontiers and lossless label partition
manifest validate complete unique labels/context/SHA and strict caps. No silent
cap increase or value rounding. Multi-seat adapter tests all2..9 counts and
ante/rake/sidepot/refund/unequal stacks; fixture values are NOT formal profiles.
CDF caches reuse integer distributions and card-removal rejection with resource
checks; Monte Carlo namespace/source/algorithm identity changes are explicit.

## Tests
PYTHONPATH=/tmp/pr120-reconciled OPENBLAS_NUM_THREADS=1 QUALIFICATION_BUILD=/tmp/native-qualification python -B -m unittest discover -s /tmp/pr120-reconciled/gto/qualification/residual_eval -t /tmp/pr120-reconciled -p 'test_*.py' -v
59PASS51.993s before the evidence-output-only correction; added dedicated artifact
preservation regression1PASS0.002s. All60 are included in new ordinaryCI. New CI
also reruns the required existing qualification suite automatically; no successful
CI is manually rerun. No actual frozen-policy evaluation/snapshot access/learning.

## Proposed NEXT evaluation, not executed or approved
Four new Call units across2seeds:16 requested/15 previously defined/1 known zero.
Predeclared looks64/128/256, maximum4096 requested or3840 nonzero samples.
Family error1/1000 across16 cells x3looks (99.9% confidence under fixed IID law),
empirical Bernstein, proposed halfwidth0.05BB NOT approved A7. At256 samples,
conservative preclip radius may be26.576BB; even zero sample variance gives
11.132BB. This is a variance/throughput/interval pilot, NOT expected final quality.
Hoeffding worst-case0.05BB with these16x3 declarations needs22944207 samples per
cell; do not promise that budget or extrapolate a completion date. Actual variance
and native rate are UNKNOWN. Next resource limits: processRSS12GiB, free reserve
1GiB, offline wall900s/seed,1logicalCPU=>offline<=900 core-seconds/seed excluding
outer controller/IO, unit180s, job30min/seed, independent anonymous checks70min.
Both seeds parallel at most2runner jobs. No paid/larger runner. See JSON for
individual figures. Actual CDF/approximation/full nativeBR/NashConv remainUNKNOWN.

## Preservation incident and recovery
The copied synthetic benchmark test initially retained a fixed original JSON
output path. It overwrote d_prefix_result.json with new timing metadata (not a
policy/checkpoint). Original JSON was recovered from the original tool output,
1315bytes SHA8dcc7f8b9c20afdd53ce9f04206a327902d8afe3cd3bd946e3578f93abe5e7ef,
matching the original MANIFEST exactly. The new timing version is preserved
separately (SHA36cbd80da68759cd2b39365d7233fd459b846a73e7803413adafa55deb6511ea).
The original path was atomically restored; all23 files match again. New tests
write unique temporary files, with a preservation regression. No checkpoint,
raw strategy, Git history, ZIP/DB or GitHub asset was deleted/overwritten.

External claimed incrementBR24conditions/1.97x/92.34% source ZIP was not found
in selected workspace/tmp or connected metadata search. No guessed integration.
Formal acceptance0/12, formalRFI/3bet0 each, formalEVprecision0 unchanged.

## CI portability follow-up
Synthetic native tests now load QUALIFICATION_BUILD rather than a Cloud-only
/tmp path. The mocked first-plan metadata fixture represents the saved snapshot
binary pin, independent of the runner compiler binary. Production native pin
checks remain unchanged. Related18 tests PASS6.380s; added cross-compiler metadata
fixture regression1 PASS0.007s. New ordinary CI expects481 qualification tests
plus the existing fresh-process replay2. No old successful CI is manually rerun.

The first integrated CI8a6a05e reported473 attempted tests with10 errors:8 were
synthetic256MiB peak-RSS guard hits after the older suite in the same process,
one missing Cloud-only native path and one metadata snapshot/runner binary pin
mismatch. Corrective CI runs existing420 and new61 in separate Python processes,
followed by existing replay2. No memory guard or production pin is loosened.
First CI is allowed to finish before the follow-up push; no manual cancellation
or successful-CI rerun. New SHA triggers only ordinary automatic checks.
