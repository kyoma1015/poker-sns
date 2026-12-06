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
