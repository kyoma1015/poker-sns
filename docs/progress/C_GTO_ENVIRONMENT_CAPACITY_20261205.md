# PR120 環境容量ゲート

基点7d5e55f48108328b89b1b3894297b100b9c10fcd。正式受入0/12、RFI0/3bet0、A1〜A7未承認。全初回版の目標は不変。

実装: snapshot逐次JSON読込（9max読込peak RSS約67%減、CPU約38%増）、親非依存numericの逐次shard/tar・必要field復元、checkpoint barrierのallocator release。全方策fallbackは未梱包なのでnumeric独立と全方策独立を区別。

両選択t91を4配列SHA照合して実復元。配列だけの独立zstdは139473416/138384759 bytes。残約49MBでは保存不可。Dropbox/Driveの認証読取成功・当該quota UNKNOWN。GitHub Draft assetの承認案を用意、外部実書込なし。Actions artifact読取redirect Forbidden、期限あり。ローカル実shard/未回収ZIP・DBを回収済みとしない。

17 focused regression PASS（native exact含む）。3/6/9人各2seedの復元後次step全state一致。root support15/99不変、全native絶対BR/NC上界UNKNOWN、追加戦略学習0。新CIは通常pushで起動、成功済みCI手動再実行なし。

詳細・資源表・承認用保存手順: `docs/qa/environment-capacity-20261205/README.md`。環境問題は未解消。全方策実体の安全な永続保存/readback/独立再開、全native frontier証明、同digest EV、多人品質が次工程。保存問題を解かず大規模学習はしない。本番/SQL/main/公開/課金/削除なし。
