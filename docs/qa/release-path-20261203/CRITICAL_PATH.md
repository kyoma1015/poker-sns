# 初回版へのクリティカルパス（正式品質はBLOCKED）

基点41dc95be038051a5ef178490d25b7b0fd9fe1d4e。2〜9人・20stack・全位置・RFI/3bet・169混合頻度/EV・MTT/ring・ante/rake・不均等stackを維持。HU50は通過点。A1〜A7、12条件を変更しない。

## UNKNOWNが続く具体的原因と、今回実装した証明計算

1. **chance**:13区分の重みは区分全体の確率で、選んだ13枚のboard自体が母集団を被覆する確率ではない。1081hand/1070190private pairの厳密積分も、未見board全域の最悪BR誤差を消さない。有限catalogのBRをそのままnative上界へ移せない。
2. **サイズ**:旧support13/99以外のactionには別の後続public historyがある。既知policyを相手にしたroot固定サイズの逸脱利得は、後続でも逸脱する完全BRの「上限」ではない。betサイズの近さだけでfold/call境界をLipschitzと仮定できない。
3. **情報抽象化**:同catalogのcoarse/fine BR差は測れるが、その差が全boardの情報損失の上限とは限らない。reset/refineの微差を証拠にしてはいけない。
4. **継続**:on-policy EVの信頼区間は、両者の全継続方策に一様なpayoff誤差上界ではない。既存fullstreetの表現済み終端精算0誤差も、fallback/省略履歴の継続誤差0を意味しない。
5. **多人数**:現HU active kernelのHU50/zero-ante/zero-sum定数と、既存N人preflop+passive continuationを、そのまま全profileの共同solverとは扱えない。仕様承認とは別にparameterized public-tree/owner utility、N人の後続戦略と独立品質評価が必要。

`interval_br.py`を実装。各frontierには**全継続に一様な**utility区間を要求し、chance/相手到達率を積分した後、同一情報集合に一つのactionを選ぶsequence-plan BRを上下から囲む。own過去actionの記憶を検証する。浮動小数の点計算ではなく、正規化したbinary-rationalモデルをFractionで計算し、出力を外向き丸めする。隠れworldごとのmaxはしない。

保存済み3人exactの入力と32反復を再計算し、全R/Aを元CP数値と厳密照合した。旧source/buildとはidentityが異なるため「旧build復元済み」ではない。frontierの一様区間は、この小規模oracleで全子孫終端を列挙して証明する。段階的展開で区間が縮まり、独立path BRと一致する。記録は`interval-BR.json`。これは**有限ゲームで実行できる証明経路**であり、full native証明ではない。

一般targetへ移すには、全合法branchを含むfrontier cover、各frontierの一様継続区間、正しいtarget chance質量が必要。欠ける項目はUNKNOWN。`chance_completion()`は実target質量と未被覆領域の区間を要求する。標本board数/試行数を質量へ代入しない。

既存2人zero-sum transferの形は、制限ゲームNC + 2×(一様継続誤差+一様chance誤差) + 両playerの追加情報/追加action逸脱gain上界。必要な一様誤差をon-policy CIへ置き換えない。N人へHU minimax保証を流用しない。

## 最短の実装順序と合格判定

|工程|必要実装・証拠|合格判定/止める条件|資源と依存|
|---|---|---|---|
|P1 同一gameの合法応答|既存active/private-vector/streaming、履歴対応warm R/A、budget内batch support追加|同一最終supportで比較。旧1707履歴/確率/合法性保護。独立native品質が悪化する方式は不採用|45CPU秒ゲート、改善時90。完了batchの超過を実時間として報告。P2と共通digest|
|P2 BR証明の閉包|interval BRをnative frontierへ接続。all-in/厳密river等から一様区間を作り、重要frontierを開く。chance/info/省略actionのcoverを欠かさない|独立exact oracleを含む。完全target上界が未承認A7提案値に届くことと正式採用を区別。物理上限/個別攻略不発をPASS根拠にしない|今回有限oracleまで実装。全nativeでのtightness・計算量はUNKNOWN。P1/P3に依存|
|P3 EV|同digestのBayes range、exact Fold、terminal Call/Jam、private-vector/条件付き推定。非終局は同一合法継続を評価|全169/全表示actionの条件付きEV、family confidence、zero reachと標本不足を区別。continuation一様誤差は別証拠|今回terminal Callを全169で共有計算、従来のdyadic高精度推定器も再利用。非終局の精度は未達|
|P4 多人数/profile|native既存精算を再利用し、N次元payoff/全seat、ante/rake/不均等stackへ共同戦略を接続。lazy平均/reach補正をoracle照合|3人exact→6/9人の独立一方逸脱、合法サイズ、情報制約、sidepot/返金。一般Nash収束は保証しない|20000行/node capを引き上げず、正target support samplingを比較。品質両seed未改善なら拡大しない|
|P5 全範囲と提供|承認済config manifest、資格単位の事前計算/cache/局所計算、既存registry/searchへ接続|全要求profile/位置でP2/P3の証拠。MISSを資格済みとして返さない。アプリ全体のE2E QA|Python CP検索をアプリ応答に換算しない。P1〜P4/owner承認待ち|

## 正式12条件：依存・不足

全て未合格。0/12、正式RFI0/3bet0、正式EV精度0。

|#|条件|直接不足する証拠/依存|
|---|---|---|
|1|RFI|P1/P2/P3の資格済方策、#4〜11|
|2|vs-open/3bet|後続合法応答と省略サイズ上界、#1/4/5/11|
|3|vs3bet/4bet|より深い応答の頻度/EV/BR。terminal Callだけでは不可|
|4|169混合頻度|全要求profile/位置/履歴。priorと学習済を分離|
|5|検証済EV|全169/action、family CI、継続/抽象化/サイズ誤差|
|6|MTT/ring|承認したmodeとEV単位に一致したengine/strategy。ICM要否未承認|
|7|2〜9人|P4。一方逸脱/精算/情報制約、全人数の品質|
|8|正式20stack|A1承認と各stackの資格。HU50結果を他stackへ流用しない|
|9|位置|全seat/positionのdistinct履歴。欠損位置の代用不可|
|10|ante/rake/不均等|正式profile、条件一致N人戦略、sidepot/返金/徴収検証|
|11|サイズ|全native合法サイズの応答・省略誤差上界。support数だけでは不可|
|12|Poker ID検索|#1〜11の証拠digestを既存registryへ登録後、実アプリE2E|

## 無料環境と完成可能性

CPU2core/RAM8GiB。初回時disk空き約281MB。今回raw数値snapshotが約131MBとなり、重複保存予算超過を検知したため、既存XOR/zstdでcompact化する。原本はLOCALに保持し、compact数値から全配列/RNGと原compressed shard bytesの再符号化SHAまで検証する。旧CP/raw JSON/研究8候補等は削除しない。

20stack×8人数×2代表modeは320 equal-stack gameで、位置別行はsum(2..9)×20×2=1760系列。これだけで全profileではない。既存未承認のring7条件/ante等を全展開する案はさらに増える。N人game計算時間をHUと同一視しない。不均等stack vector全列挙には依存できない。

現状は**品質条件を満たす代表profileが0件**なので、正式品質までのCPU時間/保存量/cache miss solve時間はUNKNOWN。40CPU日/635GBの未合格負荷複製値を完成予測に使用しない。無料環境で全初回版を達成可能とはまだ証明できない。ボトルネックはCPU不足量の数値だけでなく、tightなfull-native上界と多人数継続solverの未実装部分である。性能測定値だけから完成日を推測しない。

## Owner承認（技術BLOCKERと別管理）

既存`docs/specs/GTO_PREFLOP_RELEASE_APPROVAL_AND_EXECUTION_20261125.md`のA1〜A7を保持。ここで採用しない。

- A1:2,3,4,5,6,7,8,9,10,12,15,20,25,30,40,50,75,100,150,200BB案。
- A2:2〜9人全位置。対象人数/位置は削減しない。
- A3:.5BB格子案と格子外の合法最小raise/all-in/short all-in。より細かい格子はbranch/証明負荷を増やす。minraise/reopenを格子へ丸めない。
- A4:M1 chipEV+ring、M2 ICMも含む、保留。ICMならpayout/残存全stack/EV単位と別誤差閾値が必要。既定要件から勝手に除外しない。
- A5:既存ante/rake/cap/rounding案。BBante.5BB等の別案は現native入力制約の追加実装/独立精算oracleが必要。profileが違えば別game identityと品質証拠が必要。
- A6:既存不均等stack案。実vectorを保持して計算/cacheする。effective stack丸めや最低試験族だけで全域品質を代用しない。
- A7:既存の各player完全逸脱gain≤.05BB、HU NC≤.1BB、全169表示action EV half-width≤.05BB/family≥99.9%という提案値を保持。未承認。厳しい代替値は計算量/上界tightnessをさらに要求する。

承認前でもP1〜P4の研究条件での実装/oracleは進める。承認だけで技術的な未証明項目がPASSになることはない。

## Native局所上界と学習ゲートの追加実装

`passive_envelope.py`は、matched/equal残stack、postflop fresh street、HU/rake0/ante0、両者always-check/callという**指定したprofile**のみを対象とする。相手はbet/foldしないためbluffで既存potを奪えず、ownerが増やせる純利得は各dealで残stack×勝利indicator以下。勝者は排他的なので、条件付きsubgameの一方逸脱gain各rBB、合計rBBが全将来card/全合法actionに一様な上界となる。native全合法木を27deal/両ownerで列挙し、short all-in/royal-board tieも照合した。pot99BB/残0.5BBなら局所上界0.5BB。これはactive方策の上界でも全root上界でもなく、A7到達証拠ではない。frontierにこのprofileを実際に束縛する証拠なしにtransferしない。

setup-inclusive45CPU秒が2〜3更新で停止する問題を実測。seed1では同15support/current方策のfineNCが9.486935→7.413065BBへ低下した一方、historical平均だけのゲートは見逃した。別average reset案は悪化のため不採用。`warm_response.py`は旧R/Aを全保持し、純学習30→改善時90CPU秒へ分離する。current/average双方を選択用データだけで比較し、best/lastを分離保存する。seed1は追加14更新94.52CPU秒でスコア7.862→5.604。次の独立finalを選択へ流用しない。

## 全chance BRの統計的上界経路

固定sigmaの有限catalog BRをF(C)=sup_pi sum_i w_i f(pi,C_i)とする。正しいprivate積分の下ではJensenによりE F>=sup_pi E f=target BR。各独立stratum boardの差し替え感度はutility幅×w_i以下なので、one-sided McDiarmidでtarget BR<=F+幅 sqrt(log(1/delta) sum(w_i²)/2)。有限catalog点推定の無条件流用ではなく、固定policy/独立正しいchance law/同じaction game/数値誤差上界が必要。`interval_br.chance_br_upper()`を実装し、非線形なempirical BRの全二項分布をexact列挙して失敗確率を照合した。

現HU浮動小数BRには証明された有限算術誤差envelopeがないため、この関数はradiusだけを計算してcertificateを発行しない。さらに84省略raiseは別問題で、full native上界はUNKNOWN。最悪range幅100BB・delta=.0005・radius.05BBにはiidで15,201,805boardが必要となる保守的方法であり、実行計画や完成予測ではない。標本maxの上方biasも別に残る。少数catalogを厳密化するだけで全chanceを証明できない原因を定量化した。局所・条件付き上界/分散低減によるtight化が必要。

## 完了した同kernel延長と局所劣後除去

純学習90CPUゲートを両seed完了。独立fine catalog NC6.819031→4.614111、9.151507→4.799424BB。native EV差は有意でない。詳細と同digest証拠はREADME.md/summary.json。平均の慣性は実測されたが全品質不良の唯一原因とは扱わない。

call_dominance.pyは全private pairのrank/suit事象を数えたuniform52 showdown equity下界1127/95128を用いる。HU/preflop/zero ante,rake/chipEV/相手all-inで、下界×matched final pot>callcostの時だけcallを強制する。全8281 rank対、最悪20286 winning boardを独立nativeで検証。この局所変換はzero-sum完全NCを増やさないが、絶対NC上界を与えず、activeの全frontierを閉じない。有限catalog/ICM/多人数へ流用禁止。
