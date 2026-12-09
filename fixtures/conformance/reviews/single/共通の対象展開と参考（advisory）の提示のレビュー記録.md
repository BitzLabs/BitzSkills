# 共通の対象展開と参考（`advisory`）の提示のfixtureのレビュー記録

2026-09-17。SINGLE-106-03、107-01／02、108-01／02、109、110、113の8件を追加する。
根拠は[関係・トレースモデル §6・§7](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#6-目的ごとの閉包)、
[`context`仕様 §4・§5](../../../../docs/03.詳細設計/03_操作仕様/01_context.md#4-コンテキスト一式)、
[`verify`仕様 §3・§4](../../../../docs/03.詳細設計/03_操作仕様/03_verify.md#3-検証対象)、
[コンテキストのハッシュ値の正規化仕様](../../../../docs/03.詳細設計/00_共通契約/03_コンテキストのハッシュ値の正規化仕様.md)である。

## 作成前の裁定

期待値を一意に決められない規範の欠落3件と矛盾1件を、作成前に次のとおり裁定し、正本へ反映した。
経緯は[診断の網羅表の再レビュー](../../診断の意味の網羅のレビュー.md)に記録した。

| 論点 | 裁定 | 反映先 |
|---|---|---|
| `requires`または`addresses`の参照先の役割 | REQは役割`requirement`、TECHと`accepted`のADRは役割`constraint`。複数に該当する場合は表の上から | 関係・トレースモデル §7 |
| 参考（`advisory`）の発生経路 | 目的`interpret`で、閉包内の文書を`refines`する`draft`の文書を参考（`advisory`）として含め、その先はたどらない | 関係・トレースモデル §6.1 |
| 規範文を起点にしたときの提示 | `statementRefs`は所有するすべての規範文、制約台帳とカバレッジは対象規範文だけ、`coverage.adjacent`は兄弟句 | `context`仕様 §4・§5 |
| `verify`の起点のTASKの`requires` | §6.3（含めない）を正とし、matrixの110の行とtarget vectorを修正 | matrix、`targets/cases.json` |

## 入力と期待展開

| ID | 起動 | corpus | `contextDocuments`（役割／提示形式） | 対象規範文 |
|---|---|---|---|---|
| SINGLE-106-03 | `context REQ-001 --purpose interpret` | REQ-001と、その規範文を`refines`する`draft`のTECH-005 | REQ-001（`root`／`full`）、TECH-005（`advisory`／`reference`） | なし |
| SINGLE-107-01 | `context REQ-001 --purpose verify` | REQ-001が、REQ-009を`requires`、REQ-099を`related`で参照する。TECH-002がAC-01を、TECH-003がTECH-002:AC-01を具体化 | REQ-001（`root`）、REQ-009（`requirement`）、TECH-002（`refinement`）、TECH-003（`refinement`／`normative`） | REQ-001:AC-01、AC-02、TECH-002:AC-01、TECH-003:AC-01 |
| SINGLE-107-02 | `verify REQ-001` | 107-01と同じ | — | 107-01と同じ |
| SINGLE-108-01 | `context TECH-001 --purpose verify` | 規範文を持つTECH-001が、TECH-009を`requires`で参照する。TECH-004がTECH-001:AC-01を具体化 | TECH-001（`root`）、TECH-004（`refinement`）、TECH-009（`constraint`） | TECH-001:AC-01、AC-02、TECH-004:AC-01 |
| SINGLE-108-02 | `verify TECH-001` | 108-01と同じ | — | 108-01と同じ |
| SINGLE-109 | `context REQ-001:AC-01 --purpose implement` | TECH-002がAC-01を具体化し、`open`のTASK-001が2つの規範文を`addresses`する | REQ-001（`root`）、TECH-002（`refinement`）、TASK-001（`work`） | REQ-001:AC-01、TECH-002:AC-01。隣接規範文はAC-02 |
| SINGLE-110 | `context TASK-001 --purpose verify` | `open`のTASK-001が、`done`のTASK-002を`requires`で参照し、REQ-001:AC-01を`addresses`する。TASK-002はREQ-009:AC-01を`addresses`する | TASK-001（`root`）、REQ-001（`requirement`） | REQ-001:AC-01 |
| SINGLE-113 | `verify REQ-001:AC-01 REQ-001 REQ-001:AC-01` | 107-01と同じ | — | 下記 |

すべての規範文は`MUST`で、目的が`verify`または`implement`の対象規範文にはテスト対応を置き、カバレッジの不足による警告を原因へ混ぜない。
109では、2つの規範文を`open`のTASKが`addresses`するため、目的`implement`で未対応による警告も生じない。
兄弟句AC-02は対象規範文でないので、カバレッジの各規範強度に入らない。

距離は、起点を0、直接の`requires`、`refines`、`addresses`を1とする。詳細度`standard`では、距離2の役割`refinement`の文書
（107-01のTECH-003）を提示形式`normative`で、役割`advisory`の文書を提示形式`reference`（`expandable: true`）で提示する。
`reachedBy`は、到達したエッジの参照元の文書で表す
（`requires:REQ-001`、`refines:TECH-002`、`addresses:TASK-001`）。コンテキスト一式の`frontmatter`は、SINGLE-042と同じく、
空の関係のキーと空の配列を省略する。

110のカバレッジの`addressed`には、コンテキストに含まれる起点のTASK-001が`addresses`するAC-01を入れる。SINGLE-054
（目的`implement`で、閉包内の`open`のTASKが`addresses`する規範文を`addressed`とする）と同じ読みである。`done`のTASK-002と、
その対象のREQ-009は、コンテキストに含めない。

113は起点を正規化して重複排除し、`REQ-001`と`REQ-001:AC-01`の2つの検証対象を辞書順に返す。各検証対象は別のコンテキストと
ハッシュ値を持ち、文書を起点にした場合は107-01と同じ4つの規範文、規範文を起点にした場合はAC-01、TECH-002:AC-01、
TECH-003:AC-01の3つの規範文である。共有するテスト割当て`root::default`は1回だけ実行し、テストのパスと`covers`を
重複排除して辞書順に並べる。

## ハッシュ値

ハッシュ値の材料は、本モジュールのリテラル（参照計算A）と、入力の木構造から導出する参照計算B（`digest_crosscheck.py`）で
バイト一致を確認する。参照計算Bは、`requires`の追跡、規範文への`refines`、目的`interpret`の`draft`の参考
（`applicability: advisory`）、目的`verify`の起点のTASKで`requires`をたどらない規則、目的`implement`の`open`のTASKの追加へ拡張した。
既存のfixtureの正規JSONは変わらないことを監査で確認した。
107-02と108-02のコンテキストのハッシュ値は、同じ起点の`context`のfixtureの値と一致することも確認する。

## 準備検証

`expansion_fixtures.py`は、マニフェスト・完全な期待JSON・副作用の期待値のスキーマ、入力のバイト列、YAMLのレビュー済みの解釈と
フロントマターのスキーマ、隔離した2回の準備手順のGitの状態とスナップショットを照合する。4つの集合は`context`の結果から独立に読み戻して
リテラルと比較する。回帰試験は、役割の入替え、距離2の`full`化、参考（`advisory`）への`statementRefs`の追加と制約台帳への収録、
`statementRefs`の対象規範文への絞込み、`adjacent`の欠落、兄弟句のカバレッジへの混入、先行のTASKのコンテキストへの混入、
`verify`と`context`の集合・ハッシュ値の不一致、検証対象とテストのパスの重複を拒否する。
Core実装の結果ではなく、Gate Bで実出力と副作用を比較する。

## 2026-09-26追記: 距離2以上の役割の例外（`SINGLE-106-06`）と詳細度`compact`（`SINGLE-106-07`）

2026-09-25に管理者が承認した方針を反映したコミットで、[`context`仕様 §5](../../../../docs/03.詳細設計/03_操作仕様/01_context.md#5-提示形式)へ、
詳細度`standard`の提示形式の規則（役割が`root`、`work`、`replacement`、`requirement`、`constraint`のいずれかなら`full`、
それ以外で距離2以上の役割`refinement`なら`normative`、役割`advisory`なら`reference`）と、ADR-014の`Decision` 4・5に基づく理由
（役割`requirement`と役割`constraint`を距離で下げると、`MUST`の本文が制約台帳からも提示からも失われる）が明記された。
あわせて、詳細度`compact`が役割を問わず全文書を提示形式`reference`で提示することも明記された。これに合わせ2件を追加した。

- `SINGLE-106-06`: `corpus_distance()`（REQ-001が`requires`でTECH-010（距離1、規範文なし）を、TECH-010が`requires`で
  REQ-020（距離2、`REQ-020:AC-01`の`MUST`を1件持つ）を参照する、新しいcorpus）で、距離2の`TECH-010`とその先のREQ-020が
  ともに提示形式`full`になり、`REQ-020:AC-01`の`MUST`の本文が`REQ-020`の`bodyText`に現れることを固定する。
  `TECH-010`は規範文が0件のため、ハッシュ値の材料の末尾の正規化（`digest_crosscheck.normalize_body`が行う、末尾の空行の除去）と
  一致するよう、corpusの側でも、本文の末尾に余分な空行を持たせないようにした（`technical()`の共有テンプレートをそのまま
  使うと末尾に空行が残るため、その1箇所だけ`rstrip`する）。
- `SINGLE-106-07`: `corpus_refinement()`（`SINGLE-107-01`と同じcorpus）を`--detail compact`で解決し、全文書が
  提示形式`reference`（`expandable`を持ち、`statementRefs`、`frontmatter`、`bodyText`を持たない）になること、
  コンテキストのハッシュ値が`--detail`を省略した場合の`SINGLE-107-01`と同じ値であることを固定する。`reviewed_context`の
  `projection.detail`を、`plan`の`detail`キー（既定`standard`）から読むよう一般化した。

いずれも、ハッシュ値の材料（参照計算AとB）の一致、読取り専用の副作用、準備手順の2回の適用の決定性を、既存のケースと同じ監査で検査する。
根拠は[`context`仕様 §5・§6](../../../../docs/03.詳細設計/03_操作仕様/01_context.md#5-提示形式)、
[ADR-014](../../../../docs/02.設計書/10_決定記録/ADR-014_意味中間表現とコンテキストの段階的な提示.md)。
Core実装の観測出力を根拠にしていない。

## 2026-10-05追記: 制約台帳にない規範文を持つ具体化文書の提示形式（`SINGLE-135`、`SINGLE-136`）

### 追加の理由（実装の確認事項C1）

Coreが、距離2以上の役割`refinement`の文書を、所有する規範文が制約台帳（対象規範文）にない場合も提示形式`normative`にしていた。
`normative`は本文を省くため、その文書の`MUST`の文面が提示からも制約台帳からも失われた。上の`SINGLE-107-01`（制約台帳に収録される
`TECH-003:AC-01`を`normative`で提示する）と`SINGLE-106-06`（距離2の役割`requirement`・`constraint`を`full`で提示する）は、
この欠陥を固定していなかったため、fixtureが通ったまま欠陥が残った。固定していない経路は次の2つである。

- 起点の`refines`の参照先に、`requires`の鎖でも到達する場合（`SINGLE-135`）。
- 文書単位で具体化した距離2の文書を、対象規範文が空の目的`interpret`で提示する場合（`SINGLE-136`）。

根拠は次の規範文である（`context`仕様 §5は2026-10-05にユーザーが承認し、`normative`にする条件へ「所有する規範文がすべて制約台帳に収録される」を加えた）。

- [`context`仕様 §5](../../../../docs/03.詳細設計/03_操作仕様/01_context.md#5-提示形式): 距離2以上の具体化文書を`normative`にするのは、
  所有する規範文がすべて制約台帳に収録されるものだけである。1件でも制約台帳にない具体化文書は、距離によらず`full`にする。
  理由は、`normative`にすると`MUST`の文面が提示からも制約台帳からも失われ、ADR-014の`Decision`の4番目の項目に反するためである。
- [関係・トレースモデル §6.4](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#64-targetexpansionroot-purpose):
  目的`interpret`の`targetStatements`は空（表）。起点がREQの文書のときは、起点の規範文と、その具体化文書の規範文が対象になり（1.）、
  `requires`の参照先と、起点が`refines`する先の規範文は対象に昇格しない（4.）。
- [関係・トレースモデル §7](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#7-決定論的探索)の役割の表
  （2026-10-05にユーザーが承認し、`refinement`の行を「具体化の関係で到達した文書（起点の`refines`の参照先と、具体化文書）」と明記した）。
  複数に該当する文書は表の上から最初の行なので、起点の`refines`の参照先は、`requires`でも到達するが`requirement`ではなく`refinement`である。

### `SINGLE-135`: 起点の`refines`の参照先に`requires`の鎖でも到達する

`context REQ-001 --purpose implement --format json`。corpusは`corpus_refines_target_by_requires()`である。

| 文書 | 状態 | 内容 |
|---|---|---|
| REQ-001 | `approved` | `REQ-001:AC-01`（`MUST`）を1件持つ。`requires: [REQ-002]`、`refines: [REQ-003]`。`REQ-001:AC-01`のテスト対応を宣言する |
| REQ-002 | `approved` | `REQ-002:AC-01`（`MUST`）を1件持つ。`requires: [REQ-003]` |
| REQ-003 | `approved` | `REQ-003:AC-01`（`MUST`、本文は「秘密鍵を保持しない」）を1件持つ |

起点のREQ-001のテスト対応を宣言するのは、未テストの警告を消し、診断を未対応の警告1件だけにするためである。
REQ-001は`REQ-002`を`requires`し、`REQ-003`を`refines`する。REQ-003は`REQ-001`→`REQ-002`→`REQ-003`の`requires`の鎖と、
`REQ-001`から`REQ-003`への`refines`の両方で到達する。循環はない。

期待値は、Coreの出力を根拠にせず、次の規範文と参照計算から決めた。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 状態／終了コード | `passed_with_warnings`／0 | 診断は警告1件だけ（関係・トレースモデル §8、診断レジストリの`CTX-COVERAGE-TASK-MUST`） |
| `contextDocuments`の順 | REQ-001、REQ-002、REQ-003 | 関係・トレースモデル §7の6.（最短距離、種別、IDの順）。REQ-002とREQ-003はどちらも起点から1段で、同じ種別なのでIDの順 |
| 役割 | REQ-001は`root`、REQ-002は`requirement`、REQ-003は`refinement` | §7の役割の表の上から最初の行。REQ-003は`refinement`の行（起点の`refines`の参照先）が`requirement`の行より上 |
| 提示形式 | すべて`full` | `context`仕様 §5。REQ-003は、距離1であり、かつ所有する規範文が制約台帳にないので`full` |
| `reachedBy` | REQ-003は`refines:REQ-001`と`requires:REQ-002` | `context`仕様 §5（`<relation>:<宣言した文書のID>`、コードポイント辞書順） |
| 対象規範文（制約台帳） | `REQ-001:AC-01`だけ | §6.4の1.と4.。`REQ-003:AC-01`と`REQ-002:AC-01`は昇格しない |
| カバレッジ | `must`の`total`が`REQ-001:AC-01`、`tested`が`REQ-001:AC-01`、`addressed`は空、`unaddressed`が`REQ-001:AC-01` | §8（`implement`の対象に対応するTASKがなく、起点自身のテスト対応が閉包にある） |
| 診断 | `CTX-COVERAGE-TASK-001`／`warning`／`passed_with_warnings`が1件。`source`は`REQ-001.md` | 診断レジストリの`CTX-COVERAGE-TASK-MUST`。`summary`は`SINGLE-054`（同じ診断）の文言にそろえた |
| コンテキストのハッシュ値 | `sha256:d6ae753bd61ddf02f3b8d5579f1b0f92f0cb46f1c921e13fb7a010b3c9036938` | 参照計算Aと参照計算Bの正規JSONが一致することを監査で確認した |

距離について。`context`の距離は、閉包を作るときに辿ったエッジ1本を1段とした最短の段数である（関係・トレースモデル §7の6.）。
REQ-003は起点の`refines`の参照先なので最短で1段である。このfixtureの`full`は、距離1の規則と、制約台帳にない規範文を持つ
という規則のどちらからも導かれ、どちらの規則による`full`かは区別しない。制約台帳の規則だけを区別するのは`SINGLE-136`である。

### `SINGLE-136`: 文書単位で具体化した距離2の文書（目的`interpret`）

`context REQ-001 --purpose interpret --format json`。corpusは`corpus_document_refinement_chain()`である。

| 文書 | 状態 | 内容 |
|---|---|---|
| REQ-001 | `approved` | `REQ-001:AC-01`（`MUST`）を1件持つ |
| TECH-002 | `approved` | `TECH-002:AC-01`（`MUST`）を1件持つ（`Contract`の節）。`refines: [REQ-001]`（文書単位） |
| TECH-003 | `approved` | `TECH-003:AC-01`（`MUST`、本文は「形式違反を拒否する」）を1件持つ（`Contract`の節）。`refines: [TECH-002]`（文書単位） |

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 状態／終了コード | `passed`／0 | 目的`interpret`にカバレッジの診断はない |
| `contextDocuments`の順 | REQ-001、TECH-002、TECH-003 | TECH-002は起点を`refines`する文書で距離1、TECH-003は`TECH-002`を推移的に具体化するので距離2（§6.1の4.、§7の6.） |
| 役割 | REQ-001は`root`、TECH-002とTECH-003は`refinement` | §7の役割の表 |
| 提示形式 | すべて`full` | TECH-002は距離1。TECH-003は距離2だが、所有する`TECH-003:AC-01`が制約台帳にない（`context`仕様 §5） |
| `reachedBy` | TECH-002は`refines:TECH-002`、TECH-003は`refines:TECH-003` | `context`仕様 §5（`refines`は具体化する文書が宣言する） |
| 対象規範文（制約台帳）とカバレッジ | すべて空 | §6.4の表（目的`interpret`の`targetStatements`は空） |
| 診断 | なし | |
| コンテキストのハッシュ値 | `sha256:2e6af084acba6f9b25580f85b7fc21798517fd9a03e74cf36130f16ce3231379` | 参照計算AとBの一致を監査で確認した |

### 監査の検査

`expansion_fixtures.py`の`check_contract`に、すべての`context`の期待値に対する「提示形式`normative`の文書の規範文がすべて
制約台帳にあること」と、135・136の固有の検査（対象の文書が役割`refinement`、提示形式`full`、`MUST`の本文が`bodyText`に現れる、
その規範文が制約台帳にない）を加えた。回帰試験は、提示形式の`normative`化、役割の取り違え、`reachedBy`の欠落、
対象規範文でない規範文の制約台帳への収録、状態の取り違えを拒否することと、`check_contract`だけが`normative`を拒否することを確かめる。

### 限界

- 修正前のCore（`context.py`の、修正のコミットの1つ前の版）では、135と136の両方が失敗する。差異は、REQ-003とTECH-003の
  `projection`が`full`ではなく`normative`であり、`frontmatter`と`bodyText`がないことだけである（陰性対照）。
- 起点の`refines`の参照先が、`requires`の鎖で先に到達するときのCoreの距離は2であり、仕様の最短距離（1）と異なる。
  この差は135の提示形式の期待値を変えない（上の「距離について」）。距離そのものは別に固定しておらず、このfixtureの対象外とする。
  （2026-10-06に直した。Coreが距離を最短にし（コミット`5d4ab90c`）、この差は成り立たなくなった。距離が並び順と提示形式に現れる経路は
  `SINGLE-139`〜`141`が固定する。上の記述は、2026-10-05時点の履歴として残す。）
- 他のワークスペースの文書の規範文（複合ワークスペース）は、このfixtureでは固定しない。
- 期待値はCoreを実行せずに決めた。Coreとの一致の確認は上の陰性対照を含め、期待値を決めた後に行い、Gate Bで判定する。

## 2026-10-06追記: 文書の距離を最短にした場合の並び順と提示形式（`SINGLE-139`、`SINGLE-140`、`SINGLE-141`）

### 追加の理由（実装の確認事項C2）

Coreが、文書の距離を探索の段階ごとに最初に到達した値で確定していたため、最短の段数と異なる距離になる経路があった。
距離は並び順と提示形式にだけ現れ、コンテキストのハッシュ値の材料に含まれないので、既存の325件の期待値は、
欠陥があっても通っていた。固定していなかった経路は次の3つである。

- 起点の`refines`の参照先に、`requires`の鎖でも到達する場合の距離（`SINGLE-135`は距離1と2のどちらでも期待値が同じになる。上の「距離について」）。
- TASKを起点にして、規範文単位で具体化した文書（`refines`する文書）と、`implement`で加える状態`open`のTASKの距離。
  修正前は常に1だったが、仕様では、具体化された規範文を所有する文書の距離+1である。
- 置換済みの起点の後継（役割`replacement`）の距離。修正前は0だったが、仕様では起点から`supersedes`のエッジを1本辿った距離1である。

根拠は次の規範文である。

- [関係・トレースモデル §7の6.](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#7-決定論的探索):
  最短距離、種別の順（REQ／TECH／ADR／TASK）、IDの辞書順で並べる。距離は、起点を所有する文書を0とし、閉包を作るときに辿った
  エッジ1本を1段とした、起点からの最短の段数であり、置換済みの起点の後継は`supersedes`のエッジを1本辿った距離1とする
  （2026-10-06にユーザーが承認し、後継の距離1を明記した。コミット`fe213c6f`）。
- [`context`仕様 §5](../../../../docs/03.詳細設計/03_操作仕様/01_context.md#5-提示形式): 提示形式`full`にするのは、起点、TASK、
  後継、要求、制約と、距離1の文書で、`normative`にするのは、それ以外の距離2以上の具体化文書のうち、所有する規範文がすべて
  制約台帳に収録されるものである。
- 関係・トレースモデル §6.1の4.・5.、§6.3、§6.4の3.（閉包と対象規範文）、§8（カバレッジ）、診断レジストリの`CTX-COVERAGE-TASK-MUST`。

期待値は、Coreの出力を根拠にせず、上の規範文と、参照計算A（`expansion_fixtures.py`のリテラル）、参照計算B
（`digest_crosscheck.py`。入力のリポジトリから閉包を計算する）から決めた。参照計算Bは、置換済みの起点の閉包（起点を`advisory`、後継を
`replacement`にし、起点の`requires`は通常どおり辿る）を扱えるように直した。既存の期待値は変わらない（`closure()`の戻り値は2つのまま）。
参照計算Bの文書の並び（最短の段数、種別、IDの順）と、参照計算Aの並びが一致することを、`validate()`の検査に加えた。
この並びの検査は、既存の16件にも適用し、すべて一致した。

### `SINGLE-139`: `requires`の鎖より短い`refines`の経路（並び順）

`context REQ-001 --purpose interpret --format json`。corpusは`corpus_shorter_refines_path()`である。

| 文書 | 状態 | 内容 |
|---|---|---|
| REQ-001 | `approved` | `REQ-001:AC-01`（`MUST`）を1件持つ。`requires: [REQ-003]`、`refines: [REQ-002]` |
| REQ-002 | `approved` | `REQ-002:AC-01`（`MUST`）を1件持つ |
| REQ-003 | `approved` | `REQ-003:AC-01`（`MUST`）を1件持つ。`requires: [REQ-002]` |

REQ-002へは、`refines`の1段と、`requires`の2段（REQ-001、REQ-003、REQ-002）の両方で到達する。循環はない。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 状態／終了コード | `passed`／0 | 目的`interpret`にカバレッジの診断はない |
| `contextDocuments`の順 | REQ-001、REQ-002、REQ-003 | REQ-002は最短で1段（`refines`）、REQ-003も1段（`requires`）で距離は同じ。同じ種別なのでIDの順。距離2なら、REQ-001、REQ-003、REQ-002の順になる |
| 役割 | REQ-001は`root`、REQ-002は`refinement`、REQ-003は`requirement` | §7の役割の表の上から最初の行。REQ-002は起点の`refines`の参照先なので`refinement`の行が`requirement`の行より上 |
| 提示形式 | すべて`full` | `root`と`requirement`は役割で`full`、REQ-002は距離1 |
| `reachedBy` | REQ-002は`refines:REQ-001`と`requires:REQ-003`、REQ-003は`requires:REQ-001` | `context`仕様 §5（`<relation>:<宣言した文書のID>`、コードポイント辞書順） |
| 対象規範文（制約台帳）とカバレッジ | すべて空 | §6.4の表（目的`interpret`の`targetStatements`は空） |
| 診断 | なし | |
| コンテキストのハッシュ値 | `sha256:6f115498560ac173e1fd6a7270bd74f7994e0fb61caef7d19cbd2e05424e44bd` | 参照計算AとBの一致を監査で確認した |

### `SINGLE-140`: TASKを起点にした具体化の鎖（提示形式）

`context TASK-001 --purpose implement --format json`。corpusは`corpus_task_refinement_chain()`である。

| 文書 | 状態 | 内容 |
|---|---|---|
| TASK-001 | `open` | `addresses: [REQ-001:AC-01]` |
| REQ-001 | `approved` | `REQ-001:AC-01`（`MUST`）を1件持つ。テスト対応を宣言する |
| TECH-002 | `approved` | `TECH-002:AC-01`（`MUST`）を1件持つ。`refines: [REQ-001:AC-01]`（規範文単位）。テスト対応を宣言する |
| TECH-003 | `approved` | `TECH-003:AC-01`（`MUST`）を1件持つ。`refines: [TECH-002:AC-01]`（規範文単位）。テスト対応を宣言する |

3つの文書にテスト対応を宣言するのは、未テストの警告を消し、診断を未対応の警告だけにするためである。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 状態／終了コード | `passed_with_warnings`／0 | 診断は警告2件（下記） |
| `contextDocuments`の順 | TASK-001、REQ-001、TECH-002、TECH-003 | 距離は0、1（`addresses`の1段）、2（REQ-001:AC-01を具体化）、3（TECH-002:AC-01を具体化）。§6.3、§6.1の4.、§7の6. |
| 役割 | TASK-001は`root`、REQ-001は`requirement`、TECH-002とTECH-003は`refinement` | §7の役割の表。`addresses`で到達したREQは`requirement` |
| 提示形式 | TASK-001とREQ-001は`full`、TECH-002とTECH-003は`normative` | `context`仕様 §5。TECH-002とTECH-003は距離2以上の具体化文書で、所有する規範文がすべて制約台帳にある。修正前のCoreは両方を距離1にして`full`にした |
| `reachedBy` | TASK-001は`root`、REQ-001は`addresses:TASK-001`、TECH-002は`refines:TECH-002`、TECH-003は`refines:TECH-003` | `context`仕様 §5 |
| 対象規範文（制約台帳） | `REQ-001:AC-01`、`TECH-002:AC-01`、`TECH-003:AC-01`（`documentRole`は`requirement`、`refinement`、`refinement`） | §6.4の3.（TASKが`addresses`する規範文と、その具体化文書の規範文。推移的）。順は`contextDocuments`の順 |
| カバレッジ | `must`の`total`が3件、`addressed`が`REQ-001:AC-01`、`tested`が3件、`unaddressed`が`TECH-002:AC-01`と`TECH-003:AC-01`、`untested`は空 | §8。対応済みは、閉包に含まれるTASKが`addresses`で直接参照する規範文だけ。テスト済みは、閉包の文書の`tests[].covers`が含む規範文 |
| 診断 | `CTX-COVERAGE-TASK-001`／`warning`／`passed_with_warnings`が2件。`source`は`TECH-002.md`、`TECH-003.md` | 診断レジストリの`CTX-COVERAGE-TASK-MUST`。`summary`は`SINGLE-054`、`SINGLE-135`と同じ文言。順は`path`の辞書順（`01_結果・診断・終了コード.md` §7） |
| コンテキストのハッシュ値 | `sha256:05a685d1484fb6e0ab47cc9a0c553a0c47fda56dde11ad68207344842ef79639` | 参照計算AとBの一致を監査で確認した |

### `SINGLE-141`: 置換済みの起点の後継（並び順）

`context TECH-005 --purpose interpret --format json`。corpusは`corpus_superseded_origin()`である。

| 文書 | 状態 | 内容 |
|---|---|---|
| TECH-005 | `approved` | `TECH-005:AC-01`（`MUST`）を1件持つ。`requires: [TECH-007]` |
| TECH-007 | `approved` | `TECH-007:AC-01`（`MUST`）を1件持つ |
| TECH-009 | `approved` | `TECH-009:AC-01`（`MUST`）を1件持つ。`supersedes: [TECH-005]` |

TECH-005は、`approved`の有効な後継TECH-009から`supersedes`されているので、置換済みの起点である（用語集の「置換済み」）。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 状態／終了コード | `passed`／0 | 目的`interpret`は、置換済みの起点を旧文書`advisory`、後継`replacement`として示す（§6.1の5.）。`CTX-STATE-SUPERSEDED-001`で遮断するのは目的`implement`と`verify`の起点・強い依存先だけである（ADR-012の`Decision`の3番目の項目。`context` §10の表は索引で、目的を書いていない）。目的`implement`の遮断（`SINGLE-052-01`）は変えない |
| `contextDocuments`の順 | TECH-005、TECH-007、TECH-009 | 後継は起点から`supersedes`のエッジを1本辿った距離1（§7の6.）、TECH-007は`requires`の1段で距離1。同じ種別なのでIDの順。後継を距離0にすると、TECH-005、TECH-009、TECH-007の順になる |
| 役割 | TECH-005は`advisory`、TECH-007は`constraint`、TECH-009は`replacement` | §7の役割の表（`root`は置換済みの起点を除く）。TECH-007は`requires`で到達したTECH。置換済みの起点も起点を所有する文書であり、その`requires`は§6.1の2.で辿る（§6.1の6.の「`advisory`の文書の`requires`を辿らない」は、`refines`する`draft`の文書の規則） |
| 提示形式 | TECH-005は`reference`、TECH-007とTECH-009は`full` | `context`仕様 §5（`advisory`は`reference`、`constraint`と`replacement`は`full`） |
| `reachedBy` | TECH-005は`root`、TECH-007は`requires:TECH-005`、TECH-009は`supersedes:TECH-009` | `context`仕様 §5（`<relation>:<宣言した文書のID>`。`supersedes`は後継が宣言する） |
| 対象規範文（制約台帳）とカバレッジ | すべて空 | §6.4の表 |
| 診断 | なし | |
| コンテキストのハッシュ値 | `sha256:ed56a773972db9c71816e343864776e6776a9d6eaf2f6b4c3fbb5acd288296fa` | 材料の`applicability`はTECH-005が`advisory`、TECH-009が`replacement`、TECH-007が`applicable`（正規化仕様 §3.1の表）。参照計算AとBの一致を監査で確認した |

### 監査の検査（C2）

`expansion_fixtures.py`の`check_contract`に、139〜141の文書ごとの役割、提示形式、`reachedBy`の検査（`DISTANCE_CHECKS`）を加えた。
`LITERAL_SETS`は`contextDocuments`の並びを固定する。`validate()`は、参照計算Bの閉包が距離で並べた文書の並びを、期待する並びと照合する。
回帰試験は、並び順の入替え、`normative`の`full`への改変、`full`の`normative`への改変、役割の取り違え、後継の`reachedBy`の取り違え、
制約台帳の欠落を拒否することを確かめる。

### 限界（C2）

- 修正前のCore（`5d4ab90c`の1つ前の`targetexpand.py`）では、3件とも失敗する。差異は、139のREQ-002とREQ-003の並び（と、それに伴う
  `documents[1]`と`documents[2]`の内容）、140のTECH-002とTECH-003の`projection`（`normative`ではなく`full`、`frontmatter`と`bodyText`が入る）、
  141のTECH-007とTECH-009の並びだけである。コンテキストのハッシュ値と診断は一致する（陰性対照）。
- 距離そのものはJSONの出力に現れず、並び順と提示形式を通じてだけ固定する。バイト数の上限（`context` §8）への影響は固定しない。
- 置換済みの起点の後継の`requires`や、後継が複数ある場合（`CTX-STATE-SUPERSEDED-002`）は、このfixtureの対象外とする。
- 目的`implement`で加える状態`open`のTASKの距離（`addresses`する対象規範文を所有する文書の距離+1）と、状態`draft`の文書（役割`advisory`）の距離
  （閉包内の参照先のうち最も近いものの距離+1）は、このfixtureでは固定せず、Coreの単体試験（`tests/bitz-core/test_targetexpand.py`の
  `ShortestDistanceTests`）だけで確かめる。
- 期待値はCoreを実行せずに決めた。Coreとの一致の確認は、期待値を決めた後に行い、Gate Bで判定する。

## 2026-10-06追記: 目的`implement`で`refines`する状態`draft`の文書を閉包へ含めない（`SINGLE-142`）

### 追加の理由（実装の確認事項C16）

[関係・トレースモデル §6.1](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#61-interpret)の末尾は、
「`implement`と`verify`は、`refines`する状態`draft`の文書を閉包へ含めない」と定める。`advisory`として提示するのは目的`interpret`だけである
（6.の`advisory`は§6.1の`interpret`の規則であり、状態仕様 §7と用語集の「参考（advisory）」も同じ）。
Coreは6.を目的によらず適用し、`implement`でも`draft`の文書を役割`advisory`として含めていた。このため、`draft`の文書の
`tests[].covers`をテスト済みに数え、`documents`に不要な文書が入り、コンテキストのハッシュ値の材料も変わった。
既存の`implement`と`verify`のfixtureには、`refines`する`draft`の文書を持つものがなく、欠陥があっても通っていた。
`SINGLE-106-03`は目的`interpret`で、`draft`の文書を`advisory`として含める陽性対照であり、`SINGLE-142`はその`implement`版である。

### 入力と起動

`context REQ-001 --purpose implement --format json`。corpusは`corpus_draft_excluded()`である。`SINGLE-106-03`と同じ関係
（`draft`のTECH-005が`approved`のREQ-001:AC-01を`refines`する）に、TECH-005のテスト対応を足した。

| 文書 | 状態 | 内容 |
|---|---|---|
| REQ-001 | `approved` | `REQ-001:AC-01`（`MUST`）を1件持つ。テスト対応を持たない |
| TECH-005 | `draft` | `TECH-005:AC-01`（`MUST`）を1件持つ。`refines: [REQ-001:AC-01]`（規範文単位）。`tests`は`tests/test_candidate.py`が`REQ-001:AC-01`と`TECH-005:AC-01`を`covers`する |

TECH-005のテスト対応が`REQ-001:AC-01`を`covers`するのは、`draft`の文書のテスト対応をテスト済みに数える欠陥を、
REQ-001が自分のテスト対応で隠さないようにするためである。

### 期待値の導き方（Coreの出力を根拠にしない）

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 状態／終了コード | `passed_with_warnings`／0 | 診断は警告2件（下記） |
| `contextDocuments` | REQ-001だけ。役割`advisory`の文書はない | §6.1の末尾（`draft`の文書を含めない）。`draft`は適用可能でないので、§6.2の具体化文書にも加えない |
| 役割、提示形式、`reachedBy` | REQ-001は`root`、`full`、`root` | §7の役割の表 |
| 対象規範文（制約台帳） | `REQ-001:AC-01`だけ（`documentRole`は`root`） | §6.4の1.（起点の所有する規範文と、具体化文書の規範文）。`draft`のTECH-005は具体化文書として加えない |
| カバレッジ | `must`の`total`は`REQ-001:AC-01`、`addressed`と`tested`は空、`unaddressed`と`untested`が`REQ-001:AC-01` | §8。対応済みは閉包に含まれる状態`open`のTASKが`addresses`する規範文だけで、TASKがない。テスト済みは**閉包の文書**の`tests[].covers`が含む規範文で、TECH-005は閉包の外なので数えない |
| 診断 | `CTX-COVERAGE-TASK-001`、`CTX-COVERAGE-TEST-001`の順に、どちらも`warning`／`passed_with_warnings`。`source`は`REQ-001.md`。`summary`は`SINGLE-134`、`SINGLE-135`と同じ文言 | §8の表（`implement`の`MUST`の未対応・未テストは警告）、診断レジストリの`CTX-COVERAGE-TASK-MUST`、`CTX-COVERAGE-TEST-MUST-IMPLEMENT`。順は`01_結果・診断・終了コード.md`の診断の順序で、ワークスペースID、`path`が同じなので`code`の辞書順（`TA` < `TE`） |
| コンテキストのハッシュ値 | `sha256:4ab733a53cdad37a6a2c36f0324fe687a971f0ff38e100486c62cc3b4f0b1b5e` | 材料の`documents[]`はREQ-001だけ（`purpose`は`implement`）。参照計算AとBの正規JSONの一致を監査で確認した。`SINGLE-106-03`（`sha256:3bf944a0…`）とは、目的、文書の集合ともに異なる |

### 参照計算Bの修正

参照計算B（`digest_crosscheck.py`の`_closure`）は、`draft`の文書を目的`interpret`のときだけ`advisory`にしていたが、`implement`と`verify`では
その文書の`refines`のエッジを説明せず、「閉包の外の強いエッジ」として入力を拒否していた。`implement`と`verify`では、閉包へ含めない`draft`の文書の
`refines`のエッジを、辿らない辺として記録する（既存の、`verify`の起点のTASKの`requires`の記録と同じ書き方。§6.1の末尾）。
適用範囲は状態`draft`だけで、状態`rejected`などの適用可能でない文書の`refines`のエッジは、従来どおり拒否する
（`test_conformance_audit.py`の`test_reference_closure_excludes_draft_refinements_unless_interpret`が確かめる）。
既存のfixtureの期待値は変わらない。

### 監査の検査と限界（C16）

`check_contract`の`check_draft_excluded`が、結果のどこにもTECH-005とそのテストが現れないこと、`CTX-STATE-001`がないこと、閉包がREQ-001だけで
役割`advisory`の文書がないこと、診断が上の2件の順であること、`tested`が空であることを、完全比較とは別に確かめる。回帰試験は、`draft`の文書の追加、
テスト済みへの計上、診断の欠落・順序の入替え、制約台帳への規範文の追加、マニフェストの状態の`passed`化と目的の`interpret`化を拒否することと、
`check_contract`だけが拒否することを確かめる。

- 修正前のCore（コミット`90ba92a3`の`targetexpand.py`）では失敗する。差異は、`documents`が2件（TECH-005が役割`advisory`、提示形式`reference`）、
  `tested`が`REQ-001:AC-01`、`untested`が空、診断が`CTX-COVERAGE-TASK-001`だけの1件、`contextDigest`が異なる値（陰性対照）。
- `draft`の文書が複数ある場合、`draft`の文書をさらに`refines`する`draft`の文書、文書単位で`refines`する場合は固定しない（文書単位は`SINGLE-143`が`verify`で固定する）。
- 起点が規範文の場合、TECH起点の場合は固定しない。
- TASKを起点にした`implement`で、`draft`の文書が閉包の文書を`refines`する場合（修正前は`CTX-STATE-001`で止めていた経路）は固定せず、
  Coreの単体試験（`tests/bitz-core/test_targetexpand.py`の`DraftRefinementPurposeTests`）だけで確かめる。
- 期待値はCoreを実行せずに決めた。Coreとの一致の確認は、期待値を決めた後に行い、Gate Bで判定する。

## 2026-10-12: Coreの出力文言の書換えに伴う期待値の訂正

Coreの出力文言の英語の一般語を表記規則 §3.5に沿って日本語にしたため、次のfixtureの期待値（診断の`summary`、manifestの説明、テキスト出力、
`resultDigest`のいずれか）を訂正した（ADR-062の期待値の訂正。管理者が対応表を承認）。入力、状態、終了コード、診断コード、発生元は変えていない。
承認済みの対応表と根拠は[Coreの出力文言のレビュー記録](../../Coreの出力文言のレビュー記録.md)にまとめた。

- 対象: `SINGLE-135`、`SINGLE-140`、`SINGLE-142`

## 2026-10-12: Coreの出力文言の意味の食い違いの修正に伴う期待値の訂正（PR-3）

Coreの出力文言の意味の食い違い（同じ条件IDの診断の文型の不一致など）を表記規則 §3.5の7に沿って直したため、次のfixtureの期待値を訂正した（ADR-062の期待値の訂正。管理者が表を承認）。
入力、状態、終了コード、診断コード、発生元は変えていない。承認済みの表と根拠は[Coreの出力文言のレビュー記録](../../Coreの出力文言のレビュー記録.md)の2026-10-12の「PR-3」の節にまとめた。

- 対象: `SINGLE-142`
- 訂正の内容: `CTX-COVERAGE-TEST-001`の`summary`を「対象規範文MUST REQ-001:AC-01にテスト対応がありません」にした（`verify`と同じ文言）。

## 2026-11-04: 閉包の逆参照の出発点のfixture（SINGLE-172-01〜02）の追加（確認事項C91）

[適合fixture仕様 §1.1](../../../../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md)の追加（[ADR-051](../../../../docs/02.設計書/10_決定記録/ADR-051_適合fixtureの変更手続きを確定する.md)）。
いずれもレビュー済みの期待値であり、Coreの挙動を観測したものではない。生成器と監査は`fixtures/conformance/expansion_fixtures.py`（`generate`を加えた）である。

### 追加の理由

参照計算B（`digest_crosscheck.py`の`_closure`と`multi_crosscheck.py`の`closure`）は、到達したすべての文書から逆参照を辿り、`refines`の参照先の`requires`も辿ったので、
関係・トレースモデル §6.1の3.・4.より広い閉包を作った（Coreの`targetexpand.py`は規範どおり）。例えば、`REQ-001`が`REQ-002`を`requires`し、`TECH-001`が`REQ-002`を`refines`するとき、
起点`REQ-001`の閉包に、参照計算Bだけが`TECH-001`を含めた。同じfixtureの中でも、閉包をリテラルで書いて回避していた群（`MULTI-052`）があった。
参照計算Bを規範どおりに直した（コミット`1e5dbec3`。Coreは変えない）ので、その差を固定するfixtureを追加する。既存のfixtureの期待値は変えない（全fixture、全起点、全目的で、
直す前の参照計算Bと直した後の参照計算Bの出力を比べ、既存のfixtureが使う閉包、並び、ハッシュ値が変わらないことを確かめた）。

### 根拠の規範文

- 関係・トレースモデル §6.1の3.: 起点を所有する文書の`refines`の参照先だけを含め、その参照先の`requires`は辿らない。
- §6.1の4.: 起点を所有する文書またはその規範文を`refines`する適用可能な文書を逆参照で含め（その文書を`refines`する文書も推移的に含める）、含めたそれぞれの文書の`requires`を辿る。
  逆参照の出発点は起点を所有する文書だけで、`requires`で到達した文書を`refines`する文書は含めない。
- §6.2、§6.4の1.・4.: 目的`implement`の対象規範文は起点と具体化文書の規範文で、`requires`の参照先の規範文は昇格しない。対象規範文を`addresses`する`open`のTASKを加える。
- §7の6.: 距離は閉包を作るときに辿ったエッジ1本を1段とした最短の段数。並びは距離、種別（REQ、TECH、ADR、TASK）、IDの順。

### 入力と期待

| fixture | 操作 | 入力 | 期待 |
|---|---|---|---|
| `SINGLE-172-01` | `context REQ-001 --purpose interpret` | `REQ-001`（`AC-01`、テスト対応あり）が`REQ-002`（`AC-01`）を`requires`する。`TECH-001`（規範文`AC-01`、テスト対応あり）が`REQ-002:AC-01`を、`TECH-002`（同）が`REQ-001:AC-01`を`refines`する。すべて`approved`、TASKなし | `passed`／0。文書は`REQ-001`（root）、`REQ-002`（`requirement`、`requires:REQ-001`）、`TECH-002`（`refinement`、`refines:TECH-002`）の3件。`TECH-001`は閉包に入らない。制約台帳とカバレッジは空 |
| `SINGLE-172-02` | `context REQ-001 --purpose implement` | `SINGLE-172-01`に、`REQ-001:AC-01`と`TECH-002:AC-01`を`addresses`する`open`の`TASK-001`を加える | `passed`／0。文書は`REQ-001`、`REQ-002`、`TECH-002`、`TASK-001`の4件（距離は0、1、1、1で、種別の順）。対象規範文は`REQ-001:AC-01`と`TECH-002:AC-01`だけで、`REQ-002:AC-01`と`TECH-001:AC-01`は入らない。2件とも対応済み・テスト済みで、診断は0件 |

`172-01`にTASKを置かないのは、参照計算Bが、閉包の外のTASKが`addresses`で閉包の文書を指す入力を拒否するため（目的`interpret`では、TASKを自動で追加しない。§6.1の7.）。

### 期待値の導き方（Coreの出力を根拠にしない）

- ハッシュ値の材料は、このモジュールのリテラル（参照計算A。閉包の文書を`EXPANSIONS`で列挙する）と、入力の木構造から導く参照計算Bの2系統で作り、正規JSONのバイト列の一致を要求する。
  参照計算Bが導く閉包の並び（距離、種別、IDの順）が、リテラルの並びと一致することも要求する。
- `check_contract`が、4つの集合（`LITERAL_SETS`）、役割、提示形式、`reachedBy`を、完全比較とは別に確かめる。回帰試験は、`TECH-001`の追加、文書の欠落、役割と`reachedBy`の取り違え、
  制約台帳へ`REQ-002:AC-01`や`TECH-001:AC-01`を加える改変、`tested`への`TECH-001:AC-01`の計上、並びの入替え、状態の取り違え、目的の取り違えを拒否することを確かめる。

### 陰性対照

- 直す前の参照計算B（`origin/main`の`digest_crosscheck.py`、`multi_crosscheck.py`）に差し替えると、`SINGLE-172-01`と`SINGLE-172-02`は「参照計算AとBの正規JSONが一致しません」で失敗する。
  直す前の参照計算Bの閉包は、`172-01`が`REQ-001`、`REQ-002`、`TECH-002`、`TECH-001`、`172-02`がこれに`TASK-001`を加えたものである。既存の`SINGLE-139`、`SINGLE-140`、`SINGLE-145`は、差し替えても通る（対照）。
- Coreは修正前も同じ閉包を返す（Coreの変更はない）ので、Coreの陰性対照はない。Coreの出力と期待値は、`revision`を除いて一致した（期待値を決めた後の確認。Gate Bで判定する）。

### 規範から導けなかった点・固定の程度

- **C106として未決、ユーザーの判断待ち**。目的`implement`でTASKを起点にしたとき、起点が`addresses`する規範文を所有する文書から、`requires`の参照先、その文書を文書IDで`refines`する文書、
  その文書の`refines`の参照先（(a)）、その文書の対象でない別の規範文を`refines`する文書（(b)）を閉包へ含めるかは、
  §6.2の「`interpret`に加えて」と§6.3の「`implement`と異なり、起点のTASKの`requires`の閉包は含めない」の読み方による。参照計算Bは、`verify`と同じく、含める読み方で導く。
  Coreは、含めない（`addresses`の参照先を所有する文書と、起点のTASKの`requires`の閉包、対象規範文の具体化文書だけを含める）。Coreの`verify`は参照計算Bと同じである。
  再現（(a)(b)）: REQ-001が`REQ-005`を`refines`し、TECH-003が`REQ-001:AC-02`を`refines`し、TASK-001が`REQ-001:AC-01`だけを`addresses`するとき、
  参照計算Bの`implement`は`[TASK-001, REQ-001, REQ-005, TECH-003]`、Coreの`implement`は`[TASK-001, REQ-001]`である。
  この食い違いは直す前から同じで、既存のfixtureは固定していない（`SINGLE-140`の具体化文書は規範文IDで`refines`し、対象規範文の具体化文書として含める）ので、この群は固定しない。
