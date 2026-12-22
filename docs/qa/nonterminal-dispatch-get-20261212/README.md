# GET-only dispatch constructor correction

Base: e8dc0cffe743adc33bc1cf8706eed96863b87c8d. Failed dedicated run:
https://github.com/kyoma1015/poker-sns/actions/runs/48942596817
Both seeds stopped before restore: write transport initializer required push.
No policy cells were evaluated. New evaluation requires separate approval of the
new complete commit SHA; the old approved variable is not changed or reused.

## Minimal change and acceptance
Only ExactDraftGET constructor is separated from write-capable Transport.
Existing push path is preserved. workflow_dispatch requires dedicated repo/ref,
40 lowercase hex SHA, exact NONTERMINAL approval, nonmatching READ/LEARNING
approvals, and a token. Upper nonterminal authorize is unchanged. Write transport
and old evaluation/learning entrypoints remain unchanged. Exact 36-asset allowlist,
GET-only requests, mutation refusal, safe redirect and credential rules remain.

## Regression evidence
New test_dispatch_get_gate: 9 PASS in 0.014s.
Existing test_exact_draft_get: 4 PASS in 0.010s (targeted dependency regression).
Commands:
```
PYTHONPATH=/tmp/pr120-reconciled OPENBLAS_NUM_THREADS=1 python -B -m unittest gto.qualification.test_dispatch_get_gate -v
PYTHONPATH=/tmp/pr120-reconciled OPENBLAS_NUM_THREADS=1 python -B -m unittest gto.qualification.test_exact_draft_get -v
```
Actual workflow evaluate.if -> actual authorize -> actual ReadOnlyTransport ->
actual inherited metadata -> actual inventory_guard, both seeds and both allowed
events, with only HTTP opener mocked. One metadata mock GET, zero asset GETs or
writes. Negative events/SHA/ref/repo/conflicts and changed inventory are rejected.
The real remote GET/restore/native evaluation has NOT been retried or proved by
this mock regression. New module is added to ordinary qualification CI.

## Downstream initialization audit
Reviewed latest_frozen_receipt.evaluate -> frozen_original_eval.restore_and_evaluate
-> snapshot_learning.restore_parents, frozen_snapshot.Loader, shared_snapshot,
standalone_numeric, stream_numeric, snapshot_build_preflight and nonterminal live
and plan. No event/push checks or credential Transport construction there.
The remaining push-only checks are old approved_readonly_eval.authorize and write
snapshot_worker.Transport.__init__, neither invoked by the corrected constructor.
The credential-free offline environment, array/RNG/digest proof, final inventory
guard and staged publication remain unchanged.

## Scope
No evaluation dispatch, approval variable changes, learning, asset writes, old52,
Jam/Fold recalculation, successful CI manual reruns, production/SQL/main/deploy,
fees or force push. Existing snapshots and isolated B/C/D candidates preserved.
Formal acceptance 0/12, formal RFI/3bet 0 each, formal EV precision 0.
