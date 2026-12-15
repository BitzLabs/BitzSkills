# 閉包を作るときに辿る文書IDの重複と、IDを読めない現在版のファイルのfixtureのレビュー記録

[適合fixture仕様 §6.20](../../../../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md#620-閉包を作るときに辿る文書idの重複とidを読めない現在版のファイル)の
`SINGLE-177-01`〜`SINGLE-177-18`と、[§7](../../../../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md#7-最小matrix-複合ワークスペース)の
`MULTI-065-01`〜`MULTI-065-09`（置き場は`fixtures/conformance/multi/`）を扱う。いずれもレビュー済みの期待値であり、Coreの挙動を観測したものではない
（[ADR-051](../../../../docs/02.設計書/10_決定記録/ADR-051_適合fixtureの変更手続きを確定する.md)の追加）。
生成器と監査は`fixtures/conformance/duplicate_closure_fixtures.py`である。

## 追加の理由

実装の確認事項C96とC105に対応する。ユーザーの決定により、規範を明記した（コミット`5173c4b6`）。Coreは、同じ作業の別のコミットで直した。単体試験は
`tests/bitz-core/test_duplicate_closure_ids.py`と`tests/bitz-core/test_check_unreadable_id_base_path.py`が押さえる。

- C96: 文書IDが重複したファイルは、どちらも索引に入らない。閉包を作るときに重複したIDを黙って辿らず、逆参照の`refines`で閉包に入る`TECH-002`が2つあっても、
  `context REQ-001 --purpose verify`と`verify REQ-001`は`passed`を返した（`check REQ-001`は`failed`）。起点が重複すると`CTX-ROOT-MISSING-001`だけを返した。
  複合ワークスペースの`check`は、他のメンバーが所有する重複を返さなかった。
- C105: 現在版でフロントマターが不正になりIDを読めないファイルは索引に入らないため、引数なしの`check`は基準版の文書を削除として`SPEC-STATE-TRANSITION-001`で返し、
  依存元へ`SPEC-IMPACT-OUTDATED-001`を返し、そのファイル自身の`SPEC-FM-SCHEMA-001`を返さなかった。
- 既存のfixtureは、重複（`SINGLE-015`、`MULTI-056-04`・`05`）と削除（`SINGLE-029`、`SINGLE-158`、`MULTI-018-01`・`02`、`MULTI-030-01`、`MULTI-048-07`・`09`）を押さえるが、
  閉包を作るときに辿る重複と、同じパスの破損は押さえていなかった。期待値は変えていない。

## 根拠の規範文

- 関係・トレースモデル §5.1: 文書IDの重複は、`context`、`verify`、`check`のどれでも、閉包を作るときに辿るID（起点、`requires`、`refines`、`addresses`、置換の参照先、
  逆参照で閉包に入る文書のID。`related`の参照先は含めない）が重複していれば、その結果（`verify`は当該の検証対象）へ返す。起点のIDが重複している場合は`CTX-ROOT-MISSING-001`に併記する。
  閉包と無関係な重複は、`check`の完全検査の対象にだけ返す。診断の文言と発生元は`check`の完全検査と同じ（複合ワークスペースでは所有ワークスペース）。
- `check` §5、文書・フロントマター・状態仕様 §9: 基準版の文書と同じパスに、現在版でIDを読めないファイルが存在する場合は削除とせず、その文書の状態遷移、承認済み要求の保護、
  影響候補の比較も行わない。そのファイル自身の診断は、引数なしの`check`でも変更されたパスの診断として返す。IDでもパスでも対応しない場合（パスの変更と破損が同時の場合を含む）は削除とする。
- 結果・診断・終了コード §7: 診断は発生元のワークスペースID、`path`、`code`の辞書順（文字コード順）。重複した文書の発生元は、パスの辞書順で最初の写し（`<ID>-copy.md`は`<ID>.md`より前）。
- 診断レジストリ: `DOC-ID-DUPLICATE`（`SPEC-ID-DUPLICATE-001`）、`FM-YAML-SYNTAX`（`SPEC-FM-SCHEMA-001`）、`SPEC-STATE-TRANSITION-001`、`SPEC-IMPACT-OUTDATED-001`。

## 入力と起動

| fixture | 入力 | 結果 | 修正前のCore |
|---|---|---|---|
| `SINGLE-177-01` | `TECH-001`を`refines`する`TECH-002`が2ファイル。`context REQ-001 --purpose verify` | `failed`／1。重複の1件 | `passed`／0 |
| `SINGLE-177-02` | 同上。`verify REQ-001` | `failed`／1。検証対象に重複の1件 | `passed`／0 |
| `SINGLE-177-03` | 同上。`check REQ-001`（対照） | `failed`／1。重複の1件 | 同じ |
| `SINGLE-177-04` | 起点`REQ-001`が2ファイル。`context` | `failed`／1。`CTX-ROOT-MISSING-001`と重複 | 前者だけ |
| `SINGLE-177-05` | 同上。`verify REQ-001` | `failed`／1。検証対象に前者と重複 | 前者だけ |
| `SINGLE-177-06` | `REQ-001`が`requires`する`TECH-003`が2ファイル。`context` | `failed`／1。`SPEC-RELATION-MISSING-001`と重複 | 前者だけ |
| `SINGLE-177-07` | `REQ-001`を`related`で指すだけの`TECH-009`が2ファイル。`verify`（対照） | `passed`／0 | 同じ |
| `SINGLE-177-08` | `SINGLE-168-03`の入力に、`related`の参照先`ADR-099`が2ファイル。`verify`（対照） | `passed_with_warnings`／0。参照切れの警告だけ | 同じ |
| `SINGLE-177-09` | `SINGLE-042`の入力に、無関係な`TECH-008`が2ファイル。`context`（対照） | `SINGLE-042`と同じ | 同じ |
| `SINGLE-177-10` | `REQ-001`の`title`が不正なYAML（基準版は`approved`）。`check` | `failed`／1。`SPEC-FM-SCHEMA-001`と、直接の逆参照`TECH-001`の`SPEC-RELATION-MISSING-001`（訂正済み。下の「訂正」） | 削除と影響候補。自身の診断なし |
| `SINGLE-177-11` | 同上。`check --full` | `failed`／1。`SPEC-FM-SCHEMA-001`と`SPEC-RELATION-MISSING-001` | 削除も返す |
| `SINGLE-177-12` | `REQ-001.md`を削除し、`REQ-001-moved.md`に不正な文書。`check` | `failed`／1。自身の診断、削除、影響候補 | 自身の診断なし |
| `SINGLE-177-13` | `REQ-001`を`outdated`へ（読める変更）。`check`（対照） | `passed_with_warnings`／0。影響候補 | 同じ |
| `SINGLE-177-14` | 基準版にない新規の`TECH-009.md`でフロントマターが不正。`check` | `failed`／1。`SPEC-FM-SCHEMA-001`の1件。`targetDocumentCount`は0 | `passed`（診断なし） |
| `SINGLE-177-15` | `REQ-001`を`REQ-001-moved.md`へ移して`title`を変え、元の`REQ-001.md`に壊れたファイルを置く。`check` | `failed`／1。移動後の`SPEC-SAFETY-APPROVED-001`、元のパスの`SPEC-FM-SCHEMA-001`、`TECH-001`の影響候補 | 元のパスの診断なし |
| `SINGLE-177-16` | `REQ-002`が`supersedes`する旧文書`REQ-001`が2ファイル。`context REQ-002` | `failed`／1。重複と`SPEC-RELATION-MISSING-001` | 後者だけ |
| `SINGLE-177-17` | 同上。`verify REQ-002` | `failed`／1。検証対象に重複と`SPEC-RELATION-MISSING-001` | 後者だけ |
| `SINGLE-177-18` | `REQ-001`を置換する後継`REQ-002`が、旧文書`REQ-003`（2ファイル）も`supersedes`する。`context REQ-001 --purpose interpret` | `failed`／1。`SPEC-RELATION-MISSING-001`（`REQ-003`）と重複 | 前者だけ |
| `MULTI-065-01` | `platform::REQ-001`を`refines`する`web::TECH-005`が2ファイル。`context REQ-001` | `failed`／1。`web`が所有する重複 | `passed`／0 |
| `MULTI-065-02` | 同上。`verify REQ-001` | `failed`／1。検証対象に重複 | `passed`／0 |
| `MULTI-065-03` | 同上。`check REQ-001` | `failed`／1。重複 | `passed`／0 |
| `MULTI-065-04` | 同上。`verify --all-workspaces` | `failed`／1。`platform`の検証対象に重複 | `passed_with_warnings`／0 |
| `MULTI-065-05` | `platform::REQ-001`が2ファイル。`context web::TECH-010` | `failed`／1。`platform`が所有する重複と`SPEC-RELATION-MISSING-001` | 後者だけ |
| `MULTI-065-06` | `REQ-001`が`related`で指す`web::TECH-007`が2ファイル。`check REQ-001`（対照） | `passed_with_warnings`／0。重複を返さない | 同じ |
| `MULTI-065-07` | 無関係な`web::TECH-008`が2ファイル。`check REQ-001`（対照） | `passed`／0 | 同じ |
| `MULTI-065-08` | `web::TECH-001`の`title`が不正（基準版は有効）。`check --all-workspaces` | `failed`／1。`web`に`SPEC-FM-SCHEMA-001`だけ | 削除も返す |
| `MULTI-065-09` | `platform::REQ-001`を置換する`api::REQ-030`が、`api`の旧文書`REQ-031`（2ファイル）も`supersedes`する。`context REQ-001 --purpose interpret` | `failed`／1。`api`が所有する重複の1件 | `passed`／0 |

欠陥の20件は修正前のCoreが失敗し、対照の7件は通る。修正前のCoreは、`git archive origin/main`の`plugins/bitz-core`で確かめた。
`SINGLE-177-18`と`MULTI-065-09`は、閉包の書き直し（ADR-071）の後、重複の候補の絞り込みが後継の置換の参照先を辿らず取りこぼした（独立レビューの指摘H1）ので、
その修正前（`b217bff2`）のCoreが失敗し、書き直し前のCore（`7d653e12`）は返す。`interpret`は後継を閉包の文書として含めるので、後継が置き換える別の旧文書の重複も、
置換の参照先として返す（実際の閉包が辿るIDと同じ）。

- **1つの原因だけを持つ**。重複のケースは、重複した文書の内容が同じ2ファイルで、閉包に入る経路は1つ（逆参照、起点、`requires`、`refines`のいずれか）だけである。
  対照は、重複した文書を置いたまま、辿る関係の種類（`related`）か、閉包との距離（無関係）だけを替える。
- **発生元は所有ワークスペースの相対パス**。複合ワークスペースでは、`summary`の文書IDを所有ワークスペースで修飾する（`web::TECH-005`）。`MULTI-065-05`は、重複を所有する`platform`が
  作業ワークスペース`web`と異なる。
- **範囲外の挙動は固定しない**。`check`が閉包と無関係な重複をスコープによらず返す挙動（`_ALWAYS_KEEP_CATALOG_CODES`。規範で確定した）と、`addresses`の参照先の重複は、
  fixtureでは押さえず、単体試験が押さえる。
- 同じパスの破損のケースは、`SINGLE-177-12`だけが削除を期待する。パスの変更と破損が同時に起きた場合は、IDでもパスでも対応しないので削除（`check` §5）である。

## 診断の文言

承認済みの文言だけを使い、新しい文言はない。

| 対象 | 文言 | 出典 |
|---|---|---|
| 文書IDの重複 | 文書ID ＜ID＞が重複しています（複合ワークスペースでは`ws::ID`） | 承認済み（`SINGLE-015`、`MULTI-056-04`が使う） |
| 起点の不在 | 起点＜起点＞が存在しません | 承認済み（`SINGLE-111`などが使う） |
| 強い関係の参照先の不在 | 強い関係の参照先が存在しません | 承認済み（`SINGLE-075-02`が使う） |
| `related`の参照切れ | 関係型relatedの参照先が存在しません | 承認済み（`SINGLE-168`が使う） |
| フロントマターのYAMLの構文の不正 | フロントマターのYAMLの構文が不正です | 承認済み（`SINGLE-086`が使う） |
| 削除 | 管理済みの仕様文書が削除されています | 承認済み（`SINGLE-029`が使う） |
| 影響候補 | ＜依存元＞が強く依存する＜変更＞が変更されています。再確認してください | 承認済み（`SINGLE-033`が使う） |

## 監査

- `duplicate_closure_fixtures.py`の`reference_duplicates`は、入力の木構造だけから、起点の閉包を作るときに辿る重複したID（起点、`requires`の推移、`refines`の参照先、起点から推移的な逆参照、
  置換の後継。`related`は辿らない。写しのどれか1つでも辿れば辿る）を求め、期待する重複の診断の集合と一致することを要求する。`reference_base_comparison`は、基準版と現在版の入力から、
  削除とみなす文書のパスとIDを読めないファイルのパスを求め、期待する削除と`SPEC-FM-SCHEMA-001`の診断と一致することを要求する。どちらもCoreを呼ばない。
- 回帰試験（`fixtures/test_conformance_audit.py`）は、リテラルの期待、参照計算の規則、期待結果・起動条件・入力・副作用の改変と、修正前のCoreの出力への取り違えの拒否を押さえる。
- 総数の期待値は、最初の追加で696件から717件、訂正の追加で721件になった。更新は別のコミットにする。Gate AとGate Bの再認定は、この作業の外である。

## 訂正（独立レビューの指摘に対する、この変更の中の訂正）

規範の書き直し（コミット`9543de42`、ユーザーの決定。関係・トレースモデル §5.1、`check` §5）に合わせた訂正として、次を直した。

- **`SINGLE-177-10`の期待値**: 引数なしの`check`は、IDを読めない`REQ-001`を基準版のIDの所有文書として数え（`targetDocumentCount`は1のまま）、その文書への直接の逆参照である`TECH-001`
  （`REQ-001`を`refines`する）も完全検査の対象に加える。`REQ-001`は索引に入らないので、`TECH-001`は`SPEC-RELATION-MISSING-001`（`key: relations.refines`、`evidence: REQ-001`）を返す。
  最初の期待値は、`SPEC-FM-SCHEMA-001`の1件だけで、完全検査の対象を所有文書の閉包と索引で解決できる逆参照に限っていた。規範が定めた直接の逆参照の範囲より狭く、誤っていた。
  発生元は`.spec/technical/TECH-001.md`で、パスの辞書順は`.spec/requirements/`が`.spec/technical/`より前である。
- **比較から外す条件**: 基準版のIDが現在版のどこにもない場合に限る。最初の実装は、同じパスにIDを読めないファイルがあれば外していたので、文書を別のパスへ移して元のパスに壊れたファイルを置くと、
  承認済み要求の保護と影響候補を失った。`SINGLE-177-15`が押さえる。
- **IDを読めない新規のファイル**: 引数なしの`check`が自身の診断を返すことを、規範に明記した。`SINGLE-177-14`が押さえる。
- **置換の旧文書**: `supersedes`の参照先の旧文書の重複を、`requires`の参照先の重複と同じ形で返す。`SINGLE-177-16`・`17`が押さえる。目的`interpret`で後継が置き換える別の旧文書の重複は、`SINGLE-177-18`・`MULTI-065-09`が押さえる。

