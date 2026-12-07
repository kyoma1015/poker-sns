# PR120 承認済みDraft保存ゲート

基点262f0ee5a16c292c8efd1dbd02ac2f2efc544ddf。ownerが2026-12-06に未公開Draft release `gto-pr120-checkpoints-20261205`、各seed512MiB/合計1GiB、0円を承認。A1〜A7の正式仕様とは区別。

新規Draft id470806129を作成、他release変更なし。Cloud headerless APIは200/core rate15000でproxy認証注入の可能性があり、匿名証明にできない。GitHub-hostedで独立no-proxy/no-auth/rate60＋public200/Draft404を確認。正規の同repo一時tokenを専用push-only jobで利用し、無害probe148bytesのupload201/download200/SHA、匿名release/asset API/browser全404を実確認。Cloud downloadもSHA一致。Cloud uploadは標準2経路とも401であり未解消。probe以外の研究データ転送0。

全方策fallback込み独立snapshot、隔離復元、実workspace headroomが学習前の依存条件。5 focused gate tests PASS。無料standard runner/公開Python3.12.14-Debian imageで保護済み4binaryの厳密再build可否を測るpreflightを追加。SHA置換や旧source guard回避をせず、違えば停止。詳細と実応答: `docs/qa/approved-snapshot-20261206/README.md`。CI結果と後続receiptはGitHubへ保存する。

初回版scope、正式受入0/12、RFI0/3bet0、EV正式0、完全native上界UNKNOWNは不変。現ローカル約46MiB、外部保存しても空き増加と扱わない。旧LOCAL shards/全history/raw/研究8候補/HU1BB保護、ZIP/DB未回収。本番/SQL/main/公開/追加課金/削除なし。

## Full snapshot worker (next automatic CI)
Exact free-runner binary preflight passed in job 145914552834: all four protected
binary SHA identities match; 91,440,087,040 free disk bytes and 16,759,431,168 RAM
bytes were observed there. Cloud free disk remains about 47 MB; no local files
were removed. Source/build identities were reproduced, not substituted.

Implemented explicit frozen-policy graph packing with model-state whitelist,
restricted deserialization, actual Sparse native-state bytes, selected numeric
arrays and aliases, source/binary identities, RNG and frozen fallback chain.
Bundles are streamed through RAM and capped at the owner's 512 MiB per seed.
Actual download is extracted into a fresh runner directory; a separate child
has no job token, forbids original-repository reads and networking, and verifies
all arrays, fallback probes, RNG and independently published next-step hashes.
Numeric-only upload is never reported as full recovery.

Local small actual-native fixture: 2 tests PASS (27.103 s), including the frozen
Sparse fallback, Parent/slim chain, fresh-bank nextstep and isolated verifier;
5 access/budget gate tests PASS (0.076 s). Real seed snapshots have NOT yet
passed; automatic CI will materialize them and preserve immutable assets.
Formal acceptance remains 0/12, verified RFI/3bet 0/0; learning improvement and
full native upper bounds remain unmeasured by this storage implementation.

## Real materialization findings and conditional resumed learning
The first actual seed1 materialization matched every protected array SHA at
`t91/current` (200.846 CPU seconds). Packing then correctly stopped before upload:
the complete frozen graph exceeded the prototype's32MiB single-member bound.
Graph compression is now a bounded256MiB stream split into <=1MiB tar members;
whole-owner512MiB cap remains unchanged. The default graph stream uses zstd6.
Runner canonical sources are copied, leaving checkout/host cleanup paths intact.

Anonymous observations remain mandatory in dedicated neutral jobs before writes
and for ALL actual assets afterward. Removed only the redundant external query
from the numeric unit-test job: its rate-limit failure had prevented tests from
running despite the successful same-workflow neutral probe.403 remains failure,
never privacy evidence. No successful CI was manually rerun.

Conditional continuation reads actual full assets only, after BOTH baselines'
independent restore and actual-asset neutral privacy gate.30->90 pureCPU budgets,
separate setup/evaluation/save times, new selection/final catalogs/world seeds,
current versus historical explicitly separated. Before any update reserve a
conservative raw+zstd+tar+16MiB metadata bound inside the remaining per-seed and
total caps. If insufficient, save a precise zero-update STOP receipt instead.
New selected numeric state, if any, references the immutable full fallback asset;
all4/RNG/fresh-step are separately replayed before upload+SHA readback. It is not
claimed as a new standalone full-fallback bundle or formal GTO qualification.

Full-suite isolation correction: job145929139485 passed the existing numeric/
frontier/storage tests but the new fixture's second differently located pybind
Sparse library hit `type Sparse is already registered` in the same interpreter.
The fixture now runs in its own fresh Python process after the unchanged original
suite. No test is skipped or weakened. Local7PASS/26.944s includes the sharded
>1MiB graph, isolated all4/RNG/nextstep, and zero-update stop with no capacity.

## First actual full independent restore PASS
Job145932305914 at64a472ce3a416885e76754603738165635ab3d57 uploaded
seed1 asset839287870,390901760bytes,SHA20d2154b1a58c5f393186fd74bc5de07751e5da61eff5e2e732733342af99523.
Actual download SHA matched; isolated credential-free restore passed every
selected/frozen array, native Sparse complete-byte roundtrip,1305 response
witnesses, source/build, RNG and the independently published fresh-step all4SHA.
No original-repository/network access, no parent recipe/LOCAL shard read.
Creation197.204CPU,packing95.061CPU,download9.096wall,restore+validation29.541CPU/
31.880wall,child peak7627210752bytes. Validation1update is NOT adopted learning.
Actual asset anonymity for both seeds remains a separate pending neutral gate.

## Bounded XOR continuation replaces over-conservative full-copy reserve
The complete fallback makes seed1's immutable full asset390.9MB. Its remaining
owner cap cannot reserve worst-case second full arrays. Reuse the existing exact
aligned XOR/ranges/streamed decoder instead: validate an actual fitting t0 delta
before updates; every new30/90CPU batch must finish its capped XOR archive before
it can replace the selected point. An over-cap batch remains UNPUBLISHED and the
previous selected state survives. No cap expansion/deletion/raw staging.
Full independent t91 assets remain unchanged; a new optimizer delta explicitly
requires that permanent actual full fallback asset, never a parent recipe.
Regression covers cap failure with old arrays unchanged, all4/RNG restored by
unchanged stream_numeric reader, and fresh-board nextstep agreement.
Finite NC diagnostics are explicitly the uncompleted support kernel, separate
from the completed native-policy digest/EV; they are not same-digest native NC
certificates. Native final/selection seeds remain disjoint.

## Both full snapshots independently restored
Seed2 job145934400988 PASS: asset839310503,422051840bytes,
SHAc3a5e85047f20e192b3ced99dd7020ba391d4977676bc2bd4792cb69f5fb6b5f.
Full arrays/Sparse raw/source/build/1355 responses/RNG/fresh all4 nextstep exact,
zero original/network reads; restore21.993CPU/24.114wall,peak7420588032bytes.
Both full snapshot bytes812953600 (probe148 extra), below1GiB and each512MiB.

Post-neutral job145936253900's privileged metadata listing failed403 with its
contents:read token. This independently confirms read-only integration cannot
see this Draft. Actual anonymous asset checks had not run: not a privacy PASS.
An observer contents:write proposal was rejected by automatic approval review;
that permission was NOT added. Observers remain contents:read and receive only
asset ID/name/size/SHA/URL through existing approved storage-job outputs. The
separate learning writer job was removed; continuation and upload occur inside
the existing approved snapshot storage job. No new writer role/account/SSO/
organization grant/token export/release publication is added.

A local stop-guard fixture caught an accidental `forbid` variable in main's
learning entry while adding verification-only isolation.62843e8 is not reported
as all-tests-pass. The entry is corrected before actual learning; the original
full assets/restore PASS are independent of that optional learning code.

## 2026-12-07 actual privacy gate and first resumed learning
Job146389761095 freshly proved BOTH actual baseline asset API/browser404,
public200/core60/no-auth/no-cookie/no-proxy. Permission-safe output forwarding
replaces privileged observer metadata queries. Original approved storage roles
only; final observer remains read-only.

Actual first seed1 learning reached95.580919CPU/14updates; selection-only kernel
NC4.698565->4.148651BB, stage30also improved. Final print then raised duplicate
seed TypeError AFTER the local report was written, before parent publication.
New numeric shards from that failed CI trial are NOT recovered or claimed as
persisted; the immutable original t91 full snapshot remains protected. Failure
phases are recorded separately. Logging now merges fields safely (focused
regression7PASS/.120s); parent can preserve a completed valid report/checkpoint
with separate replay even after a child exception, while retaining FAIL status.
New final catalog/world seeds use202612070200/0400+seed; prior final seeds are
not reused for selection. Time/RSS stop keeps the previous completed point.

## 2026-12-07 durable learning and quality outcome
Both storage jobs146394196037/146396431991 and read-only final observer
146397952443 SUCCESS. Pure93.689CPU/16updates historical and34.319CPU/6updates
current; second seed stopped before90CPU at its development gate. New actual
XOR assets843845697/843857948 are71434240/55971840bytes, all4/RNG/nextstep replay
PASS and actual readback SHA exact. Reports/frequencies also privately preserved;
all8 real data assets anonymously404. No formal registry entry or publication.

Independent final uncompleted-kernel NC5.300663->4.708326 /4.792843->4.785633BB.
Native paired EV99.9% -.059240[-4.017872,3.899391] /
-.160497[-4.227371,3.906378]: no significant improvement. Fullnative absolute
BR/NC/error boundsUNKNOWN; formal0/12/RFI0/3bet0/EVprecision0 unchanged.
Learner peaks10,348,216,320 /8,525,840,384bytes; free16GB-class runner supports
this measured workload, Cloud8GiB does not safely cover the first. Actual public
fullsuite254PASS/142.085s plus isolated2PASS/15.025s; new tiny logging tests passed.

Explicit existing-point recovery now downloads actual remote delta/report/source
and replays in isolation without new learning/reselection. The exact tiny source
is stored once within the same owner cap; observer stays read-only and all source
assets also receive anonymous denial checks. Recovery instructions,12condition
critical path and resource/uncertainty limits are in RECOVERY_AND_RELEASE_PATH.md.
Actual full native quality and full-release resource feasibility remain BLOCKED.
