# 実行環境の容量ゲート（正式品質はBLOCKED）

基点 `7d5e55f48108328b89b1b3894297b100b9c10fcd`。正式受入0/12、RFI0・3bet0、正式EV精度合格0を維持。HU50は通過点。2〜9人・20stack・全位置・RFI/3bet・169頻度/EV・MTT/ring・ante/rake・不均等stackを縮小しない。A1〜A7未承認。

## 変更前に固定した判定

- 成果削除・Git履歴変更・課金・新契約・公開・本番操作なし。
- 数値/情報集合/RNGを変えないこと。同一CPの独立プロセスRSSとCPUを比較。参照オブジェクト容量とRSSは別。
- 独立numeric snapshotは親なしで4配列・保存bankの次更新をexact再現。fresh bankのprior/全履歴配信にはfrozen fallbackの実体も必要。
- 容量不足なら保存/学習停止。32MiB安全余力を変えない。外部への実書込・アクセス変更は保存先と範囲を提示して承認待ち。
- 全native品質が未証明ならUNKNOWN、通常registryへ入れない。

## 永続保存先の実確認

`storage-services.json` / `artifact-readback.json`。初期空き49,553,408 bytes。研究docs4,220,264,448、Git3,325,992,960、/tmp264,339,456 bytes（allocated、共有hardlinkの重複計数に注意）。別領域はtmpfsでRAM消費、永続保存ではない。新しいCloud領域の容量を変更するAPI項目はない。

|候補|実際の確認|容量/期限/転送の限界|
|---|---|---|
|Dropbox|認証付きrootメタデータ読取成功。ファイル内容は読まない|容量取得APIなし、当該account空きUNKNOWN。一般Basic2GBと区別。local-path upload toolあり、書込/復元未試験|
|Google Drive|認証付きroot/対象folder検索成功。関係ない文書内容・秘密鍵folderを開かない|account空きUNKNOWN。一般15GB共有枠と区別。local-path uploadあり、書込/復元未試験|
|GitHub existing repo|CLIの認証付きread成功、push/admin権限表示。既存release0|公開repoなのでpublished assetは禁止。Draft asset案のみ。実upload/復元は未試験|
|GitHub Actions artifact|既存デモ420800bytes、2026-12-08失効のメタデータ確認|バイナリ取得はstorage redirectでForbidden。2回目も同じため停止。恒久snapshot保存として扱わない|

公開規約: [GitHub release assets](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases) は1asset<2GiB、total/bandwidth制限なしと記載。[Draft一覧](https://docs.github.com/en/rest/releases/releases) はpush権限対象。これらは当該tokenでuploadが実行できた証明ではない。Dropbox/Driveの一般枠は `storage-services.json` の公式参照。Account plan/空き/転送上限を架空の値で埋めない。料金設定・権限変更・外部実書込なし。個人file名やsigned URLをGitに保存しない。

## 実装と数値一致

1. `shared_snapshot.py`: 全JSON文字列と2本のcontainer treeを保持する方式から、64KiB入力buffer（最大scalar長を除く）の逐次parseへ変更。標準JSON scalar decoder、倍精度/整数をそのまま使用、immutable stringのみsnapshot内で共有。情報集合の抽象化なし。
2. `standalone_numeric.py`: R/A/prior/visitsを1MiB raw shard単位でzstd、原子的・上書き不可の親非依存numeric snapshot。配列を直接読込、必要fieldのみ読込可能。layoutを再帰複製せずiteratorで符号化。出力cap付きtar streamは巨大rawやディスクstageを不要にする。ネットワーク処理は内蔵しない。
3. `compact_memory.py`: checkpoint barrierでモデル/キャッシュを消さずGCとglibcのfree-page返却。参照object inventoryは上限付き、RSSとは別。Linux/glibc限定のopt-in。

小規模実nativeゲームで両seed、4配列/保存bank次更新/RNG、tar出力→展開→復元、SHA破損、容量不足・上書き拒否を検証。これは両seedの**実HU全方策snapshotを保存済みという意味ではない**。`parent_required=False`はnumericについてのみ。全てに `full_policy_fallback_archived=False` を明記。未学習履歴のfrozen providerは未梱包、fresh-bank再開の同一性は別ゲート。

## 同一9max CPの別プロセス比較

`memory-comparison-final.json` にold/new loader SHA・同一CP SHAを記録。

|seed|peak load RSS bytes old→new|load CPU秒 old→new|referenced storage（双方一致）|
|---|---|---|---|
|17124101|109572096→35385344|0.714966→0.988482|16732751|
|17124102|106164224→34684928|0.629612→0.872084|16257756|

RSS約67%削減、CPU約38%増。この測定では速度改善なし。入力compress済み保存量は不変。旧18%参照容量削減も維持。`multiplayer-nextstep.json`: 3/6/9人各2seed、R/A/visits/RNG/全stateの次step一致。新方策・品質改善の証拠ではない。

今回の9max controlは11452/11094行、停止理由CPU_BUDGETだった。node cap20000とinfoset cap20000は別々。単にloaderメモリを減らしてもinfoset上限は解消しない。全52card/公開履歴の新規行増加とlazy own-history metadataは依然存在し、上限引上げや悪化proposalの拡大をしていない。3人exact0.023738946BB/K4/旧6max9maxを保護。

## 両選択checkpointの実測（追加学習0）

`selected-{seed}.json`: 旧保存recipeを実行し、best配列SHAを全4件照合。seed1=t91/current/追加14、seed2=t91/historical/追加15。LOCALの別t92/t76と混同しない。

|seed|setup CPU / wall秒|peak RSS bytes|独立numeric配列zstd総bytes|
|---|---|---|---|
|17120101|227.492986 /235.831649|5074731008|139473416|
|17120102|189.091475 /199.841901|4805988352|138384759|

1MiBごとの実圧縮を全配列で実行し、出力はcountして捨てる（既存成果は削除しない）。圧縮childのCPUはdriver CPUに含まず、wall1.873/2.198秒。合計277,858,175bytesは**配列だけ**で、metadata・frozen provider・二重保全は追加。空き約49MBには1seedすら入らない。新実shard保存はしていない。

seed1 qはS8663453、top-level numpy824,914,538bytes、chunk mappings49,240,976、chunk static300,613,200（共有viewの重複に注意）。うちactive252,729,152、persistent4配列225,249,778、grad/avg/den207,922,872bytes。これをプロセスRSSの完全分解とは扱わない。Teacher/fallback、Python keys、allocator high-waterを別に測る。最初の計測driverはTeacherにkeysがあると誤認して停止、修正後に両seedを再計測。停止前の値を成功結果へ合算しない。

`measure-memory.py` はselected seed1の同一stateでbounded inventory→allocator release→4配列/RNG/tの再照合を行う。結果は後続GitHub receiptへ保存する。これは旧7.10GiBの次step検証とは処理が異なるため、peak改善率を比較しない。

実測 `selected-memory.json`: setup216.713CPU秒、barrier現在RSS4,156,874,752→3,405,770,752bytes、trim .139515CPU秒。R/A/prior/visits/RNG/t一致。peak5,186,674,688bytesは下がっていない。inventoryは500000 object上限でtruncated、到達分numpy参照1,430,504,686bytes、tuple18,542,208、list6,897,176bytes。全RSS最大寄与の完全同定は未達。

`trim-nextstep.py` は両seedを別process・450CPU秒上限・実測2GiB headroom gateで旧best-nextstep SHAへ照合する。fresh chance drawまで同じことを確認する検証用1更新であり、候補へ採用しない。結果は新CI確認時のGitHub receiptに保存し、成功する前に成功と扱わない。

## 数学・品質・正式受入

`test_frontier_composition.py`: hidden chanceと相手reachを積分してから同一infosetでmaxする小規模有理数oracle。frontierの誤差幅は到達率で重み付けされる。各worldで独立maxした局所値の単純合計は元ゲームのBRではない。既存interval_BRの数学がこのgateを満たすことを検証した。新しい全native上界を取得したという意味ではない。

限定riverのNC1.428369→.348806 /23.357149→22.263213、誤差込み上界.467477/22.263213BBは旧digestの証拠を保護。全chance、84省略raise＋後続履歴、全域抽象化/継続/算術/条件付きreachの合成はUNKNOWN。各全域寄与もUNKNOWN、物理上限を代入しない。relative Call保証は絶対上界ではない。root support15/99・4496node不変。

学習0、候補選択0、新digestの品質改善主張なし。旧両seedのNC/BR/EV、Fold676、Call169、AA/KK/QQ各3提案精度を保護、異なるdigestで合算しない。正式EV精度0。own reach0の実条件付きEVは未定義。10.5BB相手range169/169を維持する方策は変更していない。

全12条件は未合格: (1)RFI (2)vs-open/3bet (3)vs3bet/4bet (4)169混合頻度 (5)EV (6)MTT/ring (7)2〜9人 (8)20stack (9)位置 (10)ante/rake/不均等 (11)合法サイズ (12)検索。既存の [critical path](../release-path-20261203/CRITICAL_PATH.md) とA1〜A7は変更しない。仕様承認だけでは技術不足は合格にならない。

## 次の具体的保存ゲート（未実行）

提案先: 同repoの**未公開Draft release** `gto-pr120-checkpoints-20261205`、明示target SHA、各seed最大512MiB/合計1GiB cap。数値tarをRAM有界streamで送り、配列の全SHA、source/build、RNG、frozen fallbackを含む実体をreadbackする。公開・通常registry登録・公開release化・追加権限・課金はしない。既存公開repoなので機密や個人データを含めない。

実upload権限/asset download/readback/frozen chain梱包を順にgateする。403なら保護回避せず停止。Draft保持のまま匿名取得できないことも確認。失敗時は「保存済み」としない。512MiBの中でfrozen chainが収まるかはUNKNOWN。代替はowner確認済みの私有Drive領域（空き1GiB以上を仮予算として実確認）。書込承認待ちのため、実行済みとは扱わない。

安全な退避と全方策の独立再開が確認された後にのみ、純学習を延長する。全初回版のCPU/RAM/保存量/cache-miss時間はUNKNOWN。277MBは現2seed numericの下限であって完成予測ではない。旧40CPU日/635GBは使用しない。
