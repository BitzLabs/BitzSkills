# `done`のTASKが起点のfixtureのレビュー記録

[適合fixture仕様 §6.6](../../../../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md#66-verify)の最後の行である
`SINGLE-068`を扱う。これで`verify`の節は完了する。
レビュー済みの期待値であり、Coreの挙動を観測したものではない。

## 先に契約を確定した

このfixtureは、期待値が未確定の論点に依存していたため、それまでの2回の作業では保留していた。起点のTASKが
`addresses`する参照先を所有する文書が、目的**`verify`**のコンテキストに含まれるかという論点である。
[適合fixture仕様 §3.3](../../../../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md#33-実成果物との対応)は、
契約より先にfixtureを追加することを禁じているため、先に契約を確定した。

[関係・トレースモデル §6.3](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#63-verify)は現在、
これを直接述べている。起点のTASKは、`addresses`する参照先とそれを所有する文書を`contextDocuments`へ含め、
その文書から、目的`interpret`の閉包の規則を適用する。目的`implement`と異なり、起点のTASKの`requires`の閉包は含め**ない**。

新しい決定はしていない。[`verify`仕様 §3](../../../../docs/03.詳細設計/03_操作仕様/03_verify.md#3-検証対象)は、検証対象のTASKが
`addresses`する参照先を検証することを既に求めており、その文書がコンテキストの外にあれば実行できない。§6.3がそれを
書いていなかっただけである。変更ではなく欠落の補完であることは、次の2点で独立に確認した。

1. 対象展開の参照計算は、target vectorを最初にレビューした時点から、この読みを実装しており、この編集で**25ケースの期待集合は
   変わらない**。（2026-09-17訂正: 参照計算は、`verify`の起点のTASKでも`requires`をたどっていた。§6.3を正として、
   `TASK-REQUIRES-NOT-TARGET`の期待集合と参照計算を修正した。経緯は
   [診断の意味の網羅のレビュー](../../診断の意味の網羅のレビュー.md)を参照。）
2. 診断の条件は追加しない。`addresses`は強い関係なので、解決できない参照先は既存の
   `SPEC-RELATION-MISSING-001`になる。診断レジストリの119条件は変わらない。

監査は、この編集を自分で検出した。診断の網羅表と`targets/cases.json`が、この文書のハッシュ値を固定しており、
固定した期待値をレビューし直すまで通過しなかった。再レビューの結果を[診断の意味の網羅のレビュー](../../診断の意味の網羅のレビュー.md)
に記録し、その後でハッシュ値を更新した。

## fixture

`TASK-001`は`done`で、`REQ-001:AC-01`だけを`addresses`する。起点が`cancelled`で`blocked`になる
`SINGLE-067`の、成功する側の対である。

| | `SINGLE-067` `cancelled` | `SINGLE-068` `done` |
|---|---|---|
| 結果の状態／終了コード | `blocked`／2 | `passed`／0 |
| `contextDigest` | `null` | 固有の値 |
| `statements` | `[]` | `["REQ-001:AC-01"]` |
| `bindingRefs` | `[]` | `["root::default"]` |

コンテキストは3文書を持つ。起点のTASK、`addresses`する規範文を所有する`REQ-001`、`REQ-001`を具体化しテスト対応を持つ
`TECH-001`である。したがって、ハッシュ値の材料の`documents[]`は、コードポイント辞書順に`REQ-001, TASK-001, TECH-001`となる。

**`AC-02`は意図して`addresses`しない。** 同じREQの規範文だが、起点のTASKの対象規範文は、所有する文書の全規範文ではなく、
TASK自身の`addresses`から決まる。そのため、`AC-02`は対象規範文にならず、それを対象にするテストも、テスト割当てへ入らない。
`tests`は`tests/test_auth.py`だけ、`covers`は`REQ-001:AC-01`だけを持つ。どちらかが混入した結果を監査は拒否する。
これが、`SINGLE-055`（REQが起点）と、このfixture（TASKが起点）とを区別する点である。

## 限界

- Coreは実行していない。Coreとの一致はGate Bで判定する。
- このfixtureは、`addresses`する参照先を解決できる、起点のTASKを固定する。追記した文が定める、もう一方の非成功の分岐
  （解決できない`addresses`の参照先は、対象を空にせず失敗させる）は、matrixにfixtureがなく、既存の、
  関係の参照切れの行だけで扱う。
- この起点のTASKは`requires`を宣言しないため、目的`verify`で`requires`の閉包を含めない規定は、このfixtureでは判別しない
  （後に`SINGLE-110`で判別した）。

## 2026-10-05追記: 先行TASKが`done`のTASKを起点にした目的`implement`（`SINGLE-134`）

### 追加の理由（C8）

目的`implement`でTASKを起点にしたとき、`requires`で参照する先行TASKが状態`done`であるだけで、Coreが`CTX-STATE-001`（`blocked`）を
返していた。上の`SINGLE-068`（`verify`）と`SINGLE-067`（`cancelled`）は起点のTASKの状態を、`SINGLE-051`は先行TASKが未`done`の
場合（`CTX-TASK-DEPENDENCY-001`）を固定するが、「先行TASKがすべて`done`の、`open`のTASKを`implement`の起点にする」正常な場合は
どのfixtureも固定していなかったため、fixtureが通ったまま欠陥が残った。次の規範文が根拠である。

- [文書・フロントマター・状態仕様 §7](../../../../docs/03.詳細設計/02_仕様文書モデル/02_文書・フロントマター・状態仕様.md#7-適用可能性):
  「`done`のTASKは、……目的が`implement`で**起点にした場合**は`blocked`とする」。`blocked`にするのは起点にした`done`のTASKだけで、
  別のTASKが`requires`する先行TASKは対象外である。
- [関係・トレースモデル §6.2](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#62-implement):
  「起点のTASKの`requires`の参照先のTASKがすべて状態`done`でなければ`blocked`とする」。すべて`done`であれば`blocked`にしない。
- 同 §6.2は、起点のTASKの`addresses`と`requires`の閉包を含めると定める。先行TASKは閉包に含めた文書として、コンテキストへ現れる。

### 入力と起動

`context TASK-001 --purpose implement --format json`。corpusは`corpus_done_prerequisite()`である。

| 文書 | 状態 | 内容 |
|---|---|---|
| REQ-001 | `approved` | `REQ-001:AC-01`（`MUST`）を1件持つ。`tests`は宣言しない |
| TASK-001 | `open` | `requires: [TASK-002]`、`addresses: [REQ-001:AC-01]` |
| TASK-002 | `done` | 関係を持たない |

先行TASKに`addresses`を持たせないのは、`SINGLE-110`のように先行TASKの対象のREQが閉包へ入るかどうかという別の論点を、
このfixtureへ混ぜないためである。テスト対応も置かない。置くと未テストの警告が消え、目的`implement`の`MUST`の未テストが
警告であることを固定できない。

### 期待値の導き方

Coreの出力は根拠にせず、次の規範文と参照計算から決めた。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 状態／終了コード | `passed_with_warnings`／0 | 診断は警告1件だけで、`blocked`の診断がない（状態仕様 §7、関係・トレースモデル §6.2・§8） |
| `contextDocuments`の順 | TASK-001、REQ-001、TASK-002 | 起点を距離0、`requires`と`addresses`を距離1とし、距離が同じなら種別REQ、TECH、ADR、TASKの順（関係・トレースモデル §7の6.）。参照計算`target_vectors.reference`も同じ順を返す |
| 役割 | TASK-001は`root`、REQ-001は`requirement`、TASK-002は`work` | 関係・トレースモデル §7の役割の表（起点以外のTASKは`work`、`addresses`で到達したREQは`requirement`） |
| 提示形式 | すべて`full` | `context`仕様 §5（`root`、`work`、`requirement`は`full`） |
| `reachedBy` | `root`、`addresses:TASK-001`、`requires:TASK-001` | `context`仕様 §5（到達したエッジを`<relation>:<宣言した文書のID>`で表す） |
| 対象規範文 | `REQ-001:AC-01`だけ | 関係・トレースモデル §6.4の3.（TASKを起点にしたときは、`addresses`する規範文） |
| 隣接規範文 | 空 | 規範文を起点にしていないため（§6.4） |
| カバレッジ | `must`の`total`と`addressed`が`REQ-001:AC-01`、`tested`は空、`untested`が`REQ-001:AC-01`。`unaddressed`は空 | §8（閉包にある起点のTASK-001が`addresses`するので対応済み。閉包に`tests[].covers`がないので未テスト） |
| 診断 | `CTX-COVERAGE-TEST-001`／`warning`／`passed_with_warnings`が1件。`source`は`REQ-001.md` | 診断レジストリの`CTX-COVERAGE-TEST-MUST-IMPLEMENT`（目的`implement`の対象規範文の`MUST`が未テストは警告）。未対応の警告`CTX-COVERAGE-TASK-001`は出ない |
| `CTX-STATE-001`、`CTX-TASK-DEPENDENCY-001` | 出ない | 状態仕様 §7、関係・トレースモデル §6.2 |
| コンテキストのハッシュ値 | `sha256:e09309f88d6d61b6225d1de6594f638e040d1887f4b1a96c8336a120667af47b` | 参照計算A（`expansion_fixtures.py`のリテラル）と参照計算B（`digest_crosscheck`が入力の木構造から導出）の正規JSONが一致することを監査で確認した。目的`implement`のため`settings.verifyTimeouts`と`settings.commands`は空 |

### 診断の`summary`

`summary`は「人に向けた短い説明」（結果・診断・終了コードの仕様 §4）であり、規範文を持たない。ユーザーの決定（2026-10-05）により、
Coreの`context`操作の文言（当時は「MUST REQ-001:AC-01がtestされていません」）にそろえた。当時は同じ診断コード`CTX-COVERAGE-TEST-001`について、
`verify`が別の文言（「対象MUST …にtest対応がありません」）を返し（`SINGLE-060`、`SINGLE-064`）、操作ごとに文言が割れていた。
2026-10-12に、`context`と`verify`で同じ「対象規範文MUST REQ-001:AC-01にテスト対応がありません」へそろえた
（[Coreの出力文言のレビュー記録](../../Coreの出力文言のレビュー記録.md)の2026-10-12 PR-3の節）。

### 限界

- 修正前のCore（`targetexpand.py`の1つ前のコミット）では、このfixtureは`blocked`／2、`CTX-STATE-001`（`TASK-002`が現在のpurposeに
  適用できない）となり、失敗することを確認した（陰性対照）。
- 先行TASKが`done`であるときの別の経路（先行TASKが`requires`をさらに持つ、先行TASKが`addresses`を持つ）は固定しない。

## 2026-10-05追記: 先行TASKが未完了または`done`のTASKを起点にした目的`verify`（`SINGLE-137`、`SINGLE-138`）

### 追加の理由（C11）

目的`verify`でTASKを起点にしたとき、`requires`で参照する先行TASKが状態`open`のままでも、Coreは`CTX-TASK-DEPENDENCY-001`を返さず、
`passed`にしていた。先行TASKの状態の検査は目的`implement`でしか行っていなかった。上の`SINGLE-068`（`done`の起点）、`SINGLE-067`
（`cancelled`の起点）は起点自身の状態を、`SINGLE-051`は目的`implement`で先行TASKが未`done`の場合を固定するが、
目的`verify`で先行TASKの状態が結果を変える場合はどのfixtureも固定していなかった（`SINGLE-068`の起点は`requires`を持たない）。
そのため、fixtureが通ったまま欠陥が残った。次の規範文が根拠である。

- [ADR-029](../../../../docs/02.設計書/10_決定記録/ADR-029_TASKの先行依存の状態ガード.md)の`Decision`の1番目と2番目の項目:
  `requires`で参照する先行TASKがすべて`done`でなければ、`context`と`verify`で`CTX-TASK-DEPENDENCY-001`の`blocked`とする。
- [`verify`仕様 §4](../../../../docs/03.詳細設計/03_操作仕様/03_verify.md#4-処理)の手順2と§9: 検証対象ごとに目的`verify`のコンテキストを完全解決し、
  `CTX-TASK-DEPENDENCY-001`を検証対象の`diagnostics`へ返し得る。その検証対象は`bindingRefs: []`、コンテキストを構成できなければ`contextDigest: null`とする。
- [本文テンプレート](../../../../docs/03.詳細設計/02_仕様文書モデル/03_文書種別・本文テンプレート.md)のTASKの節: `requires`の参照先のTASKは、
  `implement`または`verify`のときにすべて`done`であること。未完了または`cancelled`なら`CTX-TASK-DEPENDENCY-001`。
- [診断レジストリ](../../../../docs/03.詳細設計/00_共通契約/05_診断レジストリ.md)の`CTX-TASK-DEPENDENCY`の行: `CTX-TASK-DEPENDENCY-001`、`error`、`blocked`、
  発生元`file`、継続単位`skip-target`、発生元の操作は`context, verify`。
- [関係・トレースモデル §6.3](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#63-verify)（2026-10-05に明記）:
  起点のTASKの`requires`の閉包は含めないが、`requires`の参照先のTASKがすべて`done`でなければ`implement`と同じく`blocked`とする。
  §6.4の4.: `requires`の参照先のTASKの`addresses`の参照先は、現在の起点の義務へ追加しない。

### 入力と起動

どちらも`verify TASK-001 --format json`。corpusは`SINGLE-068`と同じREQ-001、TECH-001、ADR-001、設定、ソース、テストに、次の2つのTASKを置く。
`SINGLE-068`との違いは、起点のTASK-001が`done`ではなく`open`で、`requires: [TASK-002]`を持つことと、先行のTASK-002を置くことである。
TASK-001は`REQ-001:AC-01`だけを`addresses`する（`AC-02`は意図して`addresses`しない。理由は上の`SINGLE-068`と同じ）。
`SINGLE-137`のTASK-002は関係を持たない。`SINGLE-138`のTASK-002は、起点のTASK-001が`addresses`しない`REQ-001:AC-02`を`addresses`する。
これにより「先行TASKの`addresses`の参照先を起点の義務へ加えない」確認（[`verify`仕様 §3](../../../../docs/03.詳細設計/03_操作仕様/03_verify.md#3-検証対象)の
「`requires`先はコンテキストの材料であり、その規範文またはTASKの`addresses`先をテストの義務へ追加しない」、関係・トレースモデル §6.4の4.）が空にならない。
`AC-02`は閉包の文書（REQ-001）が所有する規範文なので、誤って`requires`先の`addresses`をたどる実装は`AC-02`を対象規範文へ加え、
`tests/test_session.py`（`AC-02`を`covers`する）をテスト割当てへ入れる。

| fixture | TASK-001 | TASK-002 | 期待 |
|---|---|---|---|
| `SINGLE-137` | `open`、`requires: [TASK-002]` | `open`、関係なし | `blocked`／2、`CTX-TASK-DEPENDENCY-001` |
| `SINGLE-138` | `open`、`requires: [TASK-002]` | `done`、`addresses: [REQ-001:AC-02]` | `passed`／0、診断なし |

### 期待値の導き方

Coreの出力は根拠にせず、上の規範文と、`SINGLE-067`、`SINGLE-068`、`SINGLE-051`の既存の期待値の形から決めた。

`SINGLE-137`（`blocked`）:

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 結果の状態／終了コード | `blocked`／2 | 診断の結果への効果が`blocked`の1件だけ（診断レジストリ） |
| `targetResults[0].diagnostics` | `CTX-TASK-DEPENDENCY-001`／`error`／`blocked`の1件だけ | ADR-029、診断レジストリ。`CTX-STATE-001`は出さない（TASK-002は`open`で適用可能） |
| 発生元 | `kind: file`、`workspaceId: root`、`path: .spec/tasks/TASK-001.md`、`key: relations.requires` | 診断レジストリの発生元`file`。起点のTASKが宣言した`requires`が原因なので、`SINGLE-051`の`context`と同じキーにする |
| 診断の置き場所 | 検証対象の`diagnostics`。最上位の`diagnostics`は空 | 継続単位が`skip-target`（`SINGLE-067`と同じ） |
| `contextDigest` | `null` | `verify` §9: コンテキストを構成できない場合は`null` |
| `statements` | `[]` | 先行TASKの検査はコンテキストの構成より前で止めるため、`addresses`の参照先を展開しない。展開していない規範文を並べると、行っていない作業を主張することになる（`SINGLE-067`と同じ理由。下の「迷った点」を参照） |
| `bindingRefs`、`commands` | どちらも空。テストのコマンドを実行しない | `verify` §9、結果のフィールドの説明（実行計画の作成前に非成功となった検証対象は`bindingRefs: []`） |
| `summary` | `先行するTASK-002が状態openで、状態doneではありません` | 規範文を持たない文言のため、同じ診断コードの`context`操作の`SINGLE-051`にそろえた（`SINGLE-134`で決めた方針と同じ）。2026-10-12に文型を訂正した（末尾の節） |
| `suggestedAction` | `先行するTASK-002を完了して状態doneにするか、起点のTASKのフィールドrequiresから外してください` | 2026-10-12に足した。`SINGLE-051`と同じ文言（末尾の節） |

`SINGLE-138`（`passed`）:

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 結果の状態／終了コード | `passed`／0 | 先行TASKがすべて`done`なので`blocked`にしない（ADR-029、関係・トレースモデル §6.3）。テストは通る（`/bin/true`） |
| 診断 | 検証対象と最上位の両方で空。`CTX-TASK-DEPENDENCY-001`と`CTX-STATE-001`を返さない | 同上。起点のTASK-001は`open`で適用可能 |
| `statements` | `REQ-001:AC-01`だけ。TASK-002の`addresses`先の`AC-02`を含めない | 関係・トレースモデル §6.4の3.（TASKを起点にしたときは、`addresses`する規範文）。`requires`先のTASK-002の`addresses`先は義務へ加えない（同4.、`verify` §3） |
| `bindingRefs`、`commands` | `root::default`の1件。`tests`は`tests/test_auth.py`、`covers`は`REQ-001:AC-01`だけ | `SINGLE-068`と同じ。`AC-02`を`covers`する`tests/test_session.py`は入れない（`statements`にないので解決しない） |
| コンテキストの文書 | REQ-001、TASK-001、TECH-001の3件。TASK-002を含めない | §6.3: 起点のTASKの`requires`の閉包は含めない。`documents[]`はコードポイント辞書順 |
| TASK-001の`strongRelations` | `addresses`→`REQ-001:AC-01`、`requires`→`TASK-002`の2件 | 正規化仕様 §3.1の`strongRelations`: `relation`、`target`の順で辞書順（`addresses` < `requires`）。宣言した強い関係なので、閉包に含めなくても材料に残る |
| `contextDigest` | `sha256:61dfad7b7a0641f6485665066ad32f5e95e21ff7006164406fc159150d9fefd4` | 参照計算A（`verify_task_root_fixtures.py`のリテラル）と参照計算B（`digest_crosscheck`が入力の木構造から導出）の正規JSONが一致することを監査で確認した。TASK-002は文書の材料に入らず、TASK-001のフロントマターと`strongRelations`はTASK-002の`addresses`に依存しないので、TASK-002へ`addresses`を足してもハッシュ値は変わらない（足す前後で同じ値を確認した） |

先行TASKの状態だけが両者の違いなので、`SINGLE-137`は先行TASKが未完了であることの、`SINGLE-138`は先行TASKが`done`であることの単一の原因を固定する。
`SINGLE-138`は、Coreを誤って「先行TASKを持つ起点を無条件に`blocked`にする」実装にしても、「先行TASKの`addresses`の参照先を対象規範文へ加える」実装にしても通らない。

参照計算Bの`digest_crosscheck.closure`は、閉包の外のTASKが閉包の文書の規範文を`addresses`するエッジを、「閉包の外の強いエッジ」として拒否する。
`SINGLE-138`のTASK-002の`addresses`（`REQ-001:AC-02`）はこれに当たるため、目的`verify`でTASKを起点にしたときだけ、
起点が`requires`する先行TASKの`addresses`のエッジを、辿らない辺として記録する（既存の、起点の`requires`の記録と同じ書き方。
関係・トレースモデル §6.3、§6.4の4.）。適用範囲は、この組合せの先行TASKの`addresses`に限る。目的`implement`の先行TASK
（起点の`requires`の閉包として閉包へ入る）、`REQ`などを起点にした`verify`／`interpret`で閉包の外のTASKが`addresses`するエッジ、
閉包の外のTASKが`requires`で閉包の文書を指すエッジ、後続のTASKが起点を`requires`するエッジは、従来どおり拒否する
（`test_conformance_audit.py`の`test_closure_accepts_only_the_verify_task_root_prerequisite_addresses`が確かめる）。
既存のfixtureの期待値は変わらない。

### 監査の回帰試験

`test_conformance_audit.py`に、次の改変を監査が拒否することを加えた。`SINGLE-137`は診断の消去、診断コードの置換、状態の`passed`化、
`contextDigest`・`statements`・`bindingRefs`・`commands`の非空化、マニフェストの期待の`passed`化。`SINGLE-138`は状態の`blocked`化、
`CTX-TASK-DEPENDENCY-001`または`CTX-STATE-001`の追加、`statements`の削除と追加、`contextDigest`と`bindingRefs`の削除、
`AC-02`のテストの混入（`tests`、`covers`、`argv`）、マニフェストの期待の`blocked`化。先行TASK-002の`addresses`を入力側で消す、
または起点と同じ`REQ-001:AC-01`へ変えた場合も拒否する。さらに、先行TASKの状態を入力側で変えた場合（`SINGLE-137`を`done`・`cancelled`、
`SINGLE-138`を`open`・`cancelled`）も拒否する。

### 限界

- 修正前のCore（`targetexpand.py`をコミット`a869bbc7`の版〔修正のコミット`751169c1`の1つ前〕へ戻したもの）では、`SINGLE-137`は`passed`／0（`contextDigest`と`bindingRefs`、`commands`が非空、診断なし）となり、
  失敗することを確認した（陰性対照）。`SINGLE-138`は修正の前後とも通る。
- 目的`verify`のTASK起点で、`requires`の先行TASKの`addresses`の参照先を対象規範文へ加える変異体のCore（作業ツリー外のコピー）では、
  `SINGLE-138`が失敗する（`AC-02`が`statements`と`covers`に入り、`tests/test_session.py`が割当てへ入る）。`SINGLE-137`は変異の前に止まるので通る。
- 先行TASKが`cancelled`の場合、先行TASKが複数ある場合、先行TASKがさらに`requires`を持つ場合は固定しない。
- 複合ワークスペースでの先行TASKの参照（修飾ID）は固定しない。

## 2026-10-06追記: TASKを起点にした目的`verify`で`refines`する状態`draft`の文書を閉包へ含めない（`SINGLE-143`）

### 追加の理由（実装の確認事項C16）

[関係・トレースモデル §6.1](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#61-interpret)の末尾は、
「`implement`と`verify`は、`refines`する状態`draft`の文書を閉包へ含めない」と定める。Coreは、`interpret`だけの規則（6.の`advisory`）を
`verify`にも適用し、TASKを起点にした`verify`で、`draft`の文書の状態を適用可否として検査して`CTX-STATE-001`（`blocked`／2）にしていた。
また、`draft`の文書のテスト対応をテスト済みに数え、`verify`の材料の`applicability`は常に`applicable`なので、`context --purpose verify`と
ハッシュ値が食い違い得た。既存のTASK起点の`verify`のfixture（`SINGLE-068`、`137`、`138`、`110`）には、`refines`する`draft`の文書を持つものがなかった。
`SINGLE-143`は、`SINGLE-142`（目的`implement`、`context`）と対になる`verify`のfixtureである。

### 入力と起動

`verify TASK-001 --format json`（設定をステージする。`SINGLE-138`と同じ）。corpusは`corpus_draft_excluded_task()`である。

| 文書 | 状態 | 内容 |
|---|---|---|
| TASK-001 | `open` | `addresses: [REQ-001:AC-01]`。`requires`はない |
| REQ-001 | `approved` | `REQ-001:AC-01`（`MUST`）を1件持つ。`tests/test_root.py`が`REQ-001:AC-01`を`covers`する |
| TECH-005 | `draft` | `TECH-005:AC-01`（`MUST`）を1件持つ。`refines: [REQ-001]`（文書単位。`SINGLE-142`は規範文単位）。`tests/test_candidate.py`が`REQ-001:AC-01`と`TECH-005:AC-01`を`covers`する |

TECH-005のテスト対応が`REQ-001:AC-01`を`covers`するのは、`draft`の文書のテストを実行しないことを、コマンドの`argv`で判別できるようにするためである。

### 期待値の導き方（Coreの出力を根拠にしない）

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 結果の状態／終了コード | `passed`／0 | `TECH-005`は閉包の外なので状態を検査しない（§6.1の末尾、§10）。TASK-001は`open`で先行TASKがない。テストは通る（`/bin/true`） |
| 診断 | 検証対象と最上位の両方で空。`CTX-STATE-001`を返さない | 同上 |
| `statements` | `REQ-001:AC-01`だけ | §6.4の3.（TASKを起点にしたときは、`addresses`する規範文と、その具体化文書の規範文）。`draft`のTECH-005は具体化文書に加えない |
| `bindingRefs`、`commands` | `root::default`の1件。`tests`は`tests/test_root.py`だけ、`argv`は`["/bin/true", "tests/test_root.py"]`、`covers`は`REQ-001:AC-01` | `verify` §3〜§9（対象規範文のテスト対応から、閉包の文書の`tests[]`だけを集める）。`tests/test_candidate.py`は閉包の外の文書のテスト対応で、実行しない |
| コンテキストの文書 | TASK-001、REQ-001の2件 | §6.3（起点のTASKの`addresses`の参照先を所有する文書を含める）。TECH-005は含めない |
| `contextDigest` | `sha256:4a6404ef2cc326225d2110810d3bb7fa1e1a285590692b09280ec7bc242f49c6` | 材料は目的`verify`、`documents[]`はREQ-001、TASK-001（コードポイント辞書順）、コマンドは`default`の1件。参照計算Aと、入力の木構造から導く参照計算Bの正規JSONの一致を監査で確認した。TECH-005の材料への混入は、`applicability`を何にしても材料の文書の集合が変わるのでハッシュ値が変わる |

参照計算Bの修正は`SINGLE-142`の節（上の`共通の対象展開と参考（advisory）の提示のレビュー記録.md`）と同じで、`implement`と`verify`で閉包へ含めない`draft`の文書の
`refines`のエッジを、辿らない辺として記録する。

### 監査の検査と限界（C16）

`check_contract`の`check_draft_excluded`が、結果のどこにもTECH-005と`test_candidate`が現れないこと、`CTX-STATE-001`がないこと、
対象規範文とコマンドが上の値であることを確かめる。回帰試験は、`tests/test_candidate.py`の混入、`blocked`化、ハッシュ値の改変、
`TECH-005:AC-01`の混入、マニフェストの期待の`blocked`化を拒否することを確かめる。

- 修正前のCore（コミット`90ba92a3`の`targetexpand.py`）では失敗する。TECH-005の状態検査で`blocked`／2（`CTX-STATE-001`）となり、`contextDigest`は`null`、
  `statements`と`bindingRefs`と`commands`は空になる（陰性対照）。
- 修正前のCoreのハッシュ値の食い違い（`verify`の材料の`applicability`が常に`applicable`）は、この`SINGLE-143`では現れない。
  `blocked`が先に起きるためである。起点がREQで`draft`の文書を`refines`される`verify`は、修正前のCoreでは状態を検査せず、`draft`のテストを実行して
  `context --purpose verify`とハッシュ値が食い違う（作業ツリー外で確認した）が、このfixtureでは固定しない。
- 起点がREQ、TECH、規範文の`verify`、`draft`の文書が複数ある場合、`draft`の文書を`addresses`するTASKがある場合は固定しない。
- TASKを起点にした`implement`で、`draft`の文書が閉包の文書を`refines`する場合は固定せず、Coreの単体試験
  （`tests/bitz-core/test_targetexpand.py`の`DraftRefinementPurposeTests`）だけで確かめる。
- 期待値はCoreを実行せずに決めた。Coreとの一致の確認は、期待値を決めた後に行い、Gate Bで判定する。

## 2026-10-07追記: 先行TASKの`cancelled`と推移的なTASK、`requires`の閉包の適用可能性（`SINGLE-144`〜`146`）

### 追加の理由（C12、C15）

C12とC15は、既存のfixtureの期待値を変えない欠陥の修正であり、fixtureは追加だけである（ADR-051の「追加」）。
次の2点は、どのfixtureも固定していなかったため、fixtureが通ったまま欠陥が残っていた。

- **C12**: 目的`implement`でTASKを起点にしたとき、先行TASK（起点の`requires`が直接指すTASK）が`cancelled`だと、Coreは
  `CTX-TASK-DEPENDENCY-001`に加えて、同じ原因の`CTX-STATE-001`も返していた。また、`requires`の閉包で推移的に到達しただけの
  `cancelled`のTASKを、`CTX-STATE-001`で`blocked`にしていた。既存の`SINGLE-051`は先行TASKが`open`の場合だけを、
  `SINGLE-134`は先行TASKが`done`で`requires`を持たない場合だけを固定する。
- **C15**: 目的`verify`でTASKを起点にしたとき、コンテキストへ含めない起点の`requires`の閉包の文書の適用可能性を検査していなかった。
  状態`draft`のREQを`requires`する、状態`done`のTASKの`verify`が`passed`になった。`SINGLE-137`と`SINGLE-138`は先行TASKの状態を、
  `SINGLE-143`は閉包の中の`refines`する`draft`の文書を固定するが、起点の`requires`が指す、コンテキストの外のREQやTECHの状態は
  固定していなかった。

根拠にした規範文は次のとおりである（ユーザーが承認した読みの確定を、2026-10-07に[関係・トレースモデル §6.2・§6.3](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#62-implement)へ明記した）。

- [ADR-029](../../../../docs/02.設計書/10_決定記録/ADR-029_TASKの先行依存の状態ガード.md)の`Decision`の1番目と2番目の項目: 先行TASKの未完了は`CTX-TASK-DEPENDENCY-001`で示す。
  4番目の項目: 本決定が足すのは、`requires`の参照先がTASKである場合の状態ガードだけである。
- [ADR-036](../../../../docs/02.設計書/10_決定記録/ADR-036_SDDフローの取止めと不採用履歴の保持.md)の`Decision`の8番目の項目: 別のTASKの`requires`の参照先にある`cancelled`の
  TASKは「未充足」とし、診断`CTX-TASK-DEPENDENCY-001`（`blocked`）で示す。`CTX-STATE-001`は起点にした場合の診断である。
- 関係・トレースモデル §6.2: 検査する先行TASKは、起点のTASKの`requires`が直接指すTASKだけである。`requires`の閉包で推移的に到達したTASKの状態は検査しない。
- [診断レジストリ](../../../../docs/03.詳細設計/00_共通契約/05_診断レジストリ.md) §2: 1つの元の原因から、同義の診断を複数生成しない（主診断の規則）。
- [ADR-034](../../../../docs/02.設計書/10_決定記録/ADR-034_TASKの完了終端とdoneのTASKを起点とする操作の確定.md)の`Decision`の5番目の項目:
  `done`のTASKの`addresses`の参照先と`requires`の閉包には、通常の適用可能性の検査を行う。関係・トレースモデル §6.3: 起点のTASKの`requires`の閉包の文書
  （TASKを除く）は、コンテキストへ含めないが、適用可能性を検査する。
- [文書・フロントマター・状態仕様 §7](../../../../docs/03.詳細設計/02_仕様文書モデル/02_文書・フロントマター・状態仕様.md#7-適用可能性): 規範的な強い関係の参照先にできるのは`approved`のREQとTECHなどだけである
  （`draft`のREQは適用できない）。[`verify`仕様 §4](../../../../docs/03.詳細設計/03_操作仕様/03_verify.md#4-処理)の手順2: 各検証対象の起点と、強い関係の参照先の適用可能性を確認する。

### 入力と起動

| fixture | 起動 | 文書 | 期待 |
|---|---|---|---|
| `SINGLE-144` | `context TASK-001 --purpose implement --format json` | TASK-001（`open`、`requires: [TASK-002]`、`addresses: [REQ-001:AC-01]`）、TASK-002（`cancelled`）、REQ-001（`approved`、`MUST`1件、テスト対応なし） | `blocked`／2、`CTX-TASK-DEPENDENCY-001`だけ |
| `SINGLE-145` | `context TASK-001 --purpose implement --format json` | TASK-001（`open`、`requires: [TASK-002]`、`addresses: [REQ-001:AC-01]`）、TASK-002（`done`、`requires: [TASK-003]`）、TASK-003（`cancelled`）、REQ-001（`SINGLE-144`と同じ） | `passed_with_warnings`／0、状態の診断なし |
| `SINGLE-146` | `verify TASK-001 --format json`（設定をステージする） | TASK-001（`done`、`requires: [REQ-002]`、`addresses: [REQ-001:AC-01]`）、REQ-001（`approved`、`tests/test_root.py`が`REQ-001:AC-01`を`covers`する）、REQ-002（`draft`、`MUST`1件）、`tests/test_root.py` | `blocked`／2、REQ-002の`CTX-STATE-001`だけ |

`SINGLE-144`と`SINGLE-145`の先行TASKは、`SINGLE-134`にならい、`addresses`もテスト対応も持たせない。先行TASKの対象のREQが閉包へ入るかどうかという
別の論点を混ぜないためである。`SINGLE-145`のREQ-001にテスト対応を置かないのも`SINGLE-134`と同じで、置くと未テストの警告が消え、
「診断が状態の診断ではなくカバレッジの警告1件だけ」であることを固定できなくなる。`SINGLE-146`のREQ-001にテスト対応を置くのは、
`blocked`の原因がREQ-002の適用可能性だけであることを示すためである（未テストの`MUST`は目的`verify`で`blocked`になり、原因が重なる）。

### 期待値の導き方（Coreの出力を根拠にしない）

`SINGLE-144`（`blocked`）。`SINGLE-051`の期待値の形に、REQ-001だけが加わる。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 結果の状態／終了コード | `blocked`／2 | 診断の結果への効果が`blocked`の1件だけ |
| `diagnostics` | `CTX-TASK-DEPENDENCY-001`／`error`／`blocked`の1件だけ。`CTX-STATE-001`を返さない | ADR-029、ADR-036の`Decision`の8番目の項目。同じ原因（TASK-002が`done`でない）を主診断の規則により1件にする。`CTX-STATE-001`はTASK-002を起点にしたときの診断である |
| 発生元 | `kind: file`、`workspaceId: root`、`path: .spec/tasks/TASK-001.md`、`key: relations.requires` | 診断レジストリの発生元`file`。原因は起点のTASKが宣言した`requires`で、`SINGLE-051`と同じキー |
| `summary` | `先行するTASK-002が状態cancelledで、状態doneではありません` | 規範文を持たない文言で、`SINGLE-051`、`SINGLE-137`にそろえた。先行TASKの状態だけが`SINGLE-051`、`SINGLE-137`（`open`）と異なる。2026-10-12に文型を訂正した（末尾の節） |
| `suggestedAction` | `先行するTASK-002を完了して状態doneにするか、起点のTASKのフィールドrequiresから外してください` | 2026-10-12に足した。`SINGLE-051`と同じ文言（末尾の節） |
| 本体 | `contextDigest: null`、`resolution.complete: false`、`documents: []`、制約台帳とカバレッジは空 | `SINGLE-051`と同じ。コンテキストを構成する前に止まる |

`SINGLE-145`（`passed_with_warnings`）。`SINGLE-134`の期待値の形に、距離2のTASK-003が加わる。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 状態／終了コード | `passed_with_warnings`／0 | 検査する先行TASKは直接の参照先のTASK-002（`done`）だけで、TASK-003の状態は検査しないので`blocked`の診断がない（関係・トレースモデル §6.2） |
| `contextDocuments`の順 | TASK-001、REQ-001、TASK-002、TASK-003 | 閉包は起点の`addresses`と`requires`の閉包（§6.2）。起点が距離0、REQ-001（`addresses`）とTASK-002（`requires`）が距離1、TASK-003（TASK-002の`requires`）が距離2。距離が同じなら種別REQ、TECH、ADR、TASKの順（§7の6.） |
| 役割 | TASK-001は`root`、REQ-001は`requirement`、TASK-002とTASK-003は`work` | §7の役割の表（起点以外のTASKは`work`） |
| 提示形式 | すべて`full` | `context`仕様 §5（`root`、`work`、`requirement`は`full`。距離2でも役割`work`は`full`） |
| `reachedBy` | `root`、`addresses:TASK-001`、`requires:TASK-001`、`requires:TASK-002` | `context`仕様 §5（到達したエッジを`<relation>:<宣言した文書のID>`で表す） |
| 対象規範文 | `REQ-001:AC-01`だけ | §6.4の3.と4.（TASKを起点にしたときは`addresses`する規範文だけ。`requires`の参照先のTASKの`addresses`は義務へ加えない） |
| カバレッジ | `must`の`total`と`addressed`が`REQ-001:AC-01`、`tested`は空、`untested`が`REQ-001:AC-01`、`unaddressed`は空 | §8（閉包にある起点のTASK-001が`addresses`するので対応済み。閉包に`tests[].covers`がないので未テスト） |
| 診断 | `CTX-COVERAGE-TEST-001`／`warning`／`passed_with_warnings`が1件。`source`は`REQ-001.md`。`CTX-STATE-001`、`CTX-TASK-DEPENDENCY-001`を返さない | 診断レジストリの`CTX-COVERAGE-TEST-MUST-IMPLEMENT`。`summary`は`SINGLE-134`と同じ |
| `contextDigest` | `sha256:56d80bbfdee494195e3d16aa0ccd0ae13f61d4b9091b8aa8e4d593eb33707242` | 参照計算A（`expansion_fixtures.py`のリテラル）と参照計算B（`digest_crosscheck`が入力の木構造から導出）の正規JSONが一致することを監査で確認した。`documents[]`はコードポイント辞書順でREQ-001、TASK-001、TASK-002、TASK-003。4件とも`applicability`は`applicable`（`advisory`は置換済みの起点と`refines`する`draft`の文書、`replacement`は置換済みの起点の後継に限る。正規化仕様 §3.1）。目的`implement`のため`settings.verifyTimeouts`と`settings.commands`は空 |

`SINGLE-146`（`blocked`）。`SINGLE-137`の期待値の形で、診断だけが異なる。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 結果の状態／終了コード | `blocked`／2 | 診断の結果への効果が`blocked`の1件だけ |
| `targetResults[0].diagnostics` | `CTX-STATE-001`／`error`／`blocked`の1件だけ。最上位の`diagnostics`は空 | 関係・トレースモデル §6.3、ADR-034の`Decision`の5番目の項目、状態仕様 §7（`draft`のREQは強い関係の参照先にできない）。診断レジストリの継続単位は`skip-target` |
| 発生元 | `kind: file`、`workspaceId: root`、`path: .spec/requirements/REQ-002.md`。`key`は置かない | 適用できない文書のファイルを発生元にする。`SINGLE-052-02`（`CTX-STATE-SUPERSEDED-001`の依存先）と同じ形。`CTX-STATE-001`の既存の期待値（`SINGLE-067`）も`key`を持たない |
| `contextDigest` | `null` | コンテキストを構成できない（`verify` §9）。`requires`の閉包はそもそもコンテキストへ含めないが、適用可能性の検査で止まる |
| `statements` | `[]` | 検査はコンテキストの構成より前で止まるため、`addresses`の参照先の対象規範文を展開しない（`SINGLE-067`、`SINGLE-137`と同じ理由） |
| `bindingRefs`、`commands` | どちらも空。テストを開始しない | `verify` §9、`verify`仕様 §4の手順4（コンテキストが通過状態の検証対象だけ`bindingRefs[]`を作る） |
| `summary` | `REQ-002は状態draftのため目的verifyに適用できません` | 規範文を持たない文言。下の「`summary`と発生元の扱い」を参照。2026-10-12に文型を訂正した（末尾の節） |

### `summary`と発生元の扱い

`summary`は「人に向けた短い説明」（結果・診断・終了コードの仕様 §4）であり、規範文を持たない。比較には含まれるので、`SINGLE-144`の`summary`は既存の
`SINGLE-051`にそろえた。`SINGLE-146`の`CTX-STATE-001`には、規範文にも既存のfixtureにも、依存先の適用不能を表す文言がない
（`SINGLE-067`は起点の`cancelled`で、文言が異なる）。このため、当時はCoreが`CTX-STATE-001`の依存先に使う既存の文言
（`<ID>は現在のpurposeに適用できません`）をそのまま使った。文言を観測して期待値にしたことになっていたので、2026-10-12に、管理者が承認した文型
`<ID>は状態<状態>のため目的<目的>に適用できません`へ訂正した（末尾の節）。
`source.path`を適用できない文書（REQ-002）にしたのは、`SINGLE-052-02`の前例に合わせた読みである。起点のTASKの`requires`の宣言を発生元にする案
（`SINGLE-137`と同じ`TASK-001.md`と`relations.requires`）もあり得るが、診断レジストリは`file`だけを定めるので、どちらの読みも規範文に反しない。

### 監査の検査と回帰試験

- `context_failure_fixtures.py`の`check_cancelled_prerequisite`（`SINGLE-144`）: 診断が`CTX-TASK-DEPENDENCY-001`だけで、発生元が起点のTASKの`relations.requires`であること。
- `expansion_fixtures.py`の`check_contract`（`SINGLE-145`）: 診断が未テストの警告1件だけで、TASK-002とTASK-003が役割`work`、提示形式`full`、状態`done`と`cancelled`で
  コンテキストへ含まれること。参照計算Bの閉包の並びと正規JSONの一致も確認する。
- `verify_task_root_fixtures.py`の`check_inapplicable_closure`と`check_state_inputs`（`SINGLE-146`）: `CTX-STATE-001`だけで`blocked`、`contextDigest`・
  `statements`・`bindingRefs`・`commands`が空であること。入力は、起点が`done`で`requires`がREQ-002だけ、REQ-002が`draft`、REQ-001が`approved`でテスト対応を持つこと。
- `test_conformance_audit.py`の回帰試験は、`SINGLE-144`の診断の置換・追加（`CTX-STATE-001`を重ねる）・消去、状態の改変、`blocked`の取消し、入力の修復
  （TASK-002を`done`・`open`へ）を拒否することを確かめる。`SINGLE-145`は、推移的なTASK-003の閉包からの除外・役割の改変、`CTX-STATE-001`と
  `CTX-TASK-DEPENDENCY-001`の追加・置換、状態の`blocked`化を拒否する。`SINGLE-146`は、`passed`化、診断の消去・置換・追加、発生元の改変、
  `contextDigest`・`statements`・`bindingRefs`・`commands`の非空化、入力の修復（REQ-002を`approved`へ、`requires`を消す、起点を`open`へ）を拒否する。

### 限界

- 修正前のCore（`targetexpand.py`をコミット`863b5b33`の版へ戻したもの。作業ツリーの外のコピーで確認した）では、3件とも失敗する（陰性対照）。
  `SINGLE-144`は診断が2件（`CTX-TASK-DEPENDENCY-001`と`CTX-STATE-001`）、`SINGLE-145`は推移的な`cancelled`のTASK-003の`CTX-STATE-001`で`blocked`／2、
  `SINGLE-146`は`passed`／0（`contextDigest`と`bindingRefs`と`commands`が非空）になる。修正後のCoreは3件とも通る。
- 先行TASKが複数ある場合、先行TASKが`cancelled`かつ`done`の混在、推移的なTASKが`open`の場合は固定しない（推移的なTASKの状態を検査しないことは、`cancelled`で代表させた）。
- `SINGLE-146`は、適用できない文書が`draft`のREQである場合だけを固定する。`outdated`、`rejected`、置換済みのREQまたはTECH、`accepted`でないADR、
  `requires`の閉包の深い位置にある適用できない文書（起点の`requires`の参照先ではなく、その先）は固定しない。
- 目的`implement`で起点のTASKの`requires`の閉包の文書が適用できない場合は、既存の`CTX-STATE-001`の経路で、このfixtureでは固定しない。
- `SINGLE-146`の`summary`を除き、期待値はCoreを実行せずに決めた。`summary`は規範文を持たないため、Coreの既存の文言を採った（上の「`summary`と発生元の扱い」）。Coreとの一致の確認は、期待値を決めた後に行い、Gate Bで判定する。
- 状態が`accepted`でないADRを起点のTASKの`requires`の閉包に持つ`verify`は、§4の型制約（`CTX-RELATION-TYPE-001`）で扱い、このfixtureでは固定しない。推移的に到達したADRの扱いは、実装の確認事項として別に扱う。

## 2026-10-07追記: 状態が`accepted`でないADRへの`requires`を型制約で返す（`SINGLE-147`〜`149`）

### 追加の理由（C17）

C17は、既存のfixtureの期待値を変えない欠陥の修正であり、fixtureは追加だけである（ADR-051の「追加」）。次の3点は、どのfixtureも固定していなかった。

- 状態が`accepted`でないADR（`proposed`など）への`requires`を、Coreは状態の検査の`CTX-STATE-001`（`blocked`）で返していた。
  [関係・トレースモデル §4](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#4-型制約)は、`accepted`のADRを状態を含む型制約と定め、
  `accepted`以外の状態のADRへの`requires`を`CTX-RELATION-TYPE-001`（`failed`）とする。
- 状態の診断があると、Coreは型制約の検査を打ち切っていた。独立した別の原因の診断を併記していなかった。
- 目的`verify`でTASKを起点にしたとき、コンテキストへ含めない起点の`requires`の閉包の文書の強い関係は、型制約を検査していなかった
  （推移的に到達した`proposed`のADRで`passed`になった）。

既存の`SINGLE-021`は、`check`の型制約（REQから`TECH`への`refines`）だけを固定する。`context`と`verify`のADRの状態を含む型制約は、固定するfixtureがなかった。

根拠にした規範文は次のとおりである。

- 関係・トレースモデル §4: 表の`accepted`のADRは状態を含む型制約であり、`requires`の参照先が`accepted`以外の状態のADRであれば`CTX-RELATION-TYPE-001`とする。
  `accepted`以外の状態にある文書の適用可能性は、本節の型制約では扱わず、`context`の`CTX-STATE-*`で扱う。
- 関係・トレースモデル §5.1: 1つの関係のエッジは、最初に成立した主診断を1件だけ返す。参照先が存在して型の組が不適合なら`CTX-RELATION-TYPE-001`（6.）。
  関係・トレースモデル §6.3: 状態が`accepted`でないADRへの強い関係は、§4の型制約で扱う。
- [`context`仕様 §3](../../../../docs/03.詳細設計/03_操作仕様/01_context.md#3-処理): 状態の検査（`CTX-STATE-*`）と型制約の検査（`CTX-RELATION-TYPE-001`など）は、一方が非成功でも他方を行い、
  独立した元の原因として両方の診断を返す。状態が`accepted`でないADRへの`requires`は、状態の検査ではなく型制約で扱う。
- [診断レジストリ](../../../../docs/03.詳細設計/00_共通契約/05_診断レジストリ.md)の`RELATION-TYPE`: `CTX-RELATION-TYPE-001`、`error`、`failed`、発生元`file`、継続単位`skip-edge`、優先順位320。
  `CTX-STATE-INAPPLICABLE`: `CTX-STATE-001`、`error`、`blocked`、発生元`file`、継続単位`skip-target`、優先順位411。
- [結果・診断・終了コード](../../../../docs/03.詳細設計/00_共通契約/01_結果・診断・終了コード.md) §3: 複数の結果は最悪値（`error > failed > blocked > ...`）にまとめる。
  §4: 関係のエッジを単位とする診断（`CTX-RELATION-TYPE-001`を含む）は`evidence`に参照先を宣言どおりの文字列で持つ。§7: 診断の順序は`path`、`line`、`column`、`code`の辞書順。
  §6.1: 独立した原因はそれぞれ別に返す。`verify`でコンテキストが非成功のときは、検証対象の`diagnostics`へ置き、`bindingRefs`を空にする。

### 入力と起動

| fixture | 起動 | 文書 | 期待 |
|---|---|---|---|
| `SINGLE-147` | `context TASK-001 --purpose implement --format json` | TASK-001（`open`、`requires: [ADR-001]`、`addresses: [REQ-001:AC-01]`）、REQ-001（`approved`、テスト対応なし）、ADR-001（`proposed`） | `failed`／1、`CTX-RELATION-TYPE-001`の1件だけ |
| `SINGLE-148` | `context REQ-001 --purpose implement --format json` | REQ-001（`approved`、`requires: [REQ-002, ADR-001]`）、REQ-002（`draft`）、ADR-001（`proposed`） | `failed`／1、`CTX-RELATION-TYPE-001`と`CTX-STATE-001`の2件 |
| `SINGLE-149` | `verify TASK-001 --format json`（設定をステージする） | TASK-001（`done`、`requires: [REQ-002]`、`addresses: [REQ-001:AC-01]`）、REQ-001（`approved`、`tests/test_root.py`が`REQ-001:AC-01`を`covers`する）、REQ-002（`approved`、`requires: [ADR-001]`）、ADR-001（`proposed`）、`tests/test_root.py` | `failed`／1、`CTX-RELATION-TYPE-001`の1件だけ、テストを開始しない |

`SINGLE-147`のREQ-001にテスト対応を置かないのは、`SINGLE-144`と同じ形にそろえるためである（目的`implement`では未テストは警告であり、コンテキストを構成する前に止まるので結果に現れない）。
`SINGLE-148`のREQ-002は`draft`で、TASKを経由しない。起点がREQなので先行TASKの論点が入らず、状態の診断の原因がREQ-002の適用可能性だけになる。
`SINGLE-149`のREQ-001にテスト対応を置くのは、`SINGLE-146`と同じく、非成功の原因がREQ-002からADR-001への`requires`だけであることを示すためである
（未テストの`MUST`は目的`verify`で`blocked`になり、原因が重なる）。`SINGLE-149`のTASK-001はADR-001を直接`requires`せず、`approved`のREQ-002を経由して推移的に到達する。
REQ-002は`approved`なので、REQ-002自体の適用可能性（状態の診断）は成り立ち、型制約の1件だけが原因になる。

### 期待値の導き方（Coreの出力を根拠にしない）

`SINGLE-147`（`failed`）。`SINGLE-144`の期待値の形（コンテキストを構成する前に止まる非成功）に、診断だけが異なる。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 結果の状態／終了コード | `failed`／1 | 診断の結果への効果が`failed`の1件だけ（結果・診断・終了コード §3） |
| `diagnostics` | `CTX-RELATION-TYPE-001`／`error`／`failed`の1件だけ。`CTX-STATE-001`を返さない | 関係・トレースモデル §4・§5.1。`proposed`のADRへの`requires`は、同じ原因（参照先ADRが`accepted`でない）を型制約の主診断1件で返す。`context` §3 |
| 発生元 | `kind: file`、`workspaceId: root`、`path: .spec/tasks/TASK-001.md`、`key: relations.requires` | 診断レジストリ`RELATION-TYPE`の発生元`file`。原因は関係を宣言したTASK-001の`requires`。`SINGLE-021`（関係を宣言したREQ-001の`relations.refines`）と同じ形 |
| `evidence` | `ADR-001` | 結果・診断・終了コード §4（関係のエッジを単位とする診断は、`evidence`に参照先を宣言どおりに持つ） |
| `summary` | `TASKから状態proposedのADRへの関係型requiresは許可されません` | 規範文を持たない文言。`SINGLE-021`の形で、参照先のADRの部分にだけ状態を添える。下の「`summary`の扱い」を参照。2026-10-12に状態を添えた（末尾の節。変更後の文言は[Coreの出力文言のレビュー記録](../../Coreの出力文言のレビュー記録.md)で管理者が承認した値である） |
| `resolution` | `complete: false`、`documentCount: 0`、`unresolvedStrongRelations: 1` | コンテキストを構成する前に止まるので`complete`は偽、`documents`は空。型制約を満たさない強い関係のエッジ1件を未解決として数える（ユーザー決定。結果の`resolution.unresolvedStrongRelations`は、型制約と関係の不在の件数） |
| 本体 | `contextDigest: null`、`documents: []`、制約台帳とカバレッジは空 | `SINGLE-144`と同じ |

`SINGLE-148`（`failed`）。2件の診断が独立した原因であることを固定する。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 結果の状態／終了コード | `failed`／1 | 診断の効果は`failed`と`blocked`。最悪値は`failed`（結果・診断・終了コード §3の`failed > blocked`） |
| `diagnostics` | `CTX-RELATION-TYPE-001`（REQ-001、`relations.requires`、`evidence: ADR-001`）、`CTX-STATE-001`（REQ-002のファイル）の順で2件 | `context` §3（状態の検査と型制約の検査は一方が非成功でも他方を行い、独立した元の原因として両方の診断を返す）。原因は別のエッジ（REQ-001から`REQ-002`と`ADR-001`）で、同義の診断の重複ではない。順序は`path`の辞書順（`.spec/requirements/REQ-001.md` < `.spec/requirements/REQ-002.md`）で決まる（結果・診断・終了コード §7） |
| `CTX-STATE-001`の発生元 | `kind: file`、`path: .spec/requirements/REQ-002.md`。`key`と`evidence`は置かない | 適用できない文書のファイルを発生元にする。`SINGLE-146`、`SINGLE-052-02`と同じ形。エッジ単位の診断の一覧に`CTX-STATE-001`はなく、`evidence`は要らない |
| `ADR-001`の`CTX-STATE-001`を返さない | 診断は2件だけ | 関係・トレースモデル §4、`context` §3（状態が`accepted`でないADRへの`requires`は、状態の検査ではなく型制約で扱う）。ADR-001について状態の診断を重ねない |
| `resolution` | `complete: false`、`documentCount: 0`、`unresolvedStrongRelations: 1` | 未解決の強い関係は型制約のエッジ1件（REQ-001からADR-001）だけ。REQ-002は参照先として解決でき、適用できないだけで未解決ではない |

`SINGLE-149`（`failed`）。`SINGLE-146`の期待値の形で、診断と結果の状態が異なる。

| 項目 | 期待値 | 根拠 |
|---|---|---|
| 結果の状態／終了コード | `failed`／1。`targetResults[0].status`も`failed` | 診断の結果への効果が`failed`の1件だけ |
| `targetResults[0].diagnostics` | `CTX-RELATION-TYPE-001`／`error`／`failed`の1件だけ。最上位の`diagnostics`は空 | 関係・トレースモデル §4・§6.3（コンテキストへ含めない起点の`requires`の閉包の文書も、強い関係の型制約を検査する）。結果・診断・終了コード §6.1（検証対象の`diagnostics`へ置く） |
| 発生元 | `kind: file`、`workspaceId: root`、`path: .spec/requirements/REQ-002.md`、`key: relations.requires` | 関係を宣言した文書は、`requires`でADR-001を指すREQ-002である。TASK-001は宣言していない |
| `evidence` | `ADR-001` | 結果・診断・終了コード §4 |
| `summary` | `REQから状態proposedのADRへの関係型requiresは許可されません` | 参照元の型はREQ（REQ-002）。`SINGLE-021`の形で、参照先のADRの部分にだけ状態を添える。2026-10-12に状態を添えた（末尾の節） |
| `contextDigest`、`statements`、`bindingRefs`、`commands` | `null`、`[]`、`[]`、`[]`。テストを開始しない | `verify` §9、`SINGLE-146`と同じ理由（検査はコンテキストの構成より前で止まる） |

### `summary`の扱い

`CTX-RELATION-TYPE-001`の`summary`は規範文を持たない。比較には含まれるので、既存の`SINGLE-021`の形（型の名前を使う）にそろえた。ただし、`SINGLE-021`は型の組そのものが不許可
（REQからTECHへの`refines`）であるのに対し、`SINGLE-147`〜`149`は、型の組（TASK、REQから`ADR`への`requires`）は許可されており、参照先ADRの状態が`accepted`でないことが原因である。
当時の文言（`TASKからADRへの関係型requiresは許可されません`）は、原因が状態であることを表さなかった。
2026-10-12に、参照先のADRの部分にだけ状態を添える文型（`TASKから状態proposedのADRへの関係型requiresは許可されません`）へ訂正した（末尾の節）。

### 監査の検査と回帰試験

- `context_failure_fixtures.py`の`check_type_constraint`と`check_type_inputs`（`SINGLE-147`、`SINGLE-148`）: 診断のコードの並び（型制約だけ、型制約と状態）、`failed`、`evidence`、
  発生元の文書と`relations.requires`、`unresolvedStrongRelations`が1であること。入力は、起点が`proposed`のADR-001を`requires`し、`SINGLE-148`はREQ-002が`draft`であること。
- `verify_task_root_fixtures.py`の`check_type_closure`と`check_type_inputs`（`SINGLE-149`）: `CTX-RELATION-TYPE-001`だけで`failed`、`contextDigest`・`statements`・`bindingRefs`・`commands`が空、
  発生元がREQ-002の`relations.requires`であること。入力は、起点が`done`でREQ-002だけを`requires`し、REQ-002が`approved`でADR-001だけを`requires`し、ADR-001が`proposed`であること。
- `test_conformance_audit.py`の回帰試験は、`CTX-STATE-001`への置換、診断の消去と併記の片方の消去、順序の入れ替え、`blocked`化、`evidence`と`key`の消去、`unresolvedStrongRelations`の改変、
  `passed`化、`contextDigest`・`statements`・`bindingRefs`・`commands`の非空化、入力の修復（ADR-001を`accepted`へ、`requires`を消す、状態を変える）を拒否することを確かめる。

### 限界

- 修正前のCore（`targetexpand.py`、`context.py`、`verify.py`をコミット`60c3d849`の版へ戻したもの。作業ツリーの外のコピーで確認した）では、3件とも失敗する（陰性対照）。
  `SINGLE-147`は`CTX-STATE-001`（ADR-001）の`blocked`／2、`SINGLE-148`はADR-001とREQ-002の`CTX-STATE-001`の2件の`blocked`／2、`SINGLE-149`は`passed`／0になる。修正後のCoreは3件とも通る。
- `proposed`のADRだけを固定する。`rejected`、`superseded`のADR、ADRが置換済みの場合は固定しない。`accepted`のADRへの`requires`が型制約を満たすことは、既存のfixture（`SINGLE-042`など）が通過している。
- `SINGLE-147`は目的`implement`のTASK起点、`SINGLE-148`は目的`implement`のREQ起点、`SINGLE-149`は目的`verify`のTASK起点の、推移的に到達した1段（TASK-001からREQ-002、REQ-002からADR-001）だけを固定する。
  目的`interpret`、TASK起点の`requires`が直接ADRを指す場合の`verify`、深い閉包は固定しない。
- 型制約の診断が複数の起点の文書から出る場合の並び、同じ`source.key`に複数の`evidence`が並ぶ場合は固定しない（既存の並べ替えの規則を変えない）。
- `SINGLE-148`は、状態の診断と型制約の診断がどちらも1件の場合だけを固定する。状態の診断が複数の場合は固定しない。
- 先の追記の「限界」の最後の項目（状態が`accepted`でないADRを起点のTASKの`requires`の閉包に持つ`verify`は固定しない）は、`SINGLE-149`で固定した。
- `summary`は規範文を持たない。期待値はCoreを実行せずに決めた。Coreとの一致の確認は、期待値を決めた後に行い、Gate Bで判定する。

## 2026-10-11追記: TASKが規範文のないTECHを`addresses`する`verify`（`SINGLE-156`、`SINGLE-157`）

### 追加の理由（実装の確認事項C5）

TASKが規範文のないTECHを`addresses`しても、`verify`はそのTECHの`tests`を実行せず、`statements: []`、`bindingRefs: []`、`commands: []`のまま`passed`を返していた
（テストを1件も実行せずに検証済みになる）。TECHを起点にした`SINGLE-066`は、規範文のないTECHの文書単位のテスト割当てを固定するが、
TASKの`addresses`で到達した場合のfixtureはなく、既存のTASK起点の`verify`のfixture（`SINGLE-068`、`137`、`138`、`143`など）の`addresses`の先はすべて規範文を持つREQだった。
そのため、fixtureが通ったまま欠陥が残った。次の規範文が根拠である。

- [ADR-026](../../../../docs/02.設計書/10_決定記録/ADR-026_verifyのテスト割当て・タイムアウト・結果スキーマの確定.md)の`Decision`の7番目の項目
  （TASKが規範文を持たないTECHのIDを`addresses`する場合、そのTECHの文書単位の`tests`を、TASKを対象とした`verify`の実行対象へ含める。対象規範文は増やさない）、
  [関係・トレースモデル §6.4](../../../../docs/03.詳細設計/02_仕様文書モデル/04_関係・トレースモデル.md#64-targetexpansionroot-purpose)の規則3:
  TASKを起点にした場合は、そのTASKが`addresses`する規範文と、その具体化文書を含める。規範文のないTECHを`addresses`する場合は規範文を追加せず、
  文書単位のテスト対応を保持する。
- [`verify`仕様 §3](../../../../docs/03.詳細設計/03_操作仕様/03_verify.md#3-検証対象): TASKは自身の`addresses`先と具体化文書を対象にする。規範文のないTECHは
  規範文の集合を空にし、文書単位の`tests`を使う。文書単位のテスト割当ては、規範文のないTECHのテスト対応から作るテスト割当てである。
- `verify` §4の5.と§8: 通過したすべての検証対象の`bindingRefs`を和集合にし、同じ`(workspaceId, commandName)`に属するテストのパスを重複排除して辞書順に並べる。
  `statements`は検証対象が検証する規範文で、規範文のないTECHは`statements: []`でも文書単位のテストの`bindingRefs`を持てる。
- 関係・トレースモデル §6.4の規則5と`SINGLE-066`: 規範文のないTECHを起点にした場合も、`targetStatements`を空とし、文書単位のテスト対応を保持する。
  TECHを起点にした場合と同じ結果を、TASKの`addresses`の先でも返す（ユーザー決定）。
- [ADR-023](../../../../docs/02.設計書/10_決定記録/ADR-023_verifyの明示対象とパスによる入力の確定.md)の`Decision`の5番目の項目:
  規範文を持たないTECHは、宣言済みの`tests`を文書単位で実行する。
- [本文テンプレート](../../../../docs/03.詳細設計/02_仕様文書モデル/03_文書種別・本文テンプレート.md)のTASKの節: 規範文を持たないTECHだけ、`addresses`に文書IDを指定できる。

### 入力と起動

どちらも`verify TASK-001 --format json`で、設定の`default`（`/bin/true {tests}`）を定義し、`git add .`相当の準備だけを行う。
原因は、TASK-001が規範文のないTECH-001を`addresses`し、TECH-001が文書単位の`tests`（`covers: [TECH-001]`、`command: default`）を持つことの1つだけで、
TASK-001は`open`、TECH-001は`approved`、`relations`はTASK-001の`addresses`だけである。文書の`verify`は置かない。

| fixture | TASK-001の`addresses` | ほかの文書 |
|---|---|---|
| `SINGLE-156` | `TECH-001` | なし。TECH-001のテストは`tests/test_tech.py` |
| `SINGLE-157` | `REQ-001:AC-01`、`TECH-001` | REQ-001（`approved`、`MUST`の規範文1件）。そのテストは`tests/test_req.py`で、コマンド名は同じ`default` |

`SINGLE-157`は、規範文を持つ先と持たない先が混在するときに、(1) 規範文のないTECHが規範文の集合を増やさないこと、(2) 2つの対象のテスト対応が
同じコマンド名なので1つのテスト割当てにまとまり、そのテストのパスが両方のテストを含むことを同時に固定する。2つのテストのパスは異なる
（`tests/test_req.py`と`tests/test_tech.py`）ので、片方だけを実行する実装を判別できる。

### 期待値の導き方（Coreの出力を根拠にしない）

| 項目 | `SINGLE-156` | `SINGLE-157` | 根拠 |
|---|---|---|---|
| 結果の状態／終了コード | `passed`／0 | `passed`／0 | テストは通る（`/bin/true`）。診断は最上位と検証対象のどちらにも置かない |
| `targetResults[0].statements` | `[]` | `["REQ-001:AC-01"]` | §6.4の規則3。規範文のないTECHは規範文を追加しない。TASKが`addresses`する規範文は`REQ-001:AC-01`だけ |
| `bindingRefs` | `["root::default"]` | `["root::default"]` | `verify` §3・§4。文書単位のテスト対応のコマンド名`default`を、所有ワークスペースの設定で解決する |
| `commands`の件数 | 1 | 1 | 同じ`(workspaceId, commandName)`は1つのテスト割当てにまとめて1回だけ実行する（`verify` §4の5.） |
| `commands[0].tests` | `["tests/test_tech.py"]` | `["tests/test_req.py", "tests/test_tech.py"]` | 重複排除して辞書順（`verify` §4の5.） |
| `commands[0].covers` | `["TECH-001"]` | `["REQ-001:AC-01", "TECH-001"]` | テスト割当てのテストが対象にする規範文または文書。文書単位のテスト対応は文書IDを挙げる（`SINGLE-066`と同じ）。辞書順 |
| `commands[0].argv` | `["/bin/true", "tests/test_tech.py"]` | `["/bin/true", "tests/test_req.py", "tests/test_tech.py"]` | `{tests}`を重複排除したパスで1回だけ展開する（`verify` §5） |
| `timeoutSeconds`、`cwd` | 300、`.` | 300、`.` | 設定にタイムアウトと`cwd`の指定がないので既定値（[ワークスペース・設定仕様](../../../../docs/03.詳細設計/02_仕様文書モデル/01_ワークスペース・設定仕様.md)の`verify.timeoutSeconds`の既定値`300`、`verify` §8の`cwd`の既定`.`） |
| `revision` | `null` | `null` | コミットのないリポジトリ（`git add`だけの準備）。`SINGLE-066`と同じ |
| `contextDigest` | `sha256:479a2329c47e3f90ae3ba27f5229f1d30f6801209e9bf936dab9925c1b782a1b` | `sha256:9fa4bae21abf063fd9f540aadbc644eb7c69cb24247bf033fa055e0d1d9a8405` | 下の参照計算 |

コンテキスト（目的`verify`）は、関係・トレースモデル §6.3により、起点のTASK-001と、その`addresses`の先を所有する文書（`SINGLE-156`はTECH-001、
`SINGLE-157`はREQ-001とTECH-001）を含める。ハッシュ値の材料の`documents[]`はコードポイント辞書順（REQ-001 < TASK-001 < TECH-001）、
`settings.commands`と`settings.verifyTimeouts`は、閉包の文書のテスト対応が使う`root::default`の1件と`root`の300秒の1件である
（コンテキストのハッシュ値の正規化仕様 §3）。TASK-001の`strongRelations`は`addresses`の宣言どおりの先である。

`contextDigest`は、独立に書いた2系統の参照計算で導く。A（`verify_task_tech_fixtures.reviewed_digest_input`）はリテラルで書いた材料、
B（`digest_crosscheck.build`）は入力の木構造から導出した材料である。両者の正規JSONがバイト単位で一致することを、監査が隔離した2回の準備のたびに確認する。
`statements`、`bindingRefs`、`commands`は、さらに第3の導出（`verify_task_tech_fixtures.reference_plan`）で確かめる。入力の木構造から、TASK-001の`addresses`の先の
うち規範文を対象規範文に加え、規範文のない文書は規範文を足さずその文書の`tests`をすべて使い、規範文の先はその規範文を`covers`するテスト対応だけを使い、
コマンド名を`tests[].command`で解決し、`(workspaceId, commandName)`ごとにまとめる。結果がこの計画と一致しなければ、監査は拒否する。

### 監査の検査と回帰試験

- `verify_task_tech_fixtures.py`の`check_conditions`: 文書の集合、TASK-001が`open`で指定した先だけを`addresses`し追加のフィールドを持たないこと、
  TECHが`approved`で規範文を持たず、自身の文書IDを`covers`して設定が定義するコマンドを指すテスト対応を1件だけ持つこと、文書の`verify`を置かないこと、
  設定が`default`だけを定義しタイムアウトを指定しないこと、`SINGLE-157`はREQ-001が`approved`で`MUST`の1件だけを持ち、TECH-001と異なるテストのパスで同じコマンド名を使うこと。
- `check_result`と`reference_plan`: `bindingRefs`・`commands`が入力から導いた計画と一致すること。
- `test_conformance_audit.py`の回帰試験は、`bindingRefs`の消去、`commands`の消去、両方の消去、規範文の追加（`TECH-001`を`statements`へ）、`SINGLE-157`の`statements`の削除、
  テストの欠落（`tests`、`covers`、`argv`の片方だけ）、`contextDigest`の改変と`null`化、`passed`以外への改変、診断の追加、マニフェストの起点の差替え（TECH-001を起点にする）を拒否する。
  入力側は、TECHの`tests`・`command`・`covers`の消去と改変、文書の`verify`の追加、TECHの状態と関係の変更、TECHへの規範文の追加、TASKの`addresses`・状態・`requires`・`changes`の変更、
  設定の改変、REQ-001の改変、ファイルの削除と追加を拒否する。ハッシュ値の材料（参照計算A）の改変は、参照計算Bとの食い違いで拒否する。

### 限界

- 修正前のCore（`targetexpand.py`と`verify.py`をコミット`88896f3a`の版へ戻したもの。作業ツリーの外のコピーで確認した）では、`SINGLE-156`は`commands`と
  `bindingRefs`が空（`passed`のまま）、`SINGLE-157`は`commands[0]`の`tests`・`covers`・`argv`にTECH-001のテストが入らず、どちらも失敗する（陰性対照）。修正後のCoreは両方通る。
- 規範文を持たないTECHを具体化する文書の`tests`を含めないことは固定しない（`SINGLE-156`と`157`は具体化文書を持たない）。
- 規範文のないTECHを`addresses`するTASKが`done`の場合、複数のTECHを`addresses`する場合、文書単位のテスト対応が複数ある場合は固定しない。
- 規範文のないTECHが`tests`を持たない場合（テスト割当てなしで通過する）と、コマンドを解決できない場合（`SPEC-VERIFY-BLOCKED-001`）は固定しない。
- `commands[].covers`の並びは、規範文IDと文書IDの混在を含めてコードポイントの辞書順とした。規範文が明記する並びは、`statements`と`bindingRefs`の「重複なし辞書順」だけである（`verify` §8）。
  `SINGLE-157`はこの並び（`REQ-001:AC-01` < `TECH-001`）に依存する。
- Coreは実行していない（期待値を決めた後に、一致を確かめるためだけに実行した）。Coreとの一致の判定はGate Bで行う。

## 2026-10-11追記: 状態`done`のTASKを目的`implement`の起点にする（`SINGLE-159`）

### 追加の理由（実装の確認事項C13）

文書・フロントマター・状態仕様 §7は「`done`のTASKは、`verify`の再実行と`interpret`を許し、目的が`implement`で起点にした場合は`blocked`とする」と定める。
この規範文は、`done`のTASKを`implement`の起点にしたときの`CTX-STATE-001`を固定するが、適合fixtureはなく、単体試験（`tests/bitz-core/test_targetexpand.py`の`test_done_root_is_still_blocked`）だけだった。
既存のfixtureは、先行TASKが`done`の`open`のTASKを`implement`の起点にする場合（`SINGLE-134`、`145`）と、先行TASKが未`done`または`cancelled`の場合（`SINGLE-051`、`144`）、
`cancelled`のTASKを`verify`の起点にする場合（`SINGLE-067`）、`done`のTASKを`verify`の起点にする場合（`SINGLE-068`）を固定しており、**`done`のTASK自身を`implement`の起点にする**場合は、
どのfixtureも押さえていなかった。

### 根拠の規範文

- 文書・フロントマター・状態仕様 §7: `done`のTASKは、`verify`の再実行と`interpret`を許し、目的が`implement`で起点にした場合は`blocked`とする。
- 関係・トレースモデル §10・§11: 適用可能でない文書が要求されると`blocked`とする。診断`CTX-STATE-001`は`blocked`で、条件は「起点または強い関係の参照先が目的に適用不能」である。
  関係・トレースモデル §6.2: 先行TASK（起点のTASKの`requires`の参照先）が未完了のときだけ`CTX-TASK-DEPENDENCY-001`であり、先行TASKがなければ返さない。
- 診断レジストリ`CTX-STATE-INAPPLICABLE`: `context`と`verify`の`CTX-STATE-001`（`error`、`blocked`、発生元の種類は`file`）。
- `context` §3・§11: 完全解決が成立しない場合は、一部が欠けたコンテキスト一式を成功の結果として返さず、`resolution.complete: true`の場合にだけ書込みを始める。失敗時の結果の形は
  結果・診断・終了コード §2による（`contextDigest`は完全解決できない場合だけ`null`、処理を始める前に停止した`context`は`contextDigest: null`、
  `resolution.complete: false`、空の`documents`・制約台帳・カバレッジを返す）。状態の検査で停止した場合をこの形に当てはめ、起点を解決できていても`documentCount`を0とするのは、
  既存の`SINGLE-052-01`、`SINGLE-144`と同じ扱いである。

### 入力と起動

`context TASK-001 --purpose implement --format json`。最小設定の単一ワークスペースで、`git init`だけを行った、コミットのないリポジトリを使う（`SINGLE-144`と同じ）。

| 文書 | 内容 |
|---|---|
| TASK-001 | 状態`done`。`addresses: [REQ-001:AC-01]`。`requires`も`changes`も宣言しない（先行TASKなし） |
| REQ-001 | `approved`。規範文1件（`AC-01`は`MUST`）。テスト対応は宣言しない |

原因はTASK-001の状態`done`だけである。先行TASKを置かず、`addresses`する先のREQ-001は有効なので、`CTX-TASK-DEPENDENCY-001`、`SPEC-RELATION-MISSING-001`、`CTX-STATE-001`の別の対象を混ぜない。

### 期待値の導き方（Coreの出力を根拠にしない）

1. 起点のTASK-001は、状態`done`で目的が`implement`なので適用できない（§7）。結果は`blocked`／終了コード2。
2. 診断は`CTX-STATE-001`の1件だけである。`CTX-TASK-DEPENDENCY-001`は返さない（先行TASKがない。§6.2）。`resolution.complete`は`false`、`documentCount`は0、
   `unresolvedStrongRelations`は0（強い関係は解決できている）。`contextDigest`は`null`、`documents`・制約台帳・カバレッジは空、`revision`は`null`（コミットがない）。
3. 発生元は起点のTASK-001の文書: `{kind: file, workspaceId: root, path: .spec/tasks/TASK-001.md}`。`key`は付けない。診断の原因は`relations`などのフィールドではなく、起点そのものの状態だからである
   （`SINGLE-067`の`cancelled`のTASK、`SINGLE-148`のREQ-002の`CTX-STATE-001`と同じ形）。
4. 診断の`summary`は`TASK-001は状態doneのため目的implementに適用できません`である。`SINGLE-148`のREQ-002の`CTX-STATE-001`が使う文型（`<文書ID>は状態<状態>のため目的<目的>に適用できません`）に合わせた。
   規範文は`summary`の文字列を定めない（人に向けた短い説明。結果・診断・終了コード §4）。ランナーは`summary`を完全一致で比べるため、この1点は管理者が承認した文型に従った値であり、
   規範文から導いた値ではない。当時は既存の`context`の文言（`TASK-001は現在のpurposeに適用できません`）に従っており、`SINGLE-067`（`verify`の`cancelled`のTASK）の
   `起点TASK-001はcancelledでありverifyに適用できません`という別の形も残っていたが、2026-10-12に両方を同じ文型へそろえた（末尾の節）。

監査は、`context_failure_fixtures.check_done_root`が、結果の診断が`CTX-STATE-001`の1件だけであること、`blocked`であること、発生元が起点のTASKのファイルであること、起点・目的・ハッシュ値・解決の状態を確かめる。
`check_done_root_inputs`が、入力が TASK-001とREQ-001の2文書だけで、TASK-001が状態`done`・`requires`なし・`addresses`のみ、REQ-001が`approved`であることを確かめる。

### 監査の検査と回帰試験

`test_conformance_audit.py`の回帰試験は、診断の`CTX-TASK-DEPENDENCY-001`への置換と混入（追加、先頭への挿入）、`CTX-STATE-SUPERSEDED-001`への置換、診断の重複と消去、状態（`passed`、`failed`、`passed_with_warnings`）・
`resultStatus`・終了コードの改変、発生元の取り違え（`key`の付加、REQ-001のファイル、`invocation`）、起点・目的・ハッシュ値の改変、解決の状態（`complete`、未解決の件数、文書数）の改変、
マニフェストの改変（目的を`verify`と`interpret`に変える、起点をREQ-001に変える）、入力の改変（TASK-001を`open`や`cancelled`にする、`requires`を足す、`addresses`を消す、REQ-001を`draft`にする）、
ステージとコミットの混入を拒否する。

### 固定しない範囲

- 同じ入力で目的を`verify`または`interpret`にした場合は、fixtureにしない。作業ツリーの外の確認（Core）では、`interpret`は`passed`、`verify`は`CTX-STATE-001`を返さない（`verify`はテスト対応がない`MUST`の
  `CTX-COVERAGE-TEST-001`で別の理由で`blocked`になる）。`done`のTASKの`verify`は`SINGLE-068`が固定し、この入力ではテスト対応を宣言していない。
- 先行TASKがある`done`のTASK、`done`のTASKの`addresses`の先が適用できない場合、複数の起点は扱わない。`done`のTASKを`requires`の先行TASKとして参照する場合は`SINGLE-134`が固定する。
- 診断の`summary`の文字列は固定した文字列の一致を要求するが、規範文が定めるのは`code`・`severity`・`resultStatus`・`source`である（上の導出の4）。
- 陰性対照（修正前のCoreがないため、作業ツリーの外の`plugins/bitz-core`のコピーの`targetexpand.py`で、`done`のTASKを`implement`の起点にしても適用できるとする変異を入れて確認した）。
  変異したCoreは`passed_with_warnings`／終了コード0を返して`SINGLE-159`は失敗する（`SINGLE-144`は通る）。変異していないCoreは通る。Coreの出力は期待値を決めた後に、一致を確かめるためだけに使った。

## 2026-10-12: Coreの出力文言の書換えに伴う期待値の訂正

Coreの出力文言の英語の一般語を表記規則 §3.5に沿って日本語にしたため、次のfixtureの期待値（診断の`summary`、manifestの説明、テキスト出力、
`resultDigest`のいずれか）を訂正した（ADR-062の期待値の訂正。管理者が対応表を承認）。入力、状態、終了コード、診断コード、発生元は変えていない。
承認済みの対応表と根拠は[Coreの出力文言のレビュー記録](../../Coreの出力文言のレビュー記録.md)にまとめた。

- 対象: `SINGLE-147`、`SINGLE-148`、`SINGLE-149`

## 2026-10-12: Coreの出力文言の意味の食い違いの修正に伴う期待値の訂正（PR-3）

Coreの出力文言の意味の食い違い（同じ条件IDの診断の文型の不一致など）を表記規則 §3.5の7に沿って直したため、次のfixtureの期待値を訂正した（ADR-062の期待値の訂正。管理者が表を承認）。
入力、状態、終了コード、診断コード、発生元は変えていない。承認済みの表と根拠は[Coreの出力文言のレビュー記録](../../Coreの出力文言のレビュー記録.md)の2026-10-12の「PR-3」の節にまとめた。

- 対象: `SINGLE-134`、`SINGLE-137`、`SINGLE-144`、`SINGLE-145`、`SINGLE-146`、`SINGLE-147`、`SINGLE-148`、`SINGLE-149`、`SINGLE-159`
- 訂正の内容:
  - `SINGLE-134`、`SINGLE-145`: `CTX-COVERAGE-TEST-001`の`summary`を「対象規範文MUST REQ-001:AC-01にテスト対応がありません」にした。
  - `SINGLE-137`、`SINGLE-144`: `CTX-TASK-DEPENDENCY-001`の`summary`を「先行するTASK-002が状態openで、状態doneではありません」（`SINGLE-144`は状態cancelled）にし、
    `suggestedAction`（「先行するTASK-002を完了して状態doneにするか、起点のTASKのフィールドrequiresから外してください」）を足した。`SINGLE-144`のmanifestの`description`は`summary`と同じ文字列に変わった。
  - `SINGLE-146`: `CTX-STATE-001`の`summary`を「REQ-002は状態draftのため目的verifyに適用できません」にした。
  - `SINGLE-159`: `CTX-STATE-001`の`summary`を「TASK-001は状態doneのため目的implementに適用できません」にした。
  - `SINGLE-147`、`SINGLE-148`、`SINGLE-149`: `CTX-RELATION-TYPE-001`の`summary`に参照先のADRの状態を添えた（「TASKから状態proposedのADRへの関係型requiresは許可されません」など）。
    `SINGLE-148`のREQ-002の`CTX-STATE-001`の`summary`は「REQ-002は状態draftのため目的implementに適用できません」になった。`SINGLE-147`、`SINGLE-148`のmanifestの`description`は`summary`と同じ文字列に変わった。
