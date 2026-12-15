# PR120 exact residual / native witness isolated candidate

Base: 7055e42525d97b24f3c73aad7d21f494fbeb7aa9. This candidate is kept off the
PR120 branch. The independent developer owns 3eef1e3139661255e2e1aa4eba0e0053e4e445d8
and protected evaluation. No approval variable, original policy, release asset,
learning step, production operation or PR120 ref is changed here.

## Acceptance criteria recorded before implementation
1. Nonfold action sum agrees with independent native enumeration, using acting
own/public observations only, exact card removal and native net settlement.
2. Failure discards samples and restores MC RNG; time/branch/step caps fail closed.
3. Native continuation witnesses use descendant terminal values, integrate hidden
worlds/opponent reach before infoset max, and explicitly exclude uniform52 proof.
4. Sparse multiplayer response reaches independent all-seat BR without changing
R/A/RNG/rows or projecting away missing actions. Tiny6/9 tests are not3bet quality.
5. Existing live/entry defaults and protected SHA are untouched. No ordinary GTO
registration, A1–A7 adoption or claim that synthetic improvement is policy quality.

## Implementation
- nonfold_expectation: public-prefix replay including flop/turn/river chance;
  exact first action expectation, optional verified continuation operator.
- nonfold_prepared: actual existing residual mixture -> native first postflop
  expansion -> existing analytic Fold spine -> existing rounding/confidence
  pipeline. Distinct opt-in `nonfold-rb-v1`; default live plan stays unchanged.
  Later Fold Rao-Blackwellization is retained, not replaced by sampled Fold.
- residual_pipeline: permits that explicit estimator identity, with the existing
  namespace/family/variance reporting. No endpoint or approval gate change.
- native_exact_witness: all-native-action finite-deck tree to settlement ->
  rational/outward continuation envelopes -> infoset BR and optional error BR.
  32 worlds /200000 world*node cap. Tree time cap is NOT a whole-call hard cap;
  caller process watchdog remains required. Full52/native upper stays UNKNOWN.
- multiplayer_eval_contract: SparseJoint fixed response -> existing independent
  finite_oracle; exact action coverage and false/mutation verifier rejection.

## Tests and measured limits
Command: QUALIFICATION_BUILD=/tmp/native-qualification
PYTHONPATH=/tmp/pr120-7055-isolated:/workspace/poker-sns OPENBLAS_NUM_THREADS=1
python -B -W error::ResourceWarning -m unittest
 gto.qualification.test_native_exact_witness
 gto.qualification.test_multiplayer_sparse_bridge
 gto.qualification.residual_eval.test_nonfold_expectation
 gto.qualification.residual_eval.test_nonfold_pipeline
Combined new tests:14 PASS,0 failures/errors/skips,CPU0.5331s,wall0.5352s,
process-lifetime peak RSS37640KiB. See validation.json for machine receipt.
Fixed-world synthetic action variance145/576 BB² ->0; CPU0.1020 ->0.1582s
(64 fixtures), so per-draw work INCREASES. No real-policy efficiency claim.
Turn/river and continuation Fold checks use independent native path enumeration.
6max tiny:63nodes/31infosets;9max tiny:511nodes/255infosets, all-seat BR connected.
These single-deck1BB fixtures do not establish normal RFI/3bet quality.

Protected24-cell evidence (12 accepted/11EV) and widths9.57–25.63BB are user
reports, NOT recomputed here. Formal0/12, verified RFI0/3bet0, formal precision0.
Full native BR/NashConv, omitted-size, fullchance and abstract/continuation uniform
error certificates are still UNKNOWN. No completion percentage is invented.

Next: review/cherry-pick this isolated candidate against the independently fixed
source, preserve distinct estimator/source/build identities, and separately
approve any protected paired cost/variance evaluation. Deploy/merge prohibited.
