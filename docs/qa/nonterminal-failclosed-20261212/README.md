# PR120 nonterminal pre-approval fail-closed repair

Audited and latest remote base:132695c88b524ff3b145270f02a8392636c6bcab, OPEN/Draft.
The audit issue was present, not already fixed. Original code could collect6
UNIT_FAILED rows and return parent_array_rng_verified=true. That parent-only
witness did not establish child integrity. No original snapshot/evaluation was
started to reproduce it: fresh fork fixtures inject array/RNG/digest failures.

## Changes

nonterminal_live_eval.checked_integrity wraps both pre/post child verifiers and
policy digest checks. False verifier return is a failure too. Child sends the
fixed INTEGRITY_FAILURE status and PRE_EVALUATION/POST_EVALUATION phase, no raw
exception or private values. Post-check runs in finally, including evaluation
error/timeout paths. Parent validates each received result BEFORE appending or
launching another unit; integrity failure raises IntegrityFailure immediately.
No successful seed receipt or parent_array_rng_verified flag is returned then.
Unexpected failed/protocol replies also stop rather than being accumulated.

approved_nonterminal_eval calls require_publishable BEFORE printing the
APPROVED_NONTERMINAL marker. This independently rejects incomplete/unverified or
failed child receipts even if a substituted restore/evaluator tried returning
one. CLI integrity failure emits only NONTERMINAL_ABORT seed/status/fixed phase
and exits2. Old READ/LEARNING variables, authorization scope and dispatcher are
unchanged. New12unit/48cell evaluation remains UNEXECUTED pending explicit newSHA
approval. No successful52unit or original1014Jam/Fold cells were repeated.

Timeouts (hard or pre-normalization), memory stops and truezero reach are separate
statuses, never relabeled integrity failure or precision success. Normal6verified
units can complete. A timed diagnostic receipt is not full cell coverage.

## Independent residual mass, no complement substitution

nonterminal_ev.enclose adds every frontier leaf's own/opponent-card-removal mass
using weighted_mass, independently of terminal_mass. It checks exact rational
terminal_mass+frontier_mass==original positive reach BEFORE normalizing.
Published aggregate includes reach_mass, resolved_mass, residual_mass and
mass_partition_verified. Child and approved-log boundary independently check
resolved_mass+residual_mass==1 as Fractions for each positive-reach cell.
Zero reach has normalized masses null, not an invented conditional probability.
Per-leaf parts/holes/range weights/arrays remain internal, never in approved logs.
This certifies partition arithmetic, not complete NLH BR or EV precision.

## Evidence

Related36tests PASS34.136s (11new tests at that stage plus existing related25).
Final new test module12tests PASS0.070s after adding aggregate CLI abort test.
Array and RNG actual fixture states and digest failures are injected before and
after evaluation: parent launches exactly1unit, no approved marker. A normal
fixture completes6units and emits1approved aggregate. False-return verification,
forged failed receipts, hard/soft timeouts and zero reach are covered separately.

Independent mass fixture has absolute terminal2 and frontier3 with total5,
reporting2/5+3/5 exactly. Changing frontier to4 or terminal to1 is rejected,
proving residual is not synthesized as1-resolved. Aggregate mass tampering also
fails. All fixtures are NEW and not original-policy precision measurements.
Normal CI adds12tests to367 (expected379, actual result recorded in PR).

Exact final focused command:
OPENBLAS_NUM_THREADS=1 PYTHONPATH=/tmp/pr120-reconciled python -B -m unittest gto.qualification.test_nonterminal_fail_closed -v

Protected assets/snapshots/rawJSON/oldZIP/DB unchanged. New actual restore,
private release reads, strategy learning, asset writes, repo variable edits,
workflow dispatch/rerun, production/SQL/main/deploy/force operations:0.
Normal CI runs only automatically for the NEW commit. PR/release stay Draft.
Formal0/12,RFI0,3bet0,formalEV0. No changed acceptance criteria or A1–A7 adoption.
