# PR120 承認済みDraft保存ゲート

基点262f0ee5a16c292c8efd1dbd02ac2f2efc544ddf。ownerが2026-12-06に未公開Draft release `gto-pr120-checkpoints-20261205`、各seed512MiB/合計1GiB、0円を承認。A1〜A7の正式仕様とは区別。

新規Draft id470806129を作成、他release変更なし。Cloud headerless APIは200/core rate15000でproxy認証注入の可能性があり、匿名証明にできない。asset0、研究データ転送なし。既存GitHub-hosted qualification CIで独立のno-proxy/no-auth/rate60＋public200/Draft拒否を確認する実コードを追加。proxyを解除・保護回避しない。

実probeのupload/download/SHA/匿名asset拒否、全方策fallback込み独立snapshot、隔離復元、実workspace headroomが学習前の依存条件。4 focused gate tests PASS。詳細と実応答: `docs/qa/approved-snapshot-20261206/README.md`。CI結果と後続receiptはGitHubへ保存する。

初回版scope、正式受入0/12、RFI0/3bet0、EV正式0、完全native上界UNKNOWNは不変。現ローカル約46MiB、外部保存しても空き増加と扱わない。旧LOCAL shards/全history/raw/研究8候補/HU1BB保護、ZIP/DB未回収。本番/SQL/main/公開/追加課金/削除なし。
