# PR120 reconciliation — 2026-12-11

Dedicated remote input8cc43b2fd680ceb2d6f537b283ebd6f5bf7e769e and isolated
69170751eae679678ef93abfe2d5efd484f60abc (six commits ahead) are both retained.
Local B/C/D changes were first committed asfe87fad6081f6708a2e5fa4a7d9e1b8956455f02.
Byte-identical Git tree4eec406893cd53da75dd6e6761c046eb7038e912 is preserved at
remote commitd6b12a6ef5a6138dbd716ffeff7bc663d64e7a61, branch
codex/pr120-bcd-preserved-api-20261211.24files/534236bytes, no checkpoint deletion.
The24 changed paths do not overlap the171-commit dedicated input or six isolated
commits; the combined tree retains all of them, not a reconstruction of old work.

Available Cloud disk~31MB. Large Git pack operations were stopped before changing
remote refs. Automatic approval rejected normal fetch because disk exhaustion
could damage the workspace. No alternate fetch/force/cleanup was used; small
Git Data API blobs/trees and a normal fast-forward ref update are the safe
alternative. API preservation tree SHA matches the local committed tree exactly.
An isolated source overlay holds381925bytes of remote changes plus B/C/D; the
original workspace and old raw/untracked artifacts remain untouched.

Code retained from B/C/D:
- SparseJoint active_rows opt-in exact nonzero-owner-CF/own-parent-closure rows,
  retroactive lazy averaging; default remains off. No on-policy sampling retry.
  Existing9max same20k row cap gate:74old updates versus238/233active updates in
  ~30CPU seconds,4944/4837rows. This is computation/finite-gate evidence, not
  full52 multiway quality certification. Old snapshot source/build must still
  match; no hash rewrite or unsupported migration.
- Native frontier uncertainty uses shared-infoset error BR after hidden chance/
  opponent reach integration; outward rational-to-float excess is included.
  Small declared native game4BB component sum→2BB joint bound, not HU50 full
  native upper. native_size_cost covers99root actions/first responses, no error
  upper inferred from cost or physical stack cap.
- Private-vector EV-only joint numerator/denominator path, fixed-digest batch
  accumulator and exact conditional-law oracle. Zero own reach remains null;
  ratio-of-joint-moments is not average-of-conditional-board values. Floating/
  PRNG/allnative/action-abstraction gaps remain explicit. No evaluator hooked
  into the running fixed plan, no new private asset read or training.

Normal-chat implementation verified and retained:
paired_native_br, direct_regret_br, planned_jam_ev, fixed_action_ev,
fixed_eval_plan, fixed_eval_aggregate. Isolated direct/aggregate code is retained
unchanged. Clairvoyant envelopes are conservative relaxations with full native
formal certificate UNKNOWN. The aggregate keeps original run/head/plan pins and
rejects duplicate unit/job receipts; no rewritten plan or re-counted prior cells.

Running fixed evaluation48682735893 belongs to the other development lane.
We did NOT cancel/restart/rerun it, modify approved-SHA variables, alter its
workflow concurrency group or regenerate its samples.12/12privacy/36asset denial
and60/1014Jam proposal cells are owner-provided progress, not independently
recomputed here and not formal quality PASS. That lane owns aggregation/audit.
Both private read and learning workflows are SHA-gated; this reconciliation
commit does not grant their new head authorization. Observer remains read-only.

Tests against isolated combined source:
QUALIFICATION_BUILD=/tmp/native-qualification OPENBLAS_NUM_THREADS=1
PYTHONPATH=/tmp/pr120-reconciled python -B -m unittest
  gto.qualification.test_completed_vector
  gto.qualification.test_conditional_ev
  gto.qualification.test_native_frontier_intervals
  gto.qualification.test_frontier_composition
  gto.qualification.test_multiplayer_expanded
  gto.qualification.test_native_size_cost
  gto.qualification.test_paired_native_br
  gto.qualification.test_direct_regret_br
  gto.qualification.test_planned_jam_ev
  gto.qualification.test_fixed_eval_aggregate
=>59PASS24.218s.
Credential-free child with PATH/QUALIFICATION_BUILD/OPENBLAS_NUM_THREADS/PYTHONPATH
only: test_fixed_eval_program + test_conditional_action_envelope =>10PASS2.008s.
An initial overlay attempt lacked workflow YAML and inherited credentials; its
one missing-fixture error and expected guard error were corrected, not disabled.
These are independent fixtures/regressions, not repeated actual52-unit evaluation.
Existing qualification regression adds only the two newly preserved test modules;
no separate duplicate private-compute workflow is added.

Formal acceptance remains0/12,RFI0/3bet0,formalEVprecision0. HU50 is not initial
release.2–9players/20stacks/allpositions/RFI+3bet/optional4bet/169EV/modes/ante/
rake/unequal stacks remain required. A1–A7 are unapproved. Root15/99support,
84omittedraises, fullchance/continuation/abstraction/reach/arithmetic upper gaps
remain UNKNOWN. No registry/public/prod/SQL/main merge/deploy/SSO/billing/asset
mutation or unauthorized learning. Latest learned accepted states stay at
capacity-quality-20261207/RESTORE.json, numeric845385356/845323782; no new policy
was generated by this reconciliation. Npm/browser QA not run; no UI changes.
