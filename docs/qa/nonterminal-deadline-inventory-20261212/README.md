# PR120 additional independent-audit repairs

Latest PR was6e86f14f80bf66647f9b5b3b140ae27525e0a6d2 (OPEN/Draft), not the
older audit reference132695c. Immediate child pre/post array/RNG/digest failure
abort and12regressions were ALREADY fixed by6e86f14; reused, not reimplemented.
This change closes wire deadlines, cell contracts and final-inventory commit.
A/B/C/D work was kept separate: root transport, independent cell-contract worker,
receipt worker, and read-only integration review. No solver/profile/data change.

## One absolute unit deadline

one() starts one absolute60s deadline before reserve/fork setup. Raw pipe fd is
nonblocking. Bounded4byte signed frame header+payload uses os.read/select with
remaining time; no blocking recv_bytes after poll. Negative/oversized/truncated
frames fail. JSON decoding and child exit wait also use the same deadline.
Cleanup reserves min(.2s,seconds/4) WITHIN that budget; no extra3s grace and no
unbounded join. SIGKILL/reap uses remaining budget. Inability to reap fails the
seed, never declares success. No completed reply is accepted past the deadline.
An observed integrity failure keeps priority even at the cleanup boundary.

These are Linux software deadlines, not a claim of hard real-time OS scheduling
or bounded uninterruptible kernel syscalls. No success proof substitutes for
cleanup. The outer isolated process group also uses an absolute1200s deadline,
bounded PIPE capture and bounded reap, preserving group kill on failure.

New1s wire fixtures: partial header, partial payload, slow trickle and valid reply
with a nonexiting worker all time out at about.80s including reap (cleanup inside
budget). Tests require elapsed<1.15s and no newly live multiprocessing children.
They are deliberately NEW small protocol fixtures, not original policy evaluation.
Observed fixture values are in fixtures.json. Integrity reply with stalled exit
is killed/reaped immediately and remains INTEGRITY_FAILURE.

## Independent exact cell contract

nonterminal_cell_contract.aggregate_cells is a pure independent validator, moved
from the existing checker rather than copied. Existing independent frontier mass
sum from nonterminal_ev is preserved. Positive reach requires nonnegative masses,
Fraction resolved+residual==1, ordered finite2endpoint interval, correct width,
and any supplied point inside the interval. Native exactness requires complete
terminal mass and matching EV/point interval. Caller continuation point cannot
become native-exact EV. Zero reach has null normalized mass/EV/interval/width;
timeouts/resources are UNIT states and cannot appear as cells.

Independent review found and fixed two further receipt holes before commit:
COMPLETED must contain ALL4planned labels, at child/root/stage boundaries. Stopped
units must have cells=None, never zero/partial/unverified measured cells. Optional
counts are recomputed from verified reports and must match. No quality criterion
or formal precision target was changed.

## No success before final inventory

Offline child emits NONTERMINAL_STAGED, NEVER APPROVED_NONTERMINAL. Parent captures
stdout/stderr privately, capped1MiB in RAM, no disk staging or live forwarding.
It verifies one complete stage, eight runtime/source/build-pin file hashes,
seed/digest/plan/array witnesses, all6planned units, exact cell contract and
source/native identity for completed units. Raw/unknown fields, old approved
marker, duplicate/truncated/nonfinite/failed outputs are rejected.
After evaluation, final inventory_guard MUST succeed, then authorization and
stage are rechecked. Temporary copies are cleaned BEFORE the parent alone emits
APPROVED_NONTERMINAL once, with inventory_verified_after_evaluation and captured
stdout SHA/bytes/execution commit. Thus a child success or provisional line is
not a committed success proof. Final inventory failure yields NO approved marker.
The committed receipt is NOT formal GTO qualification or precision PASS.

## Validation and scope

Related69tests PASS38.304s before the last boundary-priority regression;
final focused42tests PASS3.671s (9deadline+8cell+13inventory+12prior failclosed).
Old pre/post failure regressions are retained; normal6unit offline success now
stages data and cannot produce the authoritative marker itself.
New test modules add30tests to base379 (expected409, actual CI recorded in PR).

Final focused command:
PYTHONPATH=/tmp/pr120-reconciled OPENBLAS_NUM_THREADS=1 python -B -m unittest gto.qualification.test_nonterminal_deadline gto.qualification.test_nonterminal_cell_contract gto.qualification.test_nonterminal_inventory_commit gto.qualification.test_nonterminal_fail_closed -v

No original48cells/52units/JamFold1014 cells evaluated. No original numeric reads,
learning, snapshot/asset write, repo variable/permission changes, workflow rerun
or dispatch. Only new-commit ordinary CI is automatic. Draft and formal0/12,
RFI0/3bet0/formalEV0 and A1–A7 remain unchanged. New48cell run must wait for
explicit approval of the new COMPLETE SHA, never reuse6e86/132695 approval.
No production/SQL/main/deploy/SSO/billing/force/delete or other-line modifications.

## Follow-up: preserve post-exit/protocol failures at the deadline

Independent review AFTER the initial commit found join/trailer-generated
CHILD_EXIT_FAILED/INVALID_CHILD_REPLY could still become HARD_TIMEOUT at final
deadline handling. Do not approve/activate the initialce9ed8a commit.
The follow-up classifies a dead/nonzero worker before expiry, and preserves
ALL observed fatal replies through final deadline handling; only normal replies
become timeout. Two new boundary regressions use exit7 and extra-frame bytes at
clock1.01/deadline1 and require parent SeedEvaluationFailure.
Final focused44tests PASS3.667s. Total32new tests, final CI expected411 (base379).
Read-only independent review confirmed this residual issue resolved before
creating the follow-up commit. Wait for initial ordinary CI to finish before
ref update, without cancellation/rerun, to avoid overlapping CI.
