# Owner-approved checkpoint preservation: access gate first

Base262f0ee5a16c292c8efd1dbd02ac2f2efc544ddf。2026-12-06 user承認: repo kyoma1015/poker-sns、新規未公開Draft release `gto-pr120-checkpoints-20261205`、各seed512MiB/合計1GiB、0円。A1〜A7の正式仕様承認とは別。正式受入0/12、RFI0/3bet0、全初回版scope不変。

## Witnessed facts and no-strategy access probe

既知HEADの8系列9自動CI全SUCCESSを読取確認、手動再実行なし。Cloudのpwd/gitは正常、初期空き48062464bytes、CPU2core/RAM8GiB。tracked差分なしから開始。既存LOCAL shards/rawJSON/全Git history保護、旧ZIP/DB未回収。

GitHub公式 [release storage/bandwidth](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) は1asset<2GiB、総量/帯域制限なし。今回のowner上限はより小さい。Billing/契約/権限設定を変更しない。認証CLIでrepo公開・push/admin表示を確認。既存release0を確認し、承認された**新規Draftのみ**作成。id470806129、target262f0ee...、draft=true/prerelease=true。

実URL: https://github.com/kyoma1015/poker-sns/releases/tag/untagged-414a415de70845751720

作成応答は `release-created.json`。初期requestとcriteriaも保存。createは成功したが、upload/downloadや独立復元の成功を意味しない。

### Important: headerless Cloud request is NOT anonymous evidence

`anonymous-release-checks.json` は当初名のまま残した**headerless観測**であり、匿名証明ではない。公開repo API200、release ID API200、tag API404、Draft画面404。ID APIは実際にdraft=true/id一致/asset0のmetadataを返した (`no-header-api-observation.json`)。

Cloud runtime networkingの仕様はプロキシによるHTTPS認証注入があることを明記する。実応答core rate limit15000も独立匿名contextとは扱えない。クライアントのAuthorization/Cookieを省くだけでは不十分。Web fetchの独立試行は「not accessible」でHTTP状態が取れず、404証拠に代用しない。**第三者への漏洩を確認した訳でも、非公開を証明した訳でもない。**

この段階では研究データもprobe assetも未転送。Python preflight assert後にprobe fileが作成されず、後続upload CLIはローカルのmissing sourceで失敗、HTTP uploadは行われていない。以後は単一のfail-closed guardにより、未確定contextを転送許可にしない。

`draft_storage_gate.py` はrelease状態/target/正確なrepo、匿名positive controlと拒否、実probe upload/download/SHA、512MiB/1GiB、完全復元の条件を要求する。数値だけの復元やupload成功をfull-policy PASSにしない。proxyがあるobserverはproxyを解除せず停止する。

## Independent neutral measurement without a new paid service

既存qualification CIのPR120/専用pushに限り、GitHub-hosted runnerでread-only observerを実行する。既存のテスト・権限contents:readを維持。

- urllibの新規requestにAuthorization/cookie/netrc/Git credentialは使用しない。
- proxy設定があれば停止し、解除・迂回しない。
- 公開repo200とrate_limit core60を確認し、Draft ID API拒否を測定。
- assetがまだ無い段階はmetadataのみ。無害なprobeの実upload/readbackとasset ID/browser URL匿名拒否が揃うまでcheckpointは転送しない。
- 外部user観測も依頼したが、CIで独立証明できれば手作業待ちにはしない。未回答を承認・試験成功とは扱わない。

4 focused unit tests PASS。新自動CIで独立観測を取得し、結果はGitHub receiptへ保存する。元のSUCCESS済みCIは手動再実行しない。

### Supported runner credential versus failed Cloud upload

独立metadata stepはGitHub-hosted job145909532426でPASS。Cloudからの `gh api` uploadと標準 `gh release upload` はどちらもuploads.github.comで401 Bad credentials、asset0を読取確認。APIのDraft作成・repo admin表示をupload認証の証明にしない。secret取得/SSO解除/credential転送はしない。

保存操作は承認された同repoのtrusted専用branch pushのみ、既存qualification workflowの別jobで正規GITHUB_TOKENを利用する。既存テストjobのcontents:readは不変。保存jobのみ必要なcontents:write、checkout persist-credentials:false、2つのguard sourceだけをsparse checkout。PR/fork/他repoからは実行しない。tokenはGitHub runnerから持ち出さず、archiveやログへ含めない。新規PAT/契約/SSO変更/他repo権限grantではない。

このjobは固定の無害probeだけを最大数百byte送る。旧assetは上書きせず、正確なrelease/tag/Draft/target、public200/rate60/Draft拒否を再確認してからupload。認証downloadの生bytes/SHAと匿名asset API/browser拒否も同runnerで測る。証明前のcheckpoint転送は依然禁止。公開repoのstandard ubuntu-latestは[無料枠](https://docs.github.com/en/billing/concepts/product-billing/github-actions)で、large/self-hosted/Actions artifact/cache保管を導入しない。

job145912042769で実probe PASS: upload201/download200、148bytes、SHA227c800350da4a82c5b92bda3bef83a0dbd515cebc31e68d544d4a35a13c7215。匿名release API/asset API/browser URLは全404、public200/core60、proxy/auth/cookieなし。asset839072629。Cloudからも同assetを148bytes/SHA一致で読戻し成功。ただしCloud upload401は未解消。0checkpoint bytes、numeric/fallback snapshot完了ではない。

### Free isolated build/workspace feasibility gate

Cloudの保存容量を増やさず、同repoの無料standard runnerで梱包・作業できるかを短いbuild gateで検証する。public Python3.12.14/Debian trixie OCI imageを使用（有料custom runner imageではない）。画像取得失敗やcompiler違いを成功扱いしない。actual disk/RAMを測り、最低2GiB freeを要求する。

`snapshot_build_preflight.py` は保護済みsource/compiler/Python/binary pinをそのまま比較し、SHAを置換して旧restore guardを回避しない。元と同じ公開SDK include pathをコンテナ内で再現してからnative/sparseをコンパイルする。これはsource layoutの再現であり、元Cloudの資格情報・環境全体のコピーではない。active/features/native/sparseの全binary SHAが合わなければ停止。学習・snapshot転送0。

GitHub-hostedでの作成時に親recipeを一度materializeすることと、保存したsnapshotの**独立復元時**に親再計算することを区別する。後者はPASSにしない。build gateが通った後でもfrozen fallbackの完全梱包/隔離復元/資源gateが別途必要であり、まだ実行済みではない。

## Remaining hard gates

1. 独立匿名metadata拒否 → harmless probe roundtrip/匿名asset拒否。
2. 選択t91/current14・historical15のnumericだけでなくfrozen fallback/全対応/source/buildをbounded streamingで梱包。親再計算/未保存LOCAL依存のない隔離restore、全4配列・応答・RNG・fresh nextstepを照合。
3. 外部保存とローカル空きは別。現在約46MiBは外部保存しても増えない。既存成果削除なしでworkspace headroomも確保してから学習を再開。
4. 安全な保存・メモリ余力が無ければ学習停止。15/99 support、84省略raise、4496node。全native絶対BR/NC・全域chance/抽象化/継続/算術/reach誤差UNKNOWN。局所.467477/22.263213BB、旧Fold676/Call169/各3提案精度、3人exact.023738946BB、K4、6/9maxを保護。正式品質改善は未取得。

本番/SQL/main/deploy/課金/SSO変更/force/削除/通常registry/一般公開なし。Draft releaseをpublishしない。保存先の安全性が閉じない場合はcheckpoint書込停止し、具体的な不足観測を報告する。

## Access/price documentation checked 2026-12-06

GitHub REST [List releases](https://docs.github.com/en/rest/releases/releases#list-releases)
states: "Only users with push access will receive listings for draft releases."
This permission rule is complemented by actual direct anonymous control200,
core limit60, and release/asset API/browser404. A public repository remains
public; only the approved unpublished release assets use this access boundary.
No claim is made that Draft makes arbitrary Git repository files private.
[Release quotas](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases#storage-and-bandwidth-quotas)
allow <2GiB/file,1000assets, no total release/bandwidth limit. The owner's stricter
512MiB/seed/1GiB total applies. Standard hosted Actions for this public repository
are free under the documented plan; no larger/custom-image paid runner, artifact
storage, new contract or billing setting is used. Public official OCI image
python:3.12.14-trixie is executed on the standard runner, not a paid runner image.

## Full byte snapshot versus generation and recovery

At creation, old protected recipes may materialize exact selected values once.
Independent recovery is a fresh credential-free process loading actual downloaded
archive bytes, with original repository/network/compiler access forbidden. These
are different operations. The complete archive explicitly includes the frozen
Sparse state and constructor inputs, Parent/Teacher/Frozen providers, priors,
all selected arrays, row/action maps, source/binaries and RNG. Large compressed
graph is split into <=1MiB members, not an unbounded raw temporary disk file.
Whole archive SHA is checked before any bundled code is loaded.

The full-state actual-seed gates and resumed-learning gates are independent:
no quality, formal accuracy, BR certificate or free-environment completion claim
follows from successful storage. The Cloud workspace free space stays unchanged.
The separate free runner offers actual workspace/RAM headroom, with protected
source/compiler/binary SHA reproduced rather than altered.
