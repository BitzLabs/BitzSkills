# Gate B認定記録

[ADR-052](../../docs/02.設計書/10_決定記録/ADR-052_Gate-Bの実行と認定の構成を確定する.md)に従い、
`uv run tests/bitz-core/certify_gate_b.py --step N`でStep 1からNまでの完了fixtureをCoreへ通した結果を記録する。
各Stepの完了fixtureは[実装計画](../../docs/04.提案資料/12_Core-1.0実装計画.md)が正本であり、
`fixtures/conformance/steps.json`はその機械可読な写しである。

## 2026-09-24: Step 1

コミット`28c3cd1a50616e6136fd68aecf61cc2e59ca3872`に対して`uv run tests/bitz-core/certify_gate_b.py --step 1`を実行し、
`gateB: {"step": 1, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1の完了fixture 34件（`SINGLE-001`〜`006`、`073`〜`074`、`078`、`091`〜`095`、`104-04`、`125-02`、`127-01`〜`02`、`127-05`〜`07`、`127-11`、`127-14`〜`19`） |
| 参照harness | 2つのクローンで、各クローンの`plugins/bitz-core`をビルドし、34件すべて`passed`。所要時間と検査対象のパスを除いた結果のSHA-256は両方`64306f9c0d2da97a7e72ee29e2e03ac3ef5efbd9add4b18e49999f891b0699ba` |
| 構文解析器のアダプター | Step 1では不要 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

参照harnessの判定能力は、期待出力を返す偽のCoreによる自己試験（`fixtures/conformance/test_fake_core.py`）で別に確かめた。
偽のCoreは代表48件をすべて通過した。標準出力のJSON、テキスト出力、終了コード4の標準エラー出力、レポートの内容をそれぞれ1箇所改変すると、
改変したfixtureだけが通過しなくなった。

Core固有の単体試験（`uv run --project plugins/bitz-core python -m unittest discover -s tests/bitz-core`）は72件がすべて成功した。

Step 1のCoreが後続Stepへ残した暫定実装は次のとおりである。いずれも該当Stepの完了fixtureで判定する。

- `check`の明示対象（`scope: selected`）と引数なし（`scope: changed`）は未実装で、終了コード3を返す。
- `check`は仕様文書を解析せず、`checkedDocumentCount`と`checkedStatementCount`を0とする。
- `check --report`はレポートを保存せず終了コード3を返す（黙って無視しない）。
- `context`と`verify`は引数の検査だけを行い、本体は未実装で終了コード3を返す。
- コミットのないリポジトリの`check --full`は`revision: null`を返すが、Gitの縮退の詳細はStep 3で扱う。
- 設定の未知のキーに対する警告は、最上位のキーだけを対象とする。
- 参照harnessは、生成fixture（`setup.generate`）、`stateDigest`形式の副作用の期待値、実行環境に依存するプロセス出力の抜粋の正規化に
  まだ対応しておらず、該当するfixtureはエラーとなる。いずれもStep 4以降の完了条件に属する。

## 2026-09-25: Step 2

コミット`da819d71cc448462af2c5d55f0c3b8f19d998651`に対して`uv run tests/bitz-core/certify_gate_b.py --step 2`を実行し、
`gateB: {"step": 2, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1と2の完了fixture 131件（Step 2は`SINGLE-007`〜`026`、`070-01`〜`02`、`075-01`〜`02`、`076`〜`077`、`079`〜`090`、`096`〜`103`、`104-02`、`114`〜`120`の97件）と、`parserChecks` 4件（`SINGLE-096-01`、`097-01`、`098-01`、`101-01`） |
| 参照harness | 2つのクローンで、各クローンの`plugins/bitz-core`をビルドし、131件すべて`passed`。所要時間と検査対象のパスを除いた結果のSHA-256は両方`aa099ee29d40fecbf7487e08c8d5a04d09f829b11e1f6649cc36cca3fd9bbcbc` |
| 構文解析器のアダプター | 2つのクローンで`tests/bitz-core/parser_adapter.py`が終了コード0、標準出力が一致。4件のすべての意味中間表現が期待値と完全に一致した。作業ツリーでの標準出力のSHA-256は`dfbe4dfba63f86a2d6bcf3714da19356c94b5b95e55ac3f00bb9d4e187a324a9` |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験（`uv run --project plugins/bitz-core python -m unittest discover -s tests/bitz-core -t tests/bitz-core`）は282件がすべて成功した。
fixtureの入力行を構文解析器へ直接与え、`check`経由の期待値にあるEARS-AIの診断23件の診断コード、行、列との一致も別に確かめた。
診断の順序が`PYTHONHASHSEED`に依存しないことは、同じ入力を`PYTHONHASHSEED`の5つの値で実行して確かめた。

仕様の記述だけでは一意に決まらず、実装で次のとおり解釈した。仕様側の明確化を要する候補として残す。

- 規範文IDの文書部分がフロントマターの`id`と異なる場合（`check.md` §4の「文書ID整合」）は、診断レジストリに専用の行がないため、
  診断`EAI-CORE-ID-001`（文書の状態が`draft`でも重大度`error`）とする。
- `tests[].covers`は、宣言文書自身の規範文、規範文を持たない宣言文書自身の文書ID、宣言文書が`relations.refines`で
  直接参照する文書の規範文または規範文そのもの、のいずれかだけを受け付ける。文書・フロントマター・状態仕様 §5の字面は
  「同じ文書の規範文ID」だが、Gate A認定済みの正例（`SINGLE-042`〜`070`系で、規範文を持たないTECHが、`refines`の参照先のREQの規範文を
  `covers`に指定する）と両立させるため、関係・トレースモデル §9の「直接`refines`」の原理にそろえた。
- `requires`の参照先が、状態が`accepted`以外のADRである場合は、診断`CTX-RELATION-TYPE-001`とする（関係・トレースモデル §4の型表が
  `accepted ADR`を型として定義しているため）。状態が`draft`のREQなどの適用可能性は、`context`の診断`CTX-STATE-*`で扱う。
- 同じ`relations.<name>`の中の複数の参照切れは、エッジごとに1件ずつ返す。`source.key`は添字を持たないため、
  診断コード、パス、キーが同じ診断が並ぶ。
- 単一ワークスペースがリポジトリのルートより下にある場合、Gitの変更パスをワークスペースからの相対パスへ変換し、ワークスペース外の変更はTASK境界の
  比較対象から除く（仕様文書のパス表記で表せないため）。
- `.spec/`配下（`reports`を除く）のシンボリックリンクはたどらず、診断`SPEC-WORKSPACE-UNKNOWN-001`とする。
- 期待される位置に現れたCoreのタグは、期待するタグが同じ行の後方にあれば`EAI-CORE-SYNTAX-001`、なければ`EAI-CORE-SYNTAX-002`とする。
  Coreのタグでも妥当な拡張タグでもないタグは、`EAI-CORE-SYNTAX-004`（要約「tagが不正です」）とする。
- EARS-AIの`local-id`（`alnum, { alnum | "-" }`）は、フロントマターのスキーマの`idString`の規範文部分
  （`[A-Z][A-Z0-9-]*-[0-9]{2,}`）より広い。フロントマターから参照できない規範文IDを書けるが、Core 1.0は両者を別々に検査する。

Step 2のCoreが後続Stepへ残した暫定実装は次のとおりである。いずれも該当Stepの完了fixtureで判定する。

- `check`の引数なし（`scope: changed`）、状態遷移、管理済みの仕様文書の削除、承認済み要求の保護、影響候補は未実装で、
  引数なしの`check`は終了コード3を返す。
- `TargetExpansion`は、目的`interpret`だけを実装し、目的`implement`と目的`verify`では例外を送出する。
- `check --report`、`context`、`verify`の本体はStep 1から変わらず未実装である。

## 2026-09-25: Step 3

コミット`139376ac3196f58c7f13d47f7f47a8473674c9d2`に対して`uv run tests/bitz-core/certify_gate_b.py --step 3`を実行し、
`gateB: {"step": 3, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜3の完了fixture 202件（Step 3は`SINGLE-027`〜`054`、`071-01`〜`02`、`072`、`096-01`、`097-01`、`098-01`、`101-01`、`104-01`、`105-01`、`106-01`〜`03`、`107-01`、`108-01`、`109`、`110`、`111-01`〜`03`、`112-01`〜`03`、`121`〜`124`、`125-01`、`125-03`、`125-05`〜`06`、`127-03`〜`04`、`127-12`〜`13`の71件）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで202件すべて`passed`。所要時間と検査対象のパスを除いた結果のSHA-256は両方`e7dbcf8c83a6dd7b8580995fb032f8ebc5a6f724abddb3e98c62c8bebfff0719` |
| 構文解析器のアダプター | 2つのクローンで終了コード0、標準出力が一致。作業ツリーでの標準出力のSHA-256は`dfbe4dfba63f86a2d6bcf3714da19356c94b5b95e55ac3f00bb9d4e187a324a9`（Step 2と同じ） |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は370件がすべて成功した。コンテキストのハッシュ値は、fixture側の参照計算を読まず、仕様だけから独立に実装し、
golden値（`SINGLE-042`）に一致した。`SINGLE-107-01`、`122`、`123`の入力に対して`context`を`PYTHONHASHSEED`の3つの値で実行し、
結果のJSONが同一であることを確かめた。

仕様の記述だけでは一意に決まらず、実装で次のとおり解釈した。仕様側の明確化を要する候補として残す。

- 診断`CTX-LIMIT-001`のバイト上限は、指定した`--detail`にかかわらず、詳細度`standard`の提示の量で測る（安全な入出力 §4の
  「ContextのSemantic IRと標準提示」、`SINGLE-049`）。
- コンテキストのハッシュ値の材料の`settings.commands`と`verifyTimeouts`は、目的`verify`でテスト割当てを収録した場合だけ置く（`SINGLE-054`）。
- Markdownでの提示の文書ごとの節では、`untrustedText`を`frontmatter`の後、`bodyText`の前に出す（`SINGLE-104-01`。`context`仕様 §9.6の表の並びとは異なる）。
- `--detail compact`のJSONでは、すべての文書を提示形式`reference`とする。fixtureがなく未検証である。
- `standard`では、距離が2以上で、役割が`requirement`の文書を提示形式`full`のままとする（仕様は「間接constraint/refinementをnormative」とだけ定める）。
- `reachedBy`の`<relation>:<source-id>`の`source-id`は、関係を宣言した文書のIDとする（`SINGLE-107-01`、`108-01`）。
- 明示対象の`check`では、状態遷移、承認済み要求の保護、影響候補を、完全検査の対象の文書だけに適用し、管理済みの仕様文書の削除は報告しない。
- 診断`SPEC-GIT-DEGRADED-001`は、引数なしの`check`の縮退だけで返し、明示した`--full`では返さない（安全な入出力 §8）。
- 承認済み要求の保護で比較する規範文の意味は、意味中間表現の`actor`、`activation`、`modality`、`reason`、`operation`、`extensions`とする。
- 影響候補の出発点は、Gitの変更パスから直接写像される`.spec/`配下のREQまたはTECHだけとする。

Step 3のCoreが後続Stepへ残した暫定実装は次のとおりである。

- `verify`の本体と`verify --report`は未実装である。
- 複合ワークスペース（修飾ID、`--all-workspaces`、`resolution.workspaces`）は未実装である。

## 2026-09-25: Step 4

コミット`cac5b0818dd82de0a86e2aac5e93464bf39f7e4c`に対して`uv run tests/bitz-core/certify_gate_b.py --step 4`を実行し、
`gateB: {"step": 4, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜4の完了fixture 250件（Step 4は`SINGLE-055`〜`069`、`070-03`〜`04`、`071-03`〜`04`、`104-03`、`105-02`、`106-04`〜`05`、`107`〜`108`、`110`、`111-04`、`112`〜`113`、`125-04`、`126`、`127-08`〜`10`）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで250件すべて`passed`。所要時間と検査対象のパスを除いた結果のSHA-256は両方`9f5072973618ee24d2d0aec7e3f2608a3925cf43cf2ceee26727cb40d4be91b7` |
| 構文解析器のアダプター | 2つのクローンで終了コード0、標準出力が一致（Step 2から変化なし） |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は432件がすべて成功した。プロセスの出力の伏せ字化は、秘密情報を含む入力を、ランダムな300通りと全バイト位置の
2分割でチャンクへ分けて与え、一括投入と同じ結果になり、秘密情報が残らないことを確かめた。10 MiBの出力でも、伏せ字化のメモリのピークが
5 MB未満に収まる（出力総量に比例しない）。タイムアウト系のfixtureの後に、子孫プロセスが残らないことも確かめた。

実装計画 §9の「Coreが自分自身をcheck・verifyできる状態」について、リポジトリのルートの`.spec/`のREQ-001とREQ-002を
一時的に`approved`へ変えた複製で`bitz verify`を実行し、両方の検証対象が`passed`（テスト割当て1件、試験83件）となることを確かめた。
現在のREQはいずれも`draft`であり、`approved`への変更は人間の確認を待つ。

仕様の記述だけでは一意に決まらず、実装で次のとおり解釈した。

- プロセスの起動前に遮断したテスト割当ての診断の置き場所は、診断レジストリの継続単位で分ける。継続単位`skip-target`の条件
  （`VERIFY-BINDING-MISSING`）は検証対象の`diagnostics`へ、継続単位`skip-binding`の条件は最上位の`diagnostics`へ置く
  （`SINGLE-061`、`126-08`、`126-09`）。
- 1つの検証対象にテスト割当て不足の原因が複数あっても、最初の1件だけを返し、その検証対象の`contextDigest`を`null`とする（`SINGLE-061`）。

Step 4のCoreが後続Stepへ残した暫定実装は、複合ワークスペース（`--all-workspaces`、修飾ID、`resolution.workspaces`）だけである。

## 2026-09-25: Step 5（未認定時点の記録）

下表の6件と2件は、同日にfixtureを規範文へ訂正して解消した（次節）。

状態は`In progress`である。2026-09-25時点でStep 1〜5の完了条件310件のうち304件がCoreで通過する
（コミット`29c5006`、`uv run fixtures/run_conformance.py --core plugins/bitz-core --step 5`）。
残る6件は、fixtureと規範文が食い違うため、Coreを規範文どおりに実装すると通過しない。
[ADR-051](../../docs/02.設計書/10_決定記録/ADR-051_適合fixtureの変更手続きを確定する.md)により、訂正には人間の管理者の承認を要する。

| fixture | 食い違い |
|---|---|
| `MULTI-020-09`、`020-10` | 生成器が1つの`relations.requires`へ同じIDを最大1,000回並べる。文書・フロントマター・状態仕様 §11は、配列の重複を診断`SPEC-FM-SCHEMA-001`とするが、fixtureは`passed`を期待する |
| `MULTI-020-15`、`020-16`、`021-08` | 生成したTECHのフロントマターが最大64,758バイトで、安全な入出力 §4のフロントマターの上限32 KiBを超える。fixtureはテスト割当ての実行、または`verifyBindingCount`の超過を期待する |
| `MULTI-012` | 期待する`EAI-CORE-ID-002`の`line`が見出し行（13行目）を指し、要約も、同じ条件の`SINGLE-011`（2回目の出現位置、「規範文IDが重複しています」）と異なる |

次の2件は、Gate A認定済みのfixtureどうし、またはfixtureと規範文が食い違うが、Coreをfixtureへ合わせて通過させている。

- `multiWorkspace.maxMembers`: 複合ワークスペース仕様 §2は、既定20の実効上限を超えれば`blocked`とするが、`MULTI-020-01`〜`02`は
  `maxMembers`を省略したまま、メンバー数99と100でそれぞれ`passed`を期待し、`MULTI-021-01`は上限100で遮断を期待する。
  Coreはメンバー数を、絶対上限100だけで判定する。
- ファイル名のIDが不一致の文書の`checkedDocumentCount`: `SINGLE-014`は0、`MULTI-011`のメンバーの結果は1を期待する。

## 2026-09-25: Step 5

前節の食い違いは、管理者の承認を得てfixtureを規範文へ訂正し（`f6cfebb`、Gate A再認定は
[適合fixture検証記録](../../fixtures/conformance/適合fixture検証記録.md)）、Coreを、メンバー数の実効上限と
スキップした文書の件数について追従させた（`12ec48e`）。fixtureの訂正とCoreの変更は別のコミットにした。

コミット`12ec48e4b754efc9a87bde24f13155c2935c802a`に対して`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 310件（Step 5は`MULTI-*`の60件）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで310件すべて`passed`。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0e3ab7041c5769e4856706042aa0207edce7308421a53833378e03d066c6574d` |
| 構文解析器のアダプター | 2つのクローンで終了コード0、標準出力が一致（Step 2から変化なし） |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は508件がすべて成功した。複合ワークスペースのgoldenのハッシュ値（`MULTI-002-01`）は、fixture側の参照計算を
読まずに仕様から独立に実装して一致した。`PYTHONHASHSEED`の2つの値でも同じ結果になる。入力のバイト数268,435,456の境界
（`MULTI-020-06`）で、Coreの`Maximum resident set size`は約226 MiBだった（複合ワークスペース仕様 §10.1の目標1 GiB以下）。

生成fixture（`resultDigest`）の期待結果は、独立実装の規則のもとでは文面を知る手段がないため、司令塔がfixture側のレビュー済みの参照計算から
再構成し、ハッシュ値の一致を確かめたうえで、作業者へ期待値として渡した（計算手順ではなく期待値の扱い）。

仕様の記述だけでは一意に決まらず、実装で次のとおり解釈した。

- `bitz.compat`の`migration`は、準備手順で適用済みの変更集合が、原子的な複合ワークスペース化または完全なロールバックに
  なっているかを、読取り専用で検証する（fixtureの副作用の期待値が`read-only`であるため）。`to-multi-workspace`は基準版と比較しない。
- `consumer result-shape`は、最上位の`workspace`と、`multiWorkspace`／`workspaces`の有無だけで、排他的な外形を判定する。
- `verify --all-workspaces`は、`commandDefinitionCount`の上限を実行計画が確定した後に判定し、`verifyBindingCount`と同時に
  超過した場合は`verifyBindingCount`を報告する（コマンドの起動前）。

## 2026-09-26: Step 1〜5の再判定

Step 2〜5の節に残した実装時の仕様解釈を、2026-09-25に管理者が承認した方針で規範文へ明記し（`e0793b5`、ADR-054を含む）、
fixtureを追従させ（`235f329`、Gate A再認定は[適合fixture検証記録](../../fixtures/conformance/適合fixture検証記録.md)）、
Coreを追従させた（`ac48fa0`）。Gate Bが`Passed`のStepに属するfixtureを変えたため、ADR-051によりStep 1〜5を判定し直した。
これにより、各節の「仕様側の明確化を要する候補」はすべて規範文に反映済みである。

コミット`ac48fa0dca0bc8ca1ed65b2ee21a88acfcb41d4d`に対して`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。Step nのGate BはStep 1からnまでを累積して判定するため、
この結果はStep 1〜5の再判定を兼ねる。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 318件（追加した`SINGLE-106-06`〜`07`、`128`〜`133`と訂正した`SINGLE-061`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで318件すべて`passed`。所要時間と検査対象のパスを除いた結果のSHA-256は両方`77b2f92060330ffff17ccd39ce1acbc04af2b2c519af2d5484a7306a92d5235a` |
| 構文解析器のアダプター | 2つのクローンで終了コード0、標準出力が一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は517件がすべて成功した。

## 2026-09-26: 簡易フローの実証を行った後の確認

簡易フローの実証（TASK-001、REQ-003）で`reportio.py`を変更した（`ce75f5f`）ため、Step 1〜5を確認した。
コミット`09dbb451dae49fa2dc1e6e844f4c98cfbb5ee30f`に対して`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。2つのクローンで318件すべて`passed`、結果のSHA-256は両方
`77b2f92060330ffff17ccd39ce1acbc04af2b2c519af2d5484a7306a92d5235a`（前回と同じ）。構文解析器のアダプターも2つのクローンで一致した。

## 2026-09-27: 複合ワークスペース全体の`doctor`を実装した後のStep 1〜5の再判定

`MULTI-026-01`〜`02`の追加に伴い、従来は未実装のまま終了していた`doctor --all-workspaces`に、次を実装した。
ルートワークスペースと全メンバーのワークスペースに固有の検査、メンバーをID順に並べた結果、
非成功の後も処理を継続すること、最上位の状態の集約、テキスト出力の集計である。
fixtureを追加した後、Coreを追従させる前に、新規の2件が0件`passed`であることを確認した。追従させた後には、2件とも`passed`となった。

コミット`1b64033862841b9547dcb4048fe693a60638300c`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 320件（`MULTI-026-01`〜`02`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで320件すべて`passed`。所要時間と検査対象のパスを除いた結果のSHA-256は両方`669f222ae310eac0e86dd6b2ffda163ec49dbfe152f0d25c84c5961ead324a38` |
| 構文解析器のアダプター | 2つのクローンで終了コード0、標準出力が一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は549件がすべて成功した。

## 2026-10-05: 先行TASKが完了済みのTASKの`implement`を直した後のStep 1〜5の再判定

目的`implement`でTASKを起点にしたとき、`requires`する先行TASKが`done`でも`CTX-STATE-001`で止めていた欠陥を直し
（`targetexpand.py`。`done`のTASKを止めるのは起点にした場合だけ）、これを固定する`SINGLE-134`（Step 3）を追加した。
fixtureを追加した後、修正前のCoreでは`SINGLE-134`が`blocked`／終了コード2（`CTX-STATE-001`）で失敗し、修正後のCoreでは`passed`となることを確かめた。

コミット`283bf33b4634f227d74316b5b3ebbd04f398583a`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 321件（`SINGLE-134`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`2f2806785f93c39cb3bbbe60a4c4f8cd3e2aed5efdbcbc8256f39496d5522e84` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は578件がすべて成功した。

## 2026-10-05: 具体化文書の提示形式を直した後のStep 1〜5の再判定

距離2以上の具体化文書を、所有する規範文が制約台帳になくても提示形式`normative`にしていた欠陥を直し（`context.py`。
`normative`にするのは所有する規範文がすべて制約台帳に収録される具体化文書だけ）、これを固定する`SINGLE-135`と`SINGLE-136`（Step 3）を追加した。
fixtureを追加した後、修正前のCoreでは2件が`normative`を返して失敗し、修正後のCoreでは2件とも`passed`となることを確かめた。

コミット`d7b91a57c096a4a393aeae750dac9197418087e4`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 323件（`SINGLE-135`と`SINGLE-136`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`247d53070dadd839e831f084f9485fa2d52fcf6120a7d617b3cf7004a76354c6` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は583件がすべて成功した。

## 2026-10-05: 目的verifyでの先行TASKの検査を直した後のStep 1〜5の再判定

目的`verify`でTASKを起点にしたとき、先行TASKが`done`でなくても検査せずに通していた欠陥を直し（`targetexpand.py`。
`CTX-TASK-DEPENDENCY-001`を目的`implement`と`verify`の両方で返す）、これを固定する`SINGLE-137`と`SINGLE-138`（Step 4）を追加した。
fixtureを追加した後、修正前のCore（コミット`a869bbc7`の版）では`SINGLE-137`が`passed`／終了コード0で失敗し、`SINGLE-138`は修正の前後とも
`passed`となることと、修正後のCoreでは2件とも`passed`となることを確かめた。

コミット`588e3b1e4d54af0925d913e8262b93f2bc95bbc6`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 325件（`SINGLE-137`と`SINGLE-138`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`d3c827d01412b450df4c205eb2f1daa4594527afdc3ece9a09b2c50c861671c5` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は587件がすべて成功した。

## 2026-10-06: 文書の距離を最短にした後のStep 1〜5の再判定

文書の距離を、閉包を作るときに辿ったエッジ1本を1段とした起点からの最短の段数にし（`targetexpand.py`。置換済みの起点の後継は距離1）、
これを固定する`SINGLE-139`〜`141`（Step 3）を追加した。修正の前後で、既存の325件の期待値はすべて変わらないことを確かめた。
fixtureを追加した後、修正前のCore（コミット`5d4ab90c`の1つ前の版）では3件とも失敗し（差異は並び順と提示形式だけで、コンテキストのハッシュ値と
診断は一致する）、修正後のCoreでは3件とも`passed`となることを確かめた。

コミット`e734456fc6bea6661619bb85d0d3f7d3323fa580`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 328件（`SINGLE-139`〜`141`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`414feb812703e35006595a6245a02fe0f3a8c6c2ee69fe72d1eaa1074a46daae` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は595件がすべて成功した。

## 2026-10-06: 目的implementとverifyで状態draftの文書を含めないようにした後のStep 1〜5の再判定

目的`implement`と`verify`では、閉包の文書を`refines`する状態`draft`の文書を閉包へ含めないようにし（`targetexpand.py`）、これを固定する
`SINGLE-142`（Step 3）と`SINGLE-143`（Step 4）を追加した。修正の前後で、既存の328件の期待値はすべて変わらないことを確かめた。
fixtureを追加した後、修正前のCore（コミット`90ba92a3`の版）では2件とも失敗し、修正後のCoreでは2件とも`passed`となることを確かめた。

コミット`b3b14b113312089505eaea845bf5d9c438370509`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 330件（`SINGLE-142`と`SINGLE-143`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`bbdedfa655f1f4d9717c9d1088a146d76ef248dc7d973f3ca22a385d9a187fe5` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は597件がすべて成功した。

## 2026-10-07: TASKを起点にしたときの依存先の状態検査を直した後のStep 1〜5の再判定

TASKを起点にしたときの依存先の状態検査を直し（`targetexpand.py`。先行TASKは直接の参照先だけを`CTX-TASK-DEPENDENCY-001`で扱い、目的`verify`では
起点の`requires`の閉包（TASKとADRを除く）の適用可能性も検査する）、これを固定する`SINGLE-144`〜`146`（Step 3とStep 4）を追加した。修正の前後で、
既存の330件の期待値はすべて変わらないことを確かめた。fixtureを追加した後、修正前のCore（コミット`863b5b33`の版）では3件とも失敗し、修正後のCoreでは
3件とも`passed`となることを確かめた。

コミット`eea1c2cf00c48cf15416b2ad4cd376cd0a0afb6b`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 333件（`SINGLE-144`〜`146`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`701e7ddfd4f84526ca95a3c2ed53c6b74521a87086073fe6239fd9f39facb195` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は602件がすべて成功した。

## 2026-10-07: 状態acceptedでないADRへのrequiresを型制約で返すようにした後のStep 1〜5の再判定

状態が`accepted`でないADRへの`requires`を型制約の`CTX-RELATION-TYPE-001`で返し、状態の診断と併記するようにし（`targetexpand.py`、`context.py`、`verify.py`）、
これを固定する`SINGLE-147`〜`149`（Step 3とStep 4）と`MULTI-027-01`／`02`（Step 5）を追加した。修正の前後で、既存の333件の期待値はすべて変わらないことを確かめた。
fixtureを追加した後、修正前のCore（コミット`60c3d849`の版）では5件とも失敗し、修正後のCoreでは5件とも`passed`となることを確かめた。
`MULTI-027-01`／`02`は、独立レビューで見つかった修正途中の回帰（他のメンバーの文書を経由した`proposed`のADRが診断なしで成功する）でも失敗する。

コミット`cf98a189af4b48f4279d1457538b0dbd2632b067`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 338件（`SINGLE-147`〜`149`と`MULTI-027-01`／`02`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`84a69ec27a8402273d1cc26d93269b3c4981e2e634209cf5f43655ed97804b0e` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は609件がすべて成功した。

## 2026-10-10: contextの設定の診断を直した後のStep 1〜5の再判定

`context`の設定の不在と不適合を正しい診断で返し、設定の警告を`context`と`verify`の結果に加えるようにし（`context.py`、`verify.py`、`contextrender.py`）、
これを固定する`SINGLE-150`〜`153`（Step 3）を追加した。修正の前後で、既存の338件の期待値はすべて変わらないことを確かめた。
fixtureを追加した後、修正前のCore（コミット`5e70ea3d`の版）では4件とも失敗し、修正後のCoreでは4件とも`passed`となることを確かめた。

コミット`532a9e1d1f7fce797a76d0682376db73f1aa5269`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 342件（`SINGLE-150`〜`153`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`3256b39221e01b3012ddda0366d61ddca936a0d6e3efe774e2e4695f9237395d` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は617件がすべて成功した。

## 2026-10-10: ハッシュ値の材料のコマンドとタイムアウトを共通化した後のStep 1〜5の再判定

ハッシュ値の材料の`commands`と`verifyTimeouts`を、文書の`verify`で補完して解決した収録したテスト割当てから、`context`と`verify`で同じ関数で作るようにし
（`context.py`、`verify.py`）、これを固定する`SINGLE-154`（Step 3）と`SINGLE-155`（Step 4）を追加した。修正の前後で、既存の342件の期待値はすべて変わらないことを確かめた。
fixtureを追加した後、修正前のCore（コミット`5b61a822`の版）では2件とも失敗し（2件のハッシュ値は互いにも食い違う）、修正後のCoreでは2件とも`passed`となることを確かめた。

コミット`f4a2bcd5e75284a652ac43fabf6c139f54ef8029`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 344件（`SINGLE-154`と`SINGLE-155`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0fac8044b8b55c603ac0cd91ee6aadab9252ed427068871dba6aa32a2b6b605c` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は621件がすべて成功した。

## 2026-10-11: TASKがaddressesする規範文のないTECHのテスト割当てを作るようにした後のStep 1〜5の再判定

TASKが`addresses`する規範文のないTECHの文書単位のテスト割当てを`verify`で作り、`addresses`の参照が規範文かどうかを索引で判定するようにし
（`targetexpand.py`、`verify.py`）、これを固定する`SINGLE-156`、`SINGLE-157`（Step 4）と`MULTI-028`（Step 5）を追加した。修正の前後で、
既存の344件の期待値はすべて変わらないことを確かめた。fixtureを追加した後、修正前のCore（コミット`88896f3a`の版）では3件とも失敗し
（`MULTI-028`は例外で終了する）、修正後のCoreでは3件とも`passed`となることを確かめた。

コミット`f2a4fa5a804b63ec71a6ff986301215f27f16983`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 347件（`SINGLE-156`、`SINGLE-157`、`MULTI-028`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`7f59a8a18b9a585156d14a6f37cca4929f75a605764ea06e0193ef0434453e37` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は627件がすべて成功した。

## 2026-10-11: 引数なしのcheckと--full、--workspaceを複合ワークスペースに対応させた後のStep 1〜5の再判定

`check`を複合ワークスペースに対応させ（`check.py`、`basecompare.py`、`multirelate.py`）、これを固定する`MULTI-029-01`〜`03`（Step 5）を追加した。
修正の前後で、既存の347件の期待値はすべて変わらないことを確かめた。fixtureを追加した後、修正前のCore（コミット`82d60f2d`の版）では3件とも失敗し、
修正後のCoreでは3件とも`passed`となることを確かめた。

コミット`584e509fa54c92059d3b5a4ee2016fc8b4d5be27`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 350件（`MULTI-029-01`〜`03`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`25b7fcb004e1bace1f8fb7ebed0881c707df7f60e561bc3e76dcb32412c6993c` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は647件がすべて成功した。

## 2026-10-11: Gitの呼び出しを現在のディレクトリによらずリポジトリ全体に対して行うようにした後のStep 1〜5の再判定

`gitutil.py`のGitの呼び出しを現在のディレクトリによらずリポジトリ全体に対して行うようにし、これを固定する`SINGLE-158`（Step 3）と`MULTI-030-01`、`02`（Step 5）を追加した。
修正の前後で、既存の350件の期待値はすべて変わらないことを確かめた。fixtureを追加した後、修正前のCore（コミット`2baa0b79`の版）では3件とも失敗し、
修正後のCoreでは3件とも`passed`となることを確かめた。

コミット`a15fcb036089d15da0f21d2e9877c90abb418aa6`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 353件（`SINGLE-158`、`MULTI-030-01`、`02`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`97a8701b896e12ffc9a1b0e0051b05fbd49400982e2306ae69bf53d96ce1ae52` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は661件がすべて成功した。

## 2026-10-11: `--workspace`でルートを選ぶ場合とdoneのTASKをimplementの起点にする場合のfixtureを追加した後のStep 1〜5の再判定

Coreを変えずに、`MULTI-031-01`、`02`（Step 5）と`SINGLE-159`（Step 3）を追加した。現行のCoreで3件とも`passed`となり、Coreのコピーに要点を壊す変異を入れると
失敗することを確かめた。

コミット`71243ffc71a09e8e25fa06bdaf44d85ef4bc58f6`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 356件（`MULTI-031-01`、`02`、`SINGLE-159`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`27306d9b39bac4b3b222a87be2f51b35abaa8b0c668aa521676ce4719e6a30a0` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は661件がすべて成功した。

## 2026-10-12: doctorでプラグインの要求のCore APIの範囲と対応機能を判定するようにした後のStep 1〜5の再判定

`doctor`のプラグインの要求の判定（ADR-061）を実装し（`cliargs.py`、`doctor.py`、`messages.py`）、これを固定する`SINGLE-160`〜`164`（Step 1。`164`は`01`〜`08`）と
`MULTI-032`（Step 5）を追加した。修正の前後で、既存の356件の期待値はすべて変わらないことを確かめた。fixtureを追加した後、修正前のCore（コミット`5927890b`の版）では
13件とも失敗し、修正後のCoreでは13件とも`passed`となることを確かめた。

コミット`9ee8a756d03b5cb57bdbdbcd0fc8a5c0338607cf`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 369件（`SINGLE-160`〜`164`、`MULTI-032`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0394df8d30077b941c1f757a189bad7f964559685ddfbadcf3339179ba37cdd6` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は705件がすべて成功した。

## 2026-10-12: Coreの出力文言を書き換えた後のStep 1〜5の再判定

Coreの出力文言の英語の一般語を日本語にし（ADR-062、表記規則 §3.5）、管理者が承認した対応表の文言で140件のfixtureの期待値を訂正した。
修正前のCore（コミット`a5d4229e`の版）では、期待値を訂正した140件だけが失敗し、ほかの229件は通過することを確かめた。修正後のCoreでは369件すべてが`passed`となる。
この記録の過去の節に書いた診断の要約の文言（「tagが不正です」など）は、認定した時点の記録として当時の文言のままとする。

コミット`5db2711417c177167be360434292699058ad0af9`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 369件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0394df8d30077b941c1f757a189bad7f964559685ddfbadcf3339179ba37cdd6`（前回と同じ。結果は各fixtureの判定を記録し、期待値の文言を含まない） |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は705件がすべて成功した。

## 2026-10-12: 同じ条件の診断の文言をそろえた後のStep 1〜5の再判定

`CTX-STATE-001`、`CTX-COVERAGE-TEST-001`、承認されていないADRへの`requires`の`CTX-RELATION-TYPE-001`、`CTX-TASK-DEPENDENCY-001`の文言を、管理者が承認した文型にそろえ
（ADR-062、表記規則 §3.5の7）、16件のfixtureの期待値を訂正した。修正前のCore（コミット`1141b313`の版）では、期待値を訂正した16件だけが失敗し、ほかの353件は
通過することを確かめた。修正後のCoreでは369件すべてが`passed`となる。

コミット`6f4be139fbf61c01d6e8432cba5e388cf9c47333`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 369件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0394df8d30077b941c1f757a189bad7f964559685ddfbadcf3339179ba37cdd6`（前回と同じ） |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は721件がすべて成功した。

## 2026-10-12: doctorの診断に修復手順を付けた後のStep 1〜5の再判定

`doctor`の診断に、管理者が承認した修復手順（`suggestedAction`）を付け（`doctor` §8、ADR-062、実装の確認事項C29）、9件のfixtureの期待値を訂正した。
修正前のCore（コミット`414c0de0`の版）では、期待値を訂正した9件だけが失敗し、ほかの360件は通過することを確かめた。修正後のCoreでは369件すべてが`passed`となる。

コミット`aac53402e52f000f1370a55744666afeda1688ad`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 369件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0394df8d30077b941c1f757a189bad7f964559685ddfbadcf3339179ba37cdd6`（前回と同じ） |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は733件がすべて成功した。

## 2026-10-12: doctor --all-workspacesのルートのEARS-AIの非互換をdoctorの診断コードで返すようにした後のStep 1〜5の再判定

全体事前検査が`doctor`の`SPEC-DOCTOR-EARS-001`を返すようにし、ルートの設定の版が非対応で止まったときに`catalog`を`blocked`で置くようにした（`multiws.py`、`doctor.py`）。
これを固定する`MULTI-033`（Step 5）を追加した。修正の前後で、既存の369件の期待値はすべて変わらないことを確かめた。修正前のCore（コミット`f5de9a43`の版）と、
カタログの検査項目の修正の直前のCore（コミット`bff2f546`の`multiws.py`）では`MULTI-033`が失敗し、修正後のCoreでは`passed`となることを確かめた。

コミット`6c4b36907a654d2e20d51e37312c34cffaad00a2`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 370件（`MULTI-033`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0965316ad03cc61b7b5c37e4ed230d63efdfa5fb1c250a1382ad8c15a0484eab` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は735件がすべて成功した。

## 2026-10-17: 複合ワークスペースの単独のverifyとdoctorで作業ワークスペースを選ぶようにした後のStep 1〜5の再判定

単独の操作で作業ワークスペースを選ぶ処理を`activews.py`にまとめ、`check`、`context`、`verify`、`doctor`から使うようにした（実装の確認事項C24・C38）。
複合ワークスペース内の単独の`doctor`は、全体事前検査に成功したときに`catalog`を`passed`で置く。これを固定する`MULTI-034-01`〜`MULTI-034-06`と
`MULTI-035-01`〜`MULTI-035-03`（Step 5）を追加した。修正前のCore（コミット`0cf697eb`の版）では、追加した9件だけが非成功（`failed` 5件、`error` 4件）となり、
既存の370件はすべて通過することを確かめた。修正後のCoreでは379件すべてが`passed`となる。

コミット`6f4f33755e97d9a405c8d21b685390938e60aa24`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 379件（`MULTI-034-01`〜`MULTI-034-06`、`MULTI-035-01`〜`MULTI-035-03`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`dbf720e2aade08ad6be8ee3589c24001511a06241ff6d22a867a5b843e7f3b2b` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は761件がすべて成功した。

## 2026-10-18: 複合ワークスペースの単独操作が全体事前検査で停止するようにした後のStep 1〜5の再判定

単独の`context`、`check`、`verify`、`doctor`が、複合ワークスペースの全体事前検査が非成功なら診断を返して止めるようにした（`activews.py`、`multiws.py`、
`config.py`、各操作。実装の確認事項C27、ADR-063）。これを固定する`MULTI-036-01`〜`MULTI-036-13`（Step 5）を追加した。修正前のCore（コミット`60d00bff`の版）では、
追加した13件のうち11件が非成功（`failed` 9件、`error` 2件）となり、止まらない境界の`MULTI-036-06`と`MULTI-036-08`は通過し、既存の379件はすべて通過することを確かめた。
修正後のCoreでは392件すべてが`passed`となる。

コミット`3ab3a48132686358d19a7478c8b35b07ca622f67`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 392件（`MULTI-036-01`〜`MULTI-036-13`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`1f384998396080013c29069634f2568b59a85bc433f3227b26ed0a3561a82803` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は807件がすべて成功した。

## 2026-10-18: 複合ワークスペースの除外の指定と入れ子の複合ワークスペースを実装した後のStep 1〜5の再判定

`multiWorkspace.exclude`の検証、除外した範囲の効果、除外した範囲の中の単一ワークスペースと入れ子の複合ワークスペースの決定、Gitのパスの写像を実装した
（`multiws.py`、`gitutil.py`、`messages.py`。ADR-064）。これを固定する`MULTI-037-01`〜`MULTI-037-27`（Step 5）を追加した。除外を実装する前のCore（コミット`cbbb57d9`の版）では、
追加した27件のうち21件が非成功（`failed` 21件）となり、境界の対照の`MULTI-037-20`、`-21`、`-24`〜`-27`は通過し、既存の392件はすべて通過することを確かめた。
除外を実装した直後のCore（コミット`f87ed4f3`の版）では、`multiWorkspace`が設定不適合なら除外を信用しない規則を固定する`MULTI-037-24`〜`-27`の4件だけが非成功となることを確かめた。
修正後のCoreでは419件すべてが`passed`となる。

コミット`a6dbed8d2ed7bf5be2964dbc0adb86c6354806f8`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 419件（`MULTI-037-01`〜`MULTI-037-27`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`1279bf69335b702ed3f92416c5188f118c44d9d06934e5c447574a009474cd9f` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は881件がすべて成功した。

## 2026-10-19: 複合ワークスペースの閉包の循環、別名の二重収録、evidenceの修飾、interpretのADRの検出を直した後のStep 1〜5の再判定

`context.py`、`verify.py`、`relations.py`、`targetexpand.py`、`multirelate.py`、`document.py`を直した（実装の確認事項C18・C21・C19・D7）。
これを固定する`MULTI-038-01`〜`MULTI-038-22`（Step 5）を追加した。修正前のCore（コミット`ccaa660b`の版）では、追加した22件のうち17件が非成功（`failed` 17件）となり、
対照の`MULTI-038-02`、`-05`、`-06`、`-10`、`-14`は通過し、既存の419件はすべて通過することを確かめた。修正後のCoreでは441件すべてが`passed`となる。
修正の途中で`verify --all-workspaces`が約40%遅くなったが、正規の文書の一覧を対象展開ごとに1回だけ作るように直し、修正前と同じ所要時間に戻したことを独立レビューで測った。

コミット`291ea55ab603df07fd4f42f35a20939757b730c6`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 441件（`MULTI-038-01`〜`MULTI-038-22`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`bb4fd6f37b262bc466300d2985e050cff91b93ca28b39ea8330d4cccdb4edfbe` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は916件がすべて成功した。

## 2026-10-20: verifyのテスト割当ての欠落の重複を所有ワークスペースで区別した後のStep 1〜5の再判定

`verify.py`の`_process_single_target`で、テスト割当ての欠落の診断の重複を除くキーに所有ワークスペースを加えた（実装の確認事項C23）。これを固定する
`MULTI-039-01`〜`MULTI-039-04`（Step 5）を追加した。修正前のCore（コミット`f92a46ef`の版）では、追加した4件のうち3件が非成功（`failed` 3件）となり、
単一ワークスペースの対照の`MULTI-039-04`と既存の441件はすべて通過することを確かめた。修正後のCoreでは445件すべてが`passed`となる。

コミット`ada931f306445f3fcc9f2089b57b44a55872f61b`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 445件（`MULTI-039-01`〜`MULTI-039-04`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`4f121f19ae8fb777c5eeab1ba415865c6728f9652fcc51f842d097730196c9e5` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は926件がすべて成功した。

## 2026-10-20: doctorでGitの不在と設定の停止を独立した原因として返すようにした後のStep 1〜5の再判定

`multiws.precheck`に、ルートの設定で停止したときもGitの境界を確定できなければ`SPEC-MULTI-GIT-001`を加える引数を足し、`doctor`（`--all-workspaces`と単独の
`doctor`）だけが使うようにした（実装の確認事項C33、ADR-065）。これを固定する`MULTI-040-01`〜`MULTI-040-10`（Step 5）を追加した。修正前のCore（コミット`c0cdcc4e`の版）では、
追加した10件のうち5件が非成功（`failed` 5件）となり、ほかの操作とGitがある場合の対照の5件と既存の445件はすべて通過することを確かめた。修正後のCoreでは455件すべてが`passed`となる。

コミット`5a8913a84d4112d73aeaf3d864c0501aa7918b08`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 455件（`MULTI-040-01`〜`MULTI-040-10`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`c51a86243b02af22eb7879b17d2b0dabaefe9d71fbb26bacaa06c4553fd7b10f` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は937件がすべて成功した。

## 2026-10-21: verifyの早期に返す結果のrevisionと--reportを直した後のStep 1〜5の再判定

`verify.py`で、`revision`の算出を早期に返す処理より前へ移し、`--report`が指定されていれば状態にかかわらずレポートを保存するようにした（実装の確認事項C41）。
これを固定する`SINGLE-165-01`〜`SINGLE-165-07`（Step 4）を追加した。修正前のCore（コミット`e04b03cb`の版）では、追加した7件がすべて非成功（`failed` 7件）となり、
既存の455件はすべて通過することを確かめた。修正後のCoreでは462件すべてが`passed`となる。`.spec/`のないリポジトリの`verify --report`は、`check --report`と同じく
`SPEC-REPORT-WRITE-001`が加わり、`blocked`／2から`error`／3に変わる。

コミット`30c340e6fbd05b7c489f226cc967e120bb52319c`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 462件（`SINGLE-165-01`〜`SINGLE-165-07`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0b3690cd1013bf193eaae4563bd85c7a1c4242d82438b04e81f348c207547db8` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は959件がすべて成功した。

## 2026-10-24: 単独のverifyの上限を実行計画の確定後に判定するようにした後のStep 1〜5の再判定

`activews.select_active`に`skip_limit_dimensions`を足し、`verify.py`で`--all-workspaces`の上限の判定を共通化して、複合ワークスペースの単独の`verify`も
`commandDefinitionCount`を実行計画を確定した後に`verifyBindingCount`と合わせて判定するようにした（実装の確認事項C40、ADR-066）。これを固定する
`MULTI-041-01`〜`MULTI-041-04`（Step 5）を追加した。修正前のCore（コミット`d3c1e052`の版）では、追加した4件のうち2件（`-01`の優先、`-04`の終了コード）が非成功
（`failed` 2件）となり、対照の`-02`、`-03`と既存の462件はすべて通過することを確かめた。修正後のCoreでは466件すべてが`passed`となる。

コミット`be741ca5e1297f769cc664f80a86b35e6ad53e3c`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 466件（`MULTI-041-01`〜`MULTI-041-04`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`c03ec02a32596ed176c44723aa31832460c6a0c80c8a8390179cf40c728741ee` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は975件がすべて成功した。

## 2026-10-24: 単一ワークスペースのcontextの早期に返す結果のrevisionを直した後のStep 1〜5の再判定

`context.py`の`_empty_bundle`に`revision`を渡し、単一ワークスペースの`context`の早期に返す9か所の結果でも、求めた`revision`を返すようにした（実装の確認事項C45）。
これを固定する`SINGLE-166-01`〜`SINGLE-166-11`（Step 3）を追加した。修正前のCore（コミット`c3110be3`の版）では、追加した11件のうち9件が非成功（`failed` 9件）となり、
`revision: null`が正しい対照の`-10`、`-11`と既存の466件はすべて通過することを確かめた。修正後のCoreでは477件すべてが`passed`となる。

コミット`81d09c51ce7bf4867d3dffdb4fcf4bad00fbf477`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 477件（`SINGLE-166-01`〜`SINGLE-166-11`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`64c75c62dd431b1df042d2972e2e447d1f61b6ca5380a07282fa1e68e82e2074` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は991件がすべて成功した。

## 2026-10-25: 複合ワークスペースのcontextの並びを修飾IDで比べるようにした後のStep 1〜5の再判定

`context.py`の`documents`の並べ替えと、規範文の並び（`_merge_expansions`）で、複合ワークスペースのときだけ出力する修飾IDで比べるようにした（実装の確認事項C46）。
これを固定する`MULTI-042-01`〜`MULTI-042-03`（Step 5）を追加した。修正前のCore（コミット`a2ca532b`の版）では、追加した3件のうち2件が非成功（`failed` 2件）となり、
単一ワークスペースの対照の`-03`と既存の477件はすべて通過することを確かめた。修正後のCoreでは480件すべてが`passed`となる。

コミット`2ffe7183b98055cc270e377489a8edba6f6b1452`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 480件（`MULTI-042-01`〜`MULTI-042-03`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`fb6b05a70ed9c8632f764d89eb8c777d7e10df5d295748267caea87a1d52d84b` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1007件がすべて成功した。

## 2026-10-25: 複合ワークスペースのルートとメンバーのworkspace.idの省略を通さないようにした後のStep 1〜5の再判定

`multiws.py`の全体事前検査で、複合ワークスペースのルートの設定が有効な`workspace.id`を明示しなければ`SPEC-MULTI-CONFIG-001`の1件だけで止め、
版の非対応やGitの境界で止まるときもルートの同一性を`null`にした。メンバーの省略は、カタログの`id`が`root`でもカタログとの不一致とする（実装の確認事項C42）。
これを固定する`MULTI-043-01`〜`MULTI-043-18`（Step 5）を追加した。修正前のCore（コミット`b50d1596`の版）では、追加した18件のうち17件が非成功（`failed` 17件）となり、
ルートが`root`を明示する対照の`-12`と既存の480件はすべて通過することを確かめた。修正の途中のCore（コミット`8040e4ab`の版）では、版の非対応と空の`multiWorkspace`の
`-13`〜`-18`の6件だけが非成功となった。修正後のCoreでは498件すべてが`passed`となる。

コミット`38a6cb0caa9b15578d85237bf0b6b1be86577e68`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 498件（`MULTI-043-01`〜`MULTI-043-18`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`14c5e8fac5aeb5b48af3b27db442440ff6295358e32223e3a169b7f645a84404` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1026件がすべて成功した。

## 2026-10-25: checkのレポートの保存の失敗の診断を§7の順に並べるようにした後のStep 1〜5の再判定

`check.py`で、`--report`の保存の失敗の診断`SPEC-REPORT-WRITE-001`を、単独の`check`と`--all-workspaces`の両方で、ほかの診断と同じ結果・診断・終了コード §7の順に並べるようにした
（実装の確認事項C51。`verify`は並べ直していた）。これに合わせて`SINGLE-072`と`SINGLE-125-06`（Step 5）の期待値を訂正した。修正前のCore（コミット`921230ea`の版）では、
訂正した2件だけが非成功（`failed` 2件）となり、ほかの496件はすべて通過することを確かめた。修正後のCoreでは498件すべてが`passed`となる。

コミット`68184d289d440ee119d26fcc45c16814b546f3eb`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 498件（訂正した`SINGLE-072`と`SINGLE-125-06`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`14c5e8fac5aeb5b48af3b27db442440ff6295358e32223e3a169b7f645a84404`（前回と同じ） |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1033件がすべて成功した。

## 2026-10-25: verifyの規範文とコンテキストのハッシュ値の材料の規範文をIDの辞書順に並べるようにした後のStep 1〜5の再判定

`verify.py`で`targetResults[].statements`を出力するIDの重複なし辞書順にし（実装の確認事項C52）、`context.py`と`verify.py`でコンテキストのハッシュ値の材料の
`documents[].statements`を`id`のコードポイント辞書順に置くようにした（実装の確認事項C60）。これを固定する`MULTI-044-01`〜`MULTI-044-05`（Step 5）を追加した。
修正前のCore（コミット`5312f867`の版）では、追加した5件のうち4件（`-01`、`-02`、`-03`、`-05`）が非成功となり、対照の`-04`と既存の498件はすべて通過することを確かめた。
C52だけを直した時点のCore（コミット`df26cb1e`の版）では、ハッシュ値の差だけで`-01`と`-05`の2件が非成功となった。修正後のCoreでは503件すべてが`passed`となる。

コミット`04c214d11502f24d563a2fcfdb22356a6a014dc1`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 503件（`MULTI-044-01`〜`MULTI-044-05`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`23f5f4887d99320e44b512f46b6fe15c85669fe87d2bad1d85f8e47820b90582` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1042件がすべて成功した。

## 2026-10-26: --all-workspacesの早期の結果のレポートを保存するようにした後のStep 1〜5の再判定

`activews.py`、`check.py`、`verify.py`で、`check --all-workspaces`と`verify --all-workspaces`の全体事前検査の停止と、`verify`の実行計画の上限超過の結果を、
`--report`のときルートワークスペースの`.spec/reports/`へ保存するようにした（実装の確認事項C53）。これを固定する`MULTI-045-01`〜`MULTI-045-14`（Step 5）を追加した。
修正前のCore（コミット`2032e47a`の版）では、追加した14件のうち12件が非成功となり、`--report`を指定しない対照の`-09`、`-10`と既存の503件はすべて通過することを確かめた。
保存の失敗の診断を並べ替えずに末尾に足す変異体では、`-11`、`-12`の2件だけが非成功となった。修正後のCoreでは517件すべてが`passed`となる。

コミット`d7f8951ce15418eea9d0f09797419170221dea66`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 517件（`MULTI-045-01`〜`MULTI-045-14`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`176d569f237999dcee5209e45c59bf3a49aec12adb1e9809ad01c85cf1ba01b9` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1053件がすべて成功した。

## 2026-10-26: checkが自ワークスペースを修飾したcoversを非修飾形式と同じに扱うようにした後のStep 1〜5の再判定

`multirelate.py`の`tests[].covers`の検査で、自ワークスペースを自身のIDで修飾した参照を非修飾形式へそろえて比べるようにした（実装の確認事項C56）。
これを固定する`MULTI-046-01`〜`MULTI-046-04`（Step 5）を追加した。修正前のCore（コミット`1bc00199`の版）では、追加した4件のうち3件（`-01`、`-02`、`-03`）が非成功となり、
非修飾の対照の`-04`と既存の517件はすべて通過することを確かめた。修正後のCoreでは521件すべてが`passed`となる。

コミット`eed31f8cfc13a391745c35b3a94b4a65e001fd69`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 521件（`MULTI-046-01`〜`MULTI-046-04`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`d50508dfa7f5e956c0ec78c11d97596a864bf9d2150898173b1d6b1f8f49adbd` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1057件がすべて成功した。

## 2026-10-27: SPEC-TEST-COVERAGE-001の文言を広げた後のStep 1〜5の再判定

`messages.py`の`SPEC-TEST-COVERAGE-001`の`summary`を、管理者が承認した「フィールドcoversの参照先が存在しないか、対応できません」へ広げた（実装の確認事項C67）。
これに合わせて`SINGLE-026`と`MULTI-046-03`（Step 5）の期待値を訂正した。修正前のCore（コミット`953c8c25`の版）では、訂正した2件だけが非成功（`failed` 2件）となり、
ほかの519件はすべて通過することを確かめた。修正後のCoreでは521件すべてが`passed`となる。

コミット`2b6b807d7f4a1eb3a52d914458570b9ad07fe987`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 521件（訂正した`SINGLE-026`と`MULTI-046-03`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`d50508dfa7f5e956c0ec78c11d97596a864bf9d2150898173b1d6b1f8f49adbd`（前回と同じ） |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1057件がすべて成功した。

## 2026-10-27: 複合ワークスペースの診断の文言で作業ワークスペースのIDも修飾するようにした後のStep 1〜5の再判定

`targetexpand.py`と`context.py`で、複合ワークスペースの状態、TASKの依存、カバレッジの診断の`summary`（TASKの依存は`suggestedAction`も）に差し込む作業ワークスペースの
文書IDと規範文IDを修飾するようにした（実装の確認事項C47・C65）。これを固定する`MULTI-047-01`〜`MULTI-047-05`（Step 5）を追加した。修正前のCore（コミット`7fca47d3`の版）では、
追加した5件がすべて非成功となり、既存の521件はすべて通過することを確かめた。修正後のCoreでは526件すべてが`passed`となる。

コミット`af38883cf2db9be32c30c0f8ebeab664d70b84fd`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 526件（`MULTI-047-01`〜`MULTI-047-05`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`14468f1288036d7a5573f5e238774347f2d3bc8973e52bbfbde8224d0111f48e` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1068件がすべて成功した。

## 2026-10-27: 値が空のmultiWorkspaceの宣言を宣言ありとして扱うようにした後のStep 1〜5の再判定

`multiws.py`で、ルートの設定の値が空の`multiWorkspace:`の宣言をメンバー0件の設定不適合（`SPEC-MULTI-CONFIG-001`）、メンバーの設定の値が空の宣言を
`SPEC-MULTI-MEMBER-001`とし、基準版の比較でも`members: []`と同じに扱うようにした（実装の確認事項C58・C63）。これを固定する`MULTI-048-01`〜`MULTI-048-09`（Step 5）を追加した。
修正前のCore（コミット`98bdb96d`の版）では、追加した9件のうち6件（`-01`〜`-04`、`-06`、`-07`）が非成功となり、`members: []`の対照の`-05`、`-08`、`-09`と既存の526件はすべて通過することを確かめた。
基準版の扱いを直す前のCoreでは`-06`、`-07`の2件だけが非成功となった。修正後のCoreでは535件すべてが`passed`となる。

コミット`c5a0f8b0c9ed4669b99051dd86e1fd40db973535`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 535件（`MULTI-048-01`〜`MULTI-048-09`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`00f6bd1e42dbc962fd53ffd32690e2de8b32c8e526035b65f5ed2300c3ec6564` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1077件がすべて成功した。

## 2026-10-28: 設定を読めない結果の同一性をnullにした後のStep 1〜5の再判定

`config.py`で、設定ファイルの上限の超過と読取りの失敗のとき、既定値`root`を補わずワークスペースの同一性を`null`にした（実装の確認事項C59）。
これに合わせて`SINGLE-078`の期待値を訂正し、`MULTI-049-01`、`MULTI-049-02`（Step 5）を追加した。修正前のCore（コミット`d0bc937b`の版）では、
この3件だけが非成功となり、ほかの534件はすべて通過することを確かめた。修正後のCoreでは537件すべてが`passed`となる。

コミット`2aa9149738a2664065ef068cea721e4255379ea5`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 537件（訂正した`SINGLE-078`と、`MULTI-049-01`、`MULTI-049-02`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`1d030cb93f21f489c740c98ce7a99e519b384782d1d07a66e4742b995c3d7827` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1088件がすべて成功した。

## 2026-11-02: 複合ワークスペースの閉包の他のワークスペースの循環も報告するようにした後のStep 1〜5の再判定

`multirelate.py`、`context.py`、`verify.py`で、複合ワークスペースの`context`と`verify`が、閉包に入った他のワークスペースの文書が宣言する辺の循環も
`check`の完全検査と同じ範囲で報告するようにした（実装の確認事項C44）。これを固定する`MULTI-050-01`〜`MULTI-050-07`（Step 5）を追加した。
修正前のCore（コミット`97b5bb44`の版）では、追加した7件のうち4件（`-01`、`-02`、`-03`、`-05`）が非成功となり、対照の`-04`、`-06`、`-07`と既存の537件はすべて通過することを確かめた。
修正後のCoreでは544件すべてが`passed`となる。

コミット`2db03ebd17303b3dcca1d0d7bf93f4c7cfda247d`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 544件（`MULTI-050-01`〜`MULTI-050-07`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`d0d3d0db21121d50b9ca6b21c5003c943467e164be0fc23a1ef3488f53b66bfb` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1095件がすべて成功した。

## 2026-11-02: コマンドのcwdの字句と所有を検査するようにした後のStep 1〜5の再判定

`config.py`でコマンドの`cwd`の字句を検査し、`verify.py`で実パスが所有領域の外の`cwd`のテスト割当てを起動しないようにした（実装の確認事項C82・C86）。
あわせて、全体の`verify`で起動前に遮断したテスト割当ての診断を、テスト割当てを所有するワークスペースへ置くようにした（`03_verify.md` §6）。
これを固定する`SINGLE-167-01`〜`SINGLE-167-09`（Step 4）と`MULTI-051-01`〜`MULTI-051-06`（Step 5）を追加した。
修正前のCore（コミット`0efc499b`の版）では、追加した15件のうち12件（`SINGLE-167-01`〜`07`、`MULTI-051-01`〜`05`）が非成功となり、対照の`SINGLE-167-08`、`SINGLE-167-09`、`MULTI-051-06`は通過することを確かめた。
修正後のCoreでは559件すべてが`passed`となる。

コミット`0cc59a2cbb106caeebf4201cd6bd5c8f414b5b91`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 559件（`SINGLE-167-01`〜`09`と`MULTI-051-01`〜`06`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`1741e347c219696a46feacc13273758d9d509fab3ef6c7d16f6542f9760d3cea` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1105件がすべて成功した。

## 2026-11-02: テスト割当てをルートワークスペースを先頭に実行するようにした後のStep 1〜5の再判定

`verify.py`で、テスト割当ての実行と単独の操作の`commands[]`の並びを、ワークスペースの処理順（ルートワークスペースを先頭、その後をワークスペースIDの辞書順）、
コマンド名の辞書順にした（実装の確認事項C62・C61）。これを固定する`MULTI-052-01`〜`MULTI-052-06`（Step 5）を追加した。
修正前のCore（コミット`1483e408`の版）では、追加した6件のうち4件（`-01`、`-02`、`-03`、`-06`）が非成功となり、対照の`-04`、`-05`と既存の559件はすべて通過することを確かめた。
修正後のCoreでは565件すべてが`passed`となる。

コミット`4c6e9ee6993117d9f213bfd8781651b85af33fc4`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 565件（`MULTI-052-01`〜`MULTI-052-06`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`1c96ae69731ee6859b7d9bb50ab9e4de476c827e317e6af2fd7acab8d0f93d94` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1108件がすべて成功した。

## 2026-11-02: 全体操作で各ワークスペースの設定の警告を返すようにした後のStep 1〜5の再判定

`multiws.py`、`check.py`、`verify.py`で、`check`と`verify`の全体操作が、全体事前検査を通過した各ワークスペースの設定の警告を、そのワークスペースの`diagnostics`へ置くようにした
（実装の確認事項C22）。これを固定する`MULTI-053-01`〜`MULTI-053-06`（Step 5）を追加した。
修正前のCore（コミット`f41b11e4`の版）では、追加した6件のうち5件（`-01`、`-02`、`-04`、`-05`、`-06`）が非成功となり、`doctor`の対照の`-03`と既存の565件はすべて通過することを確かめた。
修正後のCoreでは571件すべてが`passed`となる。

コミット`2878bd0bdd50a4995ad0bc1ca8bad6635ea2ce4b`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 571件（`MULTI-053-01`〜`MULTI-053-06`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`bec4d0da0dfc4b5843364d6b8e762dbce3729fa035977ecec0174e046368dd9c` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1109件がすべて成功した。

## 2026-11-03: contextとverifyでrelatedの参照切れの警告を返すようにした後のStep 1〜5の再判定

`context.py`と`verify.py`で、閉包の文書が宣言する`related`の参照切れの警告を、`context`と`verify`の結果に加えるようにした（実装の確認事項C78）。
これを固定する`SINGLE-168-01`〜`SINGLE-168-06`（Step 3・Step 4）と`MULTI-054-01`〜`MULTI-054-04`（Step 5）を追加した。
修正前のCore（コミット`e146c782`の版）では、追加した10件のうち8件（`SINGLE-168-01`〜`05`、`MULTI-054-01`、`02`、`04`）が非成功となり、対照の`SINGLE-168-06`、`MULTI-054-03`と既存の571件はすべて通過することを確かめた。
修正後のCoreでは581件すべてが`passed`となる。

コミット`31431bd0fcc2985580aaf3ad1ccd6c4bd7df7444`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 581件（`SINGLE-168-01`〜`06`と`MULTI-054-01`〜`04`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`e523e218eb0ea480074dbb97f021927a677dfffee82b2a11ae207803277b842a` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1121件がすべて成功した。

## 2026-11-03: 文書IDでrefinesする具体化文書の規範文を対象規範文に含めるようにした後のStep 1〜5の再判定

`targetexpand.py`で、見つけた具体化文書を規範文IDと文書IDの両方の`refines`で推移的に辿り、文書を起点にした場合は起点の文書を文書IDで`refines`する文書の規範文も
対象規範文に含めるようにした（実装の確認事項C54）。これを固定する`SINGLE-169-01`〜`SINGLE-169-09`（Step 3・Step 4）と`MULTI-055-01`〜`MULTI-055-04`（Step 5）を追加した。
修正前のCore（コミット`afa4d034`の版）では、追加した13件のうち10件（`SINGLE-169-01`〜`04`、`SINGLE-169-07`〜`09`、`MULTI-055-01`、`02`、`04`）が非成功となり、
対照の`SINGLE-169-05`、`SINGLE-169-06`、`MULTI-055-03`と既存の581件はすべて通過することを確かめた。修正後のCoreでは594件すべてが`passed`となる。

コミット`e0414fb75643a98b6643092deac2aa2489e0036c`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 594件（`SINGLE-169-01`〜`09`と`MULTI-055-01`〜`04`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`fb3eb2b1e43344274b8c5e82afa555bb4e12cd4f0d368b050575c81cce2c8216` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1130件がすべて成功した。

## 2026-11-03: 複合ワークスペースの影響の候補と文書IDの重複のsummaryを修飾するようにした後のStep 1〜5の再判定

`document.py`、`basecompare.py`、`check.py`などで、複合ワークスペースの`SPEC-IMPACT-OUTDATED-001`と`SPEC-ID-DUPLICATE-001`の`summary`に差し込む作業ワークスペースの文書IDを修飾し、
`check --all-workspaces`のメンバーの影響の候補で自ワークスペースを修飾した参照も照合するようにした（実装の確認事項C69・C80）。これを固定する`MULTI-056-01`〜`MULTI-056-05`（Step 5）を追加した。
修正前のCore（コミット`8e09f7b1`の版）では、追加した5件がすべて非成功となり、対照の`SINGLE-015`、`SINGLE-033`、`MULTI-029-02`、`MULTI-047-01`と既存の594件はすべて通過することを確かめた。
修正後のCoreでは599件すべてが`passed`となる。

コミット`9b19d7b6cb251802b6f9b4e6db45fb9545f9eb9d`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 599件（`MULTI-056-01`〜`MULTI-056-05`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`8f2c9f4cf2c0237e7ce1a675667af29bb44a504eac6d8daf0a037c533abcbd89` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1134件がすべて成功した。

## 2026-11-03: メンバーの設定の診断のpathを複合ワークスペースのルートからの相対にした後のStep 1〜5の再判定

`multiws.py`で、全体事前検査が返すメンバーの設定の診断の`path`を、複合ワークスペースのルートからの相対パスにした（実装の確認事項C72）。
`MULTI-049-02`の期待値を訂正し、`MULTI-057-01`〜`MULTI-057-06`（Step 5）を追加した。
修正前のCore（コミット`17934a0f`の版）では、`MULTI-049-02`と`MULTI-057-01`〜`03`が非成功となり、C37の対照の`MULTI-057-04`〜`06`、`MULTI-049-01`とほかの既存のfixtureはすべて通過することを確かめた。
修正後のCoreでは605件すべてが`passed`となる。

コミット`27b11e23e0e7aef1bcced4471645a6773c6437a4`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 605件（訂正した`MULTI-049-02`と`MULTI-057-01`〜`06`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`ff7757e2ab3fe55cfa44b4885d80a5ee4276628bc88ba78f160915ca88ecfd1c` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1136件がすべて成功した。

## 2026-11-03: 単一ワークスペースの--workspaceと宣言のない--all-workspacesを直した後のStep 1〜5の再判定

`activews.py`、`multiws.py`などで、単一ワークスペースの`--workspace`を同一性を構成できないときは比べず、宣言のない`--all-workspaces`を引数不正にした（実装の確認事項C73・C64）。
これを固定する`SINGLE-170-01`〜`SINGLE-170-08`（Step 1・3・4・5）を追加した。
修正前のCore（コミット`c4ff9233`の版）では、追加した8件のうち6件（`-01`、`-02`、`-04`〜`-07`）が非成功となり、対照の`-03`、`-08`と既存の605件はすべて通過することを確かめた。
修正後のCoreでは613件すべてが`passed`となる。

コミット`282d59b380520d539d29cbaf875bff31efb1fd6a`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 613件（`SINGLE-170-01`〜`08`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`021bb23b0acae46e3b9445b85fb1162073b5c65a79fa70214074115b25fc4d07` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1140件がすべて成功した。

## 2026-11-03: Gitのないdoctorのカタログの不適合を直した後のStep 1〜5の再判定

`multiws.py`で、Gitの境界を確定できずに止まる`doctor`が、ルートの設定の本文だけで判定できるカタログの不適合（ルートの`workspace.id`の省略、
`multiWorkspace`の型と件数、除外のパスの不正。`SPEC-MULTI-CONFIG-001`）も`SPEC-MULTI-GIT-001`と並べて返し、検査項目`catalog`を`failed`とするようにした
（実装の確認事項C50、ADR-070）。これを固定する`MULTI-058-01`〜`MULTI-058-06`（Step 5）を追加した。
修正前のCore（コミット`496eecb8`の版）では、追加した6件のうち3件（`-01`〜`-03`）が非成功となり、対照の`-04`〜`-06`と既存の613件はすべて通過することを確かめた。
修正後のCoreでは619件すべてが`passed`となる。

コミット`4f1ed3068c52313c5c3e9e390ce37256ee97604b`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 619件（`MULTI-058-01`〜`06`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`aeb9ac2083391fc700e8132b8d1346a7ebbd6b88212db5c31b3508c7050031ac` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1143件がすべて成功した。

## 2026-11-04: フロントマターのパスのglobの文字を直した後のStep 1〜5の再判定

`frontmatter.py`で、フロントマターのパス（`implements`、`changes`、`tests[].path`）が閉じ括弧`]`もglobの文字として拒否するようにした
（実装の確認事項C43。globの文字は`*?[]`の4つ）。これを固定する`SINGLE-171-01`〜`SINGLE-171-08`（Step 2）を追加した。
修正前のCore（コミット`76f643bc`の版）では、追加した8件のうち3件（`-01`〜`-03`）が非成功となり、対照の`-04`〜`-08`と既存の619件はすべて通過することを確かめた。
修正後のCoreでは627件すべてが`passed`となる。

コミット`b32629d3d94faee3076e7025b9d47fd4fbb1f9b6`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 627件（`SINGLE-171-01`〜`08`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`171ab0d708303a98ef5a4ae41087c0cb38f1e052592eae5ca5c7c758f85dbb46` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1147件がすべて成功した。

## 2026-11-04: argvの要素の上限とフロントマターのパスの形式の文言を直した後のStep 1〜5の再判定

`messages.py`、`frontmatter.py`、`verify.py`で、`{tests}`展開後のargvの要素の上限と、フロントマターのパスの形式の不正に、理由の分かる文言を返すようにした
（実装の確認事項C84・C85。文言はADR-062により管理者が承認）。`SINGLE-171-01`〜`SINGLE-171-06`（Step 2）の期待値の`summary`を訂正した。
修正前のCore（コミット`d06b30b1`の版）では、訂正した6件が`summary`の差で非成功となり、対照の`SINGLE-171-07`・`08`と既存の619件はすべて通過することを確かめた。
修正後のCoreでは627件すべてが`passed`となる。

コミット`c38d86588a2e409208b91317b31f58ad27d75ce2`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 627件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`171ab0d708303a98ef5a4ae41087c0cb38f1e052592eae5ca5c7c758f85dbb46`（前回と同じ。合否だけが変わらない） |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1152件がすべて成功した。

## 2026-11-07: 参照計算Bを直し、閉包の起点の規則のfixtureを追加した後のStep 1〜5の再判定

fixture側の参照計算Bを関係・トレースモデル §6.1〜§6.4のとおりに直し（実装の確認事項C91）、逆参照の出発点が起点を所有する文書だけであることを固定する
`SINGLE-172-01`〜`02`（Step 3）と`MULTI-059-01`〜`03`（Step 5）を追加した。Coreは変えていない（Coreは修正前から規範どおり）。
修正前の参照計算Bに差し替えると、追加した5件の検算がすべて失敗し、修正後の参照計算Bと現在のCoreでは632件すべてが`passed`となる。

コミット`2510fb91b69fc9ee0f72a9d08cf64747b7c8cfa6`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 632件（`SINGLE-172-01`〜`02`、`MULTI-059-01`〜`03`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`b741fa81f7361b5562124eed3d6e297d22e5cfb85c996312f7c2fcaf45660d48` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1152件がすべて成功した。

## 2026-11-07: パスの字句の規則をそろえた後のStep 1〜5の再判定

`frontmatter.py`、`config.py`、`multiws.py`、`lex.py`で、フロントマターのパスの空のセグメントと末尾の`/`（`changes`の末尾の`/`1つを除く）と、すべてのパスの字句の
制御文字（U+0000〜U+001F、U+007F）を拒否するようにした（実装の確認事項C101〜C103）。これを固定する`SINGLE-173-01`〜`12`（Step 2・4）と
`MULTI-060-01`〜`02`（Step 5）を追加した。修正前のCore（コミット`34736275`の版）では、追加した14件のうち陽性の9件が非成功となり、対照の5件
（`changes`の`src/`、NUL、空白、`.`のセグメント、`cwd`のNUL）と既存の632件はすべて通過することを確かめた。修正後のCoreでは646件すべてが`passed`となる。

コミット`d8a367a4c187c3060f6c83a92abf22be4b2268f9`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 646件（`SINGLE-173-01`〜`12`、`MULTI-060-01`〜`02`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`c7e37179e828b710c787b99d940036a4e885929521bad057bd74180f20dbd17d` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1158件がすべて成功した。

## 2026-11-07: 所有と包含を実パスで判定するようにした後のStep 1〜5の再判定

新しいモジュール`pathown.py`に所有と包含の判定をまとめ、`relations`、`multirelate`、`verify`、`check`（TASKの`changes`のシンボリックリンク）から使うようにした
（実装の確認事項C88・C90の手順4・5、N1・N3）。上位のディレクトリのシンボリックリンクを解決した実パスと、ファイルシステム上の同一性で判定する。
これを固定する`SINGLE-174-01`〜`10`（Step 2・4）と`MULTI-061-01`〜`07`（Step 5）を追加した。修正前のCore（コミット`5190d978`の版）では、
追加した17件のうち陽性の12件が非成功となり、対照の5件と既存の646件はすべて通過することを確かめた。修正後のCoreでは663件すべてが`passed`となる。

コミット`05a4d97bb558b50bd2c2a3e27c1643bb634362ae`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 663件（`SINGLE-174-01`〜`10`、`MULTI-061-01`〜`07`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`b9c7b9247d875a0b8afacf73316fae0e67170f191c90c5a7be19b2945a456c7d` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1200件がすべて成功した。

## 2026-11-08: verifyがテスト対応のパスとcoversを検査するようにした後のStep 1〜5の再判定

`verify.py`（`_make_test_checker`）と`relations.check_coverage`で、`verify`がその検証対象が使うテスト対応のテストのパスの存在と所有境界、`covers`の妥当性を検査し、
違反は`check`と同じ診断で検証対象を`failed`、`skip-target`とするようにした（N2、実装の確認事項C92、PR-cの独立レビューのM1）。これを固定する
`SINGLE-175-01`〜`08`（Step 4）と`MULTI-062-01`〜`07`（Step 5）を追加し、不正な`covers`を入力に持っていた`MULTI-039-03`・`04`の入力を適法な形に直した
（診断と状態の期待値は保つ）。修正前のCore（コミット`bd1aa8a0`の版）では、追加した15件のうち陽性の11件が非成功となり、対照の4件と既存のfixtureは通過する
（訂正後の`MULTI-039-03`・`04`の入力は、修正前のCoreでも通過する）。修正後のCoreでは678件すべてが`passed`となる。

コミット`95561a74d7e7feeb8f7d0b1e9dc1a490545c2916`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 678件（`SINGLE-175-01`〜`08`、`MULTI-062-01`〜`07`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`946738c49fb696ea1250236701aa777ff846e2df679f72e4d81f2cf3dc3cda3f` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1220件がすべて成功した。

## 2026-11-08: 全体操作のtext出力と起動した後の診断の置き場所を直した後のStep 1〜5の再判定

`textrender.py`で、`check`と`verify`の`--all-workspaces`のtext出力を結果・診断・終了コード §7どおりにし（実装の確認事項C94）、`verify.py`で、全体の`verify`の
起動した後の診断をテスト割当てを所有するワークスペースへ置くようにした（C89）。これを固定する`MULTI-063-01`〜`06`（Step 5）を追加した。
修正前のCore（コミット`a70bd089`の版）では、追加した6件のうち陽性の5件が非成功となり、対照の`MULTI-063-06`と既存の678件はすべて通過することを確かめた。
修正後のCoreでは684件すべてが`passed`となる。

コミット`68ad1005dc597fd7750d7ae15e894e388d039879`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 684件（`MULTI-063-01`〜`06`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`1fe12efa3c00aeb110a78a5c5a133a5255a673e0d031fdfcf34389b015fbf24a` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1237件がすべて成功した。

## 2026-11-08: verifyが閉包の上限を判定するようにした後のStep 1〜5の再判定

`context.py`から上限の判定（`closure_limit_summary`など）を共有の関数へくくり出し、`verify.py`の`_process_single_target`で使うようにした（実装の確認事項C95）。
上限を超えた検証対象は`CTX-LIMIT-001`（`blocked`）で止め、テストを起動せず、`related`の参照切れの警告を加えない。これを固定する`SINGLE-176-01`〜`06`（Step 4）と
`MULTI-064-01`〜`06`（Step 5）を追加した。修正前のCore（コミット`35d6b297`の版）では、追加した12件のうち陽性の8件が非成功となり、対照の4件と既存の684件は
すべて通過することを確かめた。修正後のCoreでは696件すべてが`passed`となる。

コミット`a4003a5dffa279267df466deb8ec0ca26a3f1a58`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 696件（`SINGLE-176-01`〜`06`、`MULTI-064-01`〜`06`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`dcba9a00f259c909b68925fbfe1459dd63c7b47265a754381d5c72900a99f07a` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1262件がすべて成功した。

## 2026-11-09: 閉包の重複とIDを読めない文書の扱いを直した後のStep 1〜5の再判定

`dupclosure.py`を加え、閉包を作る辺の向きに辿った到達集合から文書IDの重複を`context`・`verify`・`check`の結果へ返すようにした（実装の確認事項C96）。
`basecompare.py`では、基準版と同じパスにIDを読めないファイルがある文書を削除とみなさず比較から外し、`check`ではそのファイル自身の診断を返し、
そのファイルへの直接の逆参照を検査するようにした（C105）。これを固定する`SINGLE-177-01`〜`17`（Step 4）と`MULTI-065-01`〜`08`（Step 5）を追加した。
修正前のCore（コミット`aea133e3`の版）では、追加した25件のうち陽性の18件が非成功となり、対照の7件と既存の696件はすべて通過することを確かめた。
修正後のCoreでは721件すべてが`passed`となる。

コミット`9cddf41ad96c860cc437e4e40788b43b1d1eec1f`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 721件（`SINGLE-177-01`〜`17`、`MULTI-065-01`〜`08`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`0b9ceddc3221ddc41c09459590abe4616b632e8d24d6323e6979524a9e46d26c` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1314件がすべて成功した。

## 2026-11-15: 閉包を到達可能性で求めるようにした後のStep 1〜5の再判定

`targetexpand.py`の閉包を、ADR-071のとおり、下方向の出発点からの具体化と上方向の依存の到達可能性で求める1つの関数にした。
TASKを起点とする場合は`addresses`の参照先の所有文書を下方向の出発点とし、`draft`の`advisory`は下方向の文書を`refines`するものに限る（実装の確認事項C106）。
`dupclosure.py`の文書IDの重複の候補の絞り込みを同じ到達可能性に揃え、共通のREQを多数の文書が`refines`する構成の遅さを直した（C112。601ファイル・重複80件の`verify`で51.2秒から1.9秒）。
これを固定する`SINGLE-178-01`〜`17`、`SINGLE-177-18`（Step 4）と`MULTI-066-01`・`02`、`MULTI-065-09`（Step 5）を追加し、`MULTI-059-03`の期待値を訂正した。
修正前のCore（コミット`7d653e12`の版）では、`SINGLE-178`の陽性10件、`MULTI-066-01`、`MULTI-059-03`の12件が非成功となり、ほかの726件はすべて通過することを確かめた。
重複の候補の絞り込みの是正前のCore（コミット`b217bff2`の版）では、`SINGLE-177-18`と`MULTI-065-09`が非成功となることを確かめた。修正後のCoreでは742件すべてが`passed`となる。

コミット`9b5192497521ec5db785ea2ddd1a7c2055944252`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 742件（`SINGLE-178-01`〜`17`、`SINGLE-177-18`、`MULTI-066-01`・`02`、`MULTI-065-09`を含む）と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`3386baa01f0d2d78a1a530ff854460b9a7eb09bc15beb40f1cc6245975cc94f2` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.12.3、uv 0.11.28（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1335件がすべて成功した。

## 2026-11-16: シンボリックリンクを辿らず、パスをNFCの字句で比べるようにした後のStep 1〜5の再判定

ADR-071のDecision 1のとおり、`pathown.py`にNFCの字句のパス（包含・所有）と、親のディレクトリの項目名との完全一致による存在の検査（`PathResolver`）を置き、
`realpath`と、デバイス・iノードによる同一性の比較をCoreのパスの判定から除いた。`verify`は、プロセスへ渡す`{tests}`を存在の検査で一致した実在の綴りで組み立て、
明示した仕様文書のパスの曖昧さを`skip-document`の文書を含めて数え、選んだ設定のディレクトリとカタログのメンバーのパスをNFCで照合する。
これを固定する新しい43件と、期待値を訂正した19件、文言を変えた3件を足した（`SINGLE-179`、`MULTI-067`ほか）。
修正前のCore（コミット`968bc84`の版）では、step 5の785件のうち53件が非成功となり（新しい欠陥の30件と`MULTI-067-14`を含む、期待値の訂正19件、文言3件）、
ほかの732件（対照を含む）はすべて通過することを確かめた。修正後のCoreでは785件すべてが`passed`となる。

コミット`57895e4ea5a32c6fff5dd9b8c73404137c572705`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 785件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。所要時間と検査対象のパスを除いた結果のSHA-256は両方`81f469c4082b80635a85f39b06edf903abdde1ab311c36af66ba0216d6fed72c` |
| 構文解析器のアダプター | 2つのクローンで一致 |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1400件がすべて成功した（3件はスキップ）。

## 2026-11-17: 上限の値を設定で小さくできるようにした後のStep 1〜5の再判定

[ADR-076](../../docs/02.設計書/10_決定記録/ADR-076_上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする.md)のとおり、`bitz.yaml`の`limits`で
上限の値を絶対上限以下に小さくできるようにした。新しいモジュール`limits.py`が15のキーと絶対上限を持ち、各操作の開始時に実効の上限を1つ決めて下へ渡す。
固定の定数（`document.py`の大きさと件数、`frontmatter.py`の配列の項目数、`multiws.py`の`HARD_LIMITS`と`EXCLUDE_LIMIT`、`verify.py`の引数列）は除いた。
`doctor`は、設定が`limits`を宣言していれば結果の最上位に実効の値を返す。`check --base`は、基準版のスナップショットの上限を基準版のコミットの内容で数え、
読めなければ`SPEC-MULTI-GIT-001`とする（これまで基準版の上限は検査していなかった）。フロントマターの大きさは、区切りの行の間の各行を改行を含めて数える。

実寸の上限のfixture（`MULTI-020-*`、`MULTI-021-*`、`MULTI-041-*`の28件）は、Stepから外して手動の一覧へ移した（ADR-076 Decision 7）。
小さい上限の適合fixture 69件は、実装の前のCoreでは大半が非成功となり、実装の後はすべて`passed`となる。
独立レビュー（2回。いずれも条件付きの合格）の指摘を是正した後に、次の認定を行った。

コミット`8b80dd674ae4640b1a2f68b471cd7fc82eb94511`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 826件と、`parserChecks` 4件。実寸の上限の28件は対象外（手動の検証） |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`fe1f7eee3fb3c2c9da99d667b550a2bf9a71e4286aa8d1736a1e8e9e9cc399b1` |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

同じコミットで、Core固有の単体試験1456件のうち1455件が成功し（3件はスキップ）、1件はCIの分割計画の試験の件数の期待値（821）が古いことで失敗した。
期待値を826へ改めた後、`test_ci_gate_b.py`と`test_gate_c.py`はすべて成功した。この訂正は試験の期待値だけで、Coreとfixtureは変えていない。

実寸の上限の検証は、Gate Cの最終の集約の前に、確定したコミットで1回実行して記録する（ADR-076 Decision 8）。
既知の問題として、単一ワークスペースの仕様文書のファイル数の超過で、`context`と`verify`が原因の診断を返さない（`check`は停止する）。別の作業で直す。

## 2026-11-17: 仕様文書のファイル数の超過でcontextとverifyも操作を止めるようにした後のStep 1〜5の再判定

単一ワークスペースで仕様文書のファイル数が上限を超えたとき、`context`と`verify`は空のカタログのまま続け、原因の`SPEC-INPUT-LIMIT-001`ではなく
`CTX-ROOT-MISSING-001`を返していた（ADR-076の独立レビューで判明。`limits`で上限を小さくできるようになり、起こしやすくなった）。
`build_catalog`の後で停止を確かめ、設定の停止と同じ経路で返すようにした。修正前のCoreでは`SINGLE-180-14`と`15`が非成功、修正後は829件すべてが`passed`となる。
独立レビューの判定はPASS（複合ワークスペースでは全体事前検査が先に止めることを、実際のGitリポジトリで確かめた）。

コミット`987ee944a7cd6500a8a53a39ec34bdf980eb378e`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 829件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`8a59d5ce0bf9dfa04a3f56d3f506242bef5f9976c9d37abdbfcd9321d0f9debf` |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は1460件がすべて成功した（3件はスキップ）。

## 2026-11-18: `--help`と`--version`を加えた後のStep 1〜5の再判定

ADR-075のとおり、`cliargs.detect_info_request`が引数列の解析の前に`--help`と`--version`の起動を判定し、`cli.py`がワークスペースの探索、設定の読取り、
Gitの呼出しより前に、標準出力へUTF-8で書いて終了コード0で返す。`--version`は`doctor`の`core.version`と同じ定義（`doctor.CORE_VERSION`）を使う。
ヘルプの文言は`messages.py`の1か所にあり、各操作の公開構文は操作仕様 §2と一字違わず一致する（単体試験が仕様から読んで照合する）。
到達しない`notimpl.py`と`cli.py`の未実装の操作の分岐を除いた。
修正前のCoreでは`SINGLE-127-20`〜`46`の27件のうち22件が非成功（終了コード4を期待する5件は通過）、修正後は856件すべてが`passed`となる。
独立レビューは条件付きの合格で、`--timeout`の説明の誤りと、harnessが終了コード4の比較を緩められる経路の指摘を是正した。
レビューでは、`strace`で`--help`と`--version`がGit、作業ディレクトリ、設定にアクセスしないことを確かめた。

コミット`be2420024ec7b8857fdf6280f635d35571cb8efc`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 856件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`6bd3a6612d651e271adbdb5aee36cb8c6ec4b29c2081f76ec5b4e4e1aa18f3e5` |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は、Coreが同じ内容のコミット`8ca9eb56`で1475件がすべて成功した（3件はスキップ。`be242002`との違いはfixtureの監査の1ファイルだけ）。

## 2026-11-18: 入れ子のワークスペースをTASK境界から除き、journalとplansを予約した後のStep 1〜5の再判定

ADR-074のとおり、単一ワークスペースのTASK境界の比較から、入れ子のワークスペース（作業ツリーまたは基準版に`.spec/bitz.yaml`を持つ下位のディレクトリ。
名前が`.spec`のセグメントを含むディレクトリを除く）の配下の変更と、`.spec/journal`、`.spec/plans`の変更を除く。入れ子として除いたときは、
最も内側のルートごとに`SPEC-TASK-BOUNDARY-003`（`warning`）を返す。判定は境界の外の候補がある場合だけ、候補の祖先だけを調べ、基準版は候補の設定だけを
`git ls-tree`で問い合わせる。`.spec/journal`と`.spec/plans`は`.spec/reports`と同じく既知のエントリとする。
独立レビューは2回（1回目は条件付きの合格で、`.spec/.spec/bitz.yaml`で境界をすり抜けられることと、設定のファイル1つで黙って境界から外せることを指摘。
2回目はPASS）。

コミット`fa26ac412d5b54c5c18c7e2e24cdb3ef257bf721`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 900件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`d5fb97464d042e05fab3f55a042b76cc288f87b57ef584c6704562b21289f02d` |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は、Coreが同じ内容のコミット`cbae1406`で1510件がすべて成功した（3件はスキップ。`fa26ac41`との違いはfixtureのharnessの時間の上限だけ）。

## 2026-11-21: Gate Aの2つ目のチェックアウトで監査の自己試験を省いた（ADR-077）後のStep 1〜5の再判定

ADR-077は、fixtureの監査とGate Aの認定の手順だけを変え、fixtureの入力と期待値、Coreの実装は変えていない。

コミット`dddc9b1db9f3e881c87abc9021db6ab9eb2a9321`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た（所要時間は333秒）。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 900件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`d5fb97464d042e05fab3f55a042b76cc288f87b57ef584c6704562b21289f02d`（前回の認定と同じ） |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

## 2026-11-22: 承認済みの契約の保護をTECHへ広げ、途中のコミットで判定した後のStep 1〜5の再判定

ADR-072、ADR-078〜082のとおり、承認済みの契約の保護をTECHへ広げ、端点の比較で違反の候補がある場合だけ、基準版から`HEAD`までの途中のコミットを読む。
途中の状態として認めるのは、状態を`draft`または`outdated`へ変えた版である。シャロークローンの境界、欠けたオブジェクト、`limits.historyCommitCount`の超過では、
途中のコミットを完全には読めないとし、違反のままとする。

あわせて、次のように変えた。
- CoreのGitの呼出しは、部分クローンの遅延取得をしない（`GIT_NO_LAZY_FETCH=1`と`GIT_ALLOW_PROTOCOL`）。
- 単一ワークスペースで基準版の仕様文書を読めない場合は、`SPEC-GIT-BASE-001`（`blocked`）とする。
- 保護の有無は、基準版と現在版の設定のどちらかで有効なら有効とする。
- 基準版の読取りは、ファイルごとの`git show`から1つの`cat-file --batch`へ変えた。

実装の独立レビューは2回行った。
- 1回目: 条件付き。遅延取得、途中の版の配列の上限、試験の不足、性能、例外の取りこぼしを指摘。これがADR-082の裁定のもとになった。
- 2回目: PASS。ただし試験の不足を2件指摘し、どちらも単体試験を足した。
- 性能（検収者の実測）: 仕様文書2,001件、途中のコミット5,002件で、1回目の実装の27.6秒から1.6秒になった。

コミット`fe42c137f77908476b382e75dc20caf1a4f149b9`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た（381秒）。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 960件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`e5970bb04396ecbb436f1f5af71e7d1ce01fca3229a592ae18436a341b9c8e5f` |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は、`fe42c137`で1551件がすべて成功した（3件はスキップ）。その後に単体試験2件を足したコミット`b8b68930`（Coreとfixtureは`fe42c137`と同じ）では、1553件がすべて成功した（3件はスキップ。作業者の実行と、司令塔による足した試験のファイルの再実行）。

既知の問題: 部分クローンでは、変更集合を求めるGitの呼出しが失敗し、引数なしの`check`の対象の選択、TASK境界、影響候補が失われ得る（ADR-082の`Notes`）。別のADRと別のPRで直す。

## 2026-11-23: 変更集合を名前の変更の検出なしに求め、Gitの読取りの失敗をblockedにした後のStep 1〜5の再判定

ADR-083のとおり、変更集合を`--no-renames`で求め、`selection`の件数をパスごとに数える。`check`と全体事前検査で、次のGitの読取りが失敗した場合は止める。

- 変更集合、入れ子の判定に使う設定のパスの一覧、リポジトリのルート、作業ツリーの状態の読取り。壊れた`HEAD`の参照も同じく扱う。
- 基準版の仕様文書の一覧。
- 全体事前検査の設定のパスの一覧、submoduleとworktreeの一覧、リビジョンのルートの設定の読取り。リビジョンのルートの設定は、Gitが不在を示した場合だけ「ない」とする。

実装の独立レビューは3回行った。1回目と2回目は条件付きで、失敗を黙って扱う読取りがさらに見つかるたびに、利用者の決定で範囲を広げた。3回目はPASS。

コミット`b1a39d881cd774970983949faaf63ca5751f2e93`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た（369秒）。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 966件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`5756150c6dc99e7511352a086c4ea40b8c6e085f59662e94997b8a7b479e1f0e` |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は、同じコミットで1606件がすべて成功した（3件はスキップ）。

## 2026-11-29: Gitの読取りの既知の問題を解消し、SHA-256のリポジトリに対応した後のStep 1〜5の再判定

ADR-084〜ADR-087のとおり、次を実装した。

- UTF-8でないパスの名前を`SPEC-PATH-INVALID-001`（`CHECK-PATH-NOT-UTF8`）とし、`\xNN`で表す。入れ子の判定の設定の一覧のUTF-8でないパスは、診断せずに除く（ADR-087の決定1）。
- 壊れたリビジョンのルートの設定を`MULTI-REVISION-ROOT-CONFIG-INVALID`とする。
- `context`と`verify`は、Gitの読取りに失敗すると`revision`を`null`にする。
- `doctor`は`check`と同じGitの読取りを確かめ、単一ワークスペースでは`DOCTOR-GIT-READ`（`warning`、`suggestedAction`付き）とする。
  複合ワークスペースでは、全体事前検査の前に確かめ、Git不在と同じ形（`git: blocked`）で止める（ADR-087の決定3）。
- SHA-256のリポジトリの64桁のコミットIDを扱う。

実装の独立レビューは、ADR-084〜086とADR-087のそれぞれで行った。ADR-087の範囲では、1回目は条件付き（指摘N-1: 壊れた`HEAD`の参照で、
複合ワークスペースの`doctor`がADR-083の形になる）で、修正の後の2回目はPASSだった。

- 司令塔の判断: 壊れた`HEAD`のメンバーのディレクトリでの単独の`doctor`は、Gitがルートを返すので複合ワークスペースと判定され、`git: blocked`で止まる。
  Git不在のメンバーは、ルートを発見できず単一ワークスペースとして判定される（複合ワークスペース仕様 §3）。違いは発見の規則から来るもので、ADR-087の決定3の範囲外とした。レビューも、仕様の文面と矛盾しないとした。
- 残る軽微な指摘L-1: ADR-087の決定3と`doctor` §6は「Git不在と同じ形」と「検査項目`catalog`を置かず」を並べて書くが、Git不在でもルートの設定の本文だけで判定できる不適合（ADR-070）と版の非対応では`catalog`を置く。
  実装は「Git不在と同じ形」に従い、これらの場合に`catalog`を置く。文面は次の改訂の機会に補う。
- 残る軽微な指摘L-2: 複合ワークスペースの`doctor`の作業ツリーの状態の読取りの失敗と、ADR-083の一覧の失敗の対照は、単体試験ではmockで確かめている。
  司令塔とレビューが実際のリポジトリ（壊れたindex、HEADのツリーのオブジェクトの欠落）で同じ形を確かめた。実リポジトリの試験は後で加える。

コミット`35c1fb1ff198ffd6356d38f55de7d4e890a1e464`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た（約6分。秒は記録していない）。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 998件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`e5686f2a1faf2e0ccb73ca6d79e9436b773d32fc8e4c469296bae073868e3cfa` |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は、同じコミットで1633件がすべて成功した（3件はスキップ）。適合試験は`PYTHONHASHSEED`を4242と777に変えても998件が成功した。

## 2026-12-05: 横断する参照の向き（ADR-073）を実装した後のStep 1〜5の再判定

ADR-073と、その後続で決めた細部（複合ワークスペース仕様 §4.2）のとおり、次を実装した。

- 関係のエッジの向きを、参照先の不在と型の組の不適合の後に判定し、向きに反するエッジを`skip-edge`として閉包、循環、`crossWorkspaceEdges`、ハッシュ値の材料から除く。
- `tests[].covers`の向きを、不在の後、直接の`refines`の要件の前に判定する（`check`は`continue`、`verify`は`skip-target`）。
- 向きを検査する範囲を型の組と同じにする。`verify`の起点のTASKの`requires`で着き、コンテキストへ含めない文書は、`requires`だけを検査し、ほかのエッジは置換の後継と循環でも辿る。
- 下方向の具体化（`draft`の`advisory`を含む）で、下方向に辿る閉包の文書を向きに反して`refines`する文書と、閉包の文書を向きに反して`supersedes`する起点ワークスペースの文書
  （閉包の外でも、宣言した文書の状態を問わない）に`SPEC-MULTI-DIRECTION-001`を返す。
- `check`の閉包と、文書IDの重複を返す範囲は、向きに反するエッジの先を辿らない。`unresolvedStrongRelations`は向きの違反を数える。

実装の独立レビューは3回行った。1回目と2回目は条件付きだった。指摘は、`verify`のTASK起点の範囲、向きに反するエッジの先の重複、
`check_only`の文書のエッジの置換と循環での扱い、レビュー記録の不足である。修正の後の3回目（HEAD `7ec9a434`）はPASSだった。
レビューで挙がった仕様の解釈は、すべてユーザーが決め、仕様に明記した（`b1583aa1`、`75e80cad`、`9dc3b71a`）。

- 残る情報: 適合試験の4つの分割の予測秒数は、どれも50.0秒で、`test_ci_gate_b`の上限（50秒）に達した。次にfixtureを加えるときは、分割の数を見直す。

コミット`41b602d0c23674781b68bb31a337df8e78bcba96`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た（秒は記録していない）。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 1042件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`502f91b363dbdaba90c242789a99b71c7e76ff0a7ecfe07cb876b0a6ea9d056b` |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は、同じコミットで1691件がすべて成功した（3件はスキップ。`PYTHONHASHSEED`は12345。`7ec9a434`では0でも成功）。

## 2026-12-06: `steps.json`の重複を除き、適合試験のCIを5分割にした後のStep 1〜5の再判定

`steps.json`のStep 4から、Step 3と重なる6件を除いた（適合fixture検証記録の同じ日付の節）。Coreは変えていない。
[ADR-088](../../docs/02.設計書/10_決定記録/ADR-088_適合試験のCIの分割の数を5に改める.md)のとおり、適合試験のCIを5分割にした。
5つの分割の予測秒数は42.3〜42.4秒で、2026-12-05の節に書いた「残る情報」（4分割の予測秒数が上限の50秒に達した）は解消した。
独立レビューは条件付きで、指摘（ADR-088の記載、記録と提案34の更新）を直した後にこの判定を行った。

コミット`d26a6293c95c4b674acaa7aa8cc99f1f3f4a2398`に対して
`uv run tests/bitz-core/certify_gate_b.py --step 5`を実行し、
`gateB: {"step": 5, "result": "Passed"}`、エラー0件を得た（秒は記録していない）。

| 項目 | 結果 |
|---|---|
| 対象 | Step 1〜5の完了fixture 1042件と、`parserChecks` 4件 |
| 参照harness | 2つのクローンで結果が一致した。結果のSHA-256は両方`502f91b363dbdaba90c242789a99b71c7e76ff0a7ecfe07cb876b0a6ea9d056b`（2026-12-05の節と同じ） |
| 実行環境 | CPython 3.13.18、uv 0.11.32（x86_64-unknown-linux-gnu）、git 2.43.0、Linux x86_64 |

Core固有の単体試験は、`d0f0c7ff`（この後はCoreと試験を変えていない）で1691件がすべて成功した（3件はスキップ）。

## 2026-12-18 Core 1.1 書込み操作の追加

`74392b8c52672c0b46297b4b95813b40176aa753` で `uv run tests/bitz-core/certify_gate_b.py --step 5` を実行し、`Passed`、エラー0件を得た。
2026-12-17 の保存結果と、2026-12-18 の独立検分で同じコミットから再実行した結果は、判定と比較用ハッシュ値が一致した。

| 項目 | 結果 |
|---|---|
| 既存の適合試験 | 両クローンで Step 1〜5 の1,042件と構文解析器の4件が合格 |
| 参照 harness | 両クローンで比較用の SHA-256 が `2a7abbd39f0c7f068db8271724d55f33fdb604927352d7b8275557f75fc7efbf` に一致 |
| [書込み操作](../../fixtures/core/write/README.md) | クローンごとに `uv sync --locked` で導入した CLI を検査。両方で21件合格、失敗0件、終了0 |
| Core の単体試験 | `PYTHONHASHSEED=243` で1,753件が合格 |
| 実行環境 | CPython 3.12.3、uv 0.11.28、Git 2.43.0、Linux x86_64 |

ローカルの Step 5 は既存の適合試験と書込み試験の両方を要求する。
GitHub Actions は `unit` ジョブで書込み21件を別に検査し、従来の分割集約は既存の対象を維持する。
この記録はローカルでの検証に限る。

一時 Git リポジトリでも、初回コミット前の明示基準版、承認された契約の差戻し、保存前の影響警告、
探索失敗、シンボリックリンク、CRLF の保持、初期化失敗後の再試行を確認した。
排他に参加しない外部編集が最終確認後に介入した場合の保存は保証しない。

`main` の資料を取り込んだ `04632707` では、対象コミットから実装・試験コードを変更していない。
統合後の作業ブランチで書込み21件と関連単体試験50件を再実行し、全件合格した。
提案42 §2.3 の追加候補6件は、この認定の対象外である。

## 2026-12-18 Core 1.1 verify の補助操作

`50f60d151da2510094e6c5a659e46b2b3f68bd5b` で `uv run tests/bitz-core/certify_gate_b.py --step 5` を実行した。
独立検分でも同じコミットを再実行し、両方とも `Passed`、エラー0件で比較用ハッシュ値が一致した。

| 項目 | 結果 |
|---|---|
| 参照 harness | 両クローンの比較用 SHA-256 が `2a7abbd39f0c7f068db8271724d55f33fdb604927352d7b8275557f75fc7efbf` で一致。書込み操作の認定時と同値 |
| 追加 CLI 試験 | 各クローンで書込み21件と [補助操作関連24件](../../fixtures/core/verify_aux/vectors.json) が全件合格、終了0 |
| 別途実行した単体試験 | Core は `PYTHONHASHSEED=337` で1,766件、SDD は307件合格 |
| 実行環境 | CPython 3.12.3、uv 0.11.28、Git 2.43.0、Linux x86_64 |

一時 Git リポジトリで `REQ-021:AC-01` に `arch`（失敗）と `unit`（成功）を割り当てた。
`verify REQ-021` は両方を起動して終了1、`--command unit` は `unit` だけを起動して終了5、
`--dry-run --command unit` は起動0件で終了5だった。名前の重複とハッシュシード（77・623）を変えても事前表示の JSON は一致した。
有効名、未割当て名、未定義名を同時に指定すると2種類の診断が残り、起動0件で終了2だった。

別の入力で `arch` の実行ファイルだけを存在しない `./absent` にした。
通常実行、`--dry-run`、`--command unit`、`--command arch` はすべて `SPEC-VERIFY-BLOCKED-001`、終了2で、
起動数は順に1、0、1、0だった。いずれも `bindingRefs` に `root::unit` が残る。
この既存の仕様との差は [提案42 §1.2](../../docs/04.提案資料/42_Core-1.1開発計画と進捗.md) に記録した。

この認定はローカルの Step 5 を対象とする。GitHub Actions や公開用 Gate C の判定は含まない。

## 2026-12-18 一部遮断時の参照と状態集約（ADR-102）

`8c2431140b3b8c9dbf2b3883fbf866a55e92d49f` で `uv run tests/bitz-core/certify_gate_b.py --step 5` を実行した。
独立検分でも同じコミットで再実行し、ともに `Passed`、エラー0件。比較用 SHA-256 は両クローンで
`2a7abbd39f0c7f068db8271724d55f33fdb604927352d7b8275557f75fc7efbf` と一致した。

各クローンで書込み21件と [verify 関連40件](../../fixtures/core/verify_aux/vectors.json) が終了0で通過した。
追加16件では起動前に遮断した割当ての参照だけが外れ、残りが成功なら終了2、失敗なら終了1、
シグナルによる障害なら終了3となった。全遮断では参照が空になる。事前表示や名前による除外だけでは参照は消えない。
共有時の起動回数と所有者側の診断数も照合した。従来の実装で通過し、前節の仕様との差は詳細設計の改訂で解消した。

環境は CPython 3.12.3、Git 2.43.0、uv 0.11.28、Linux x86_64。ローカルの認定であり GitHub Actions と Gate C は含めない。

## 2026-12-19 拡張用ディレクトリの予約と文書索引（ADR-103・104）

[Gate A](../../fixtures/core/conformance/適合fixture検証記録.md) 認定後、`11a446d4cd9118d3ce7bdefc9c613e816d7c7685` の
クリーンな作業ツリーで `uv run tests/bitz-core/certify_gate_b.py --step 5` を実行した。
独立検分でも同じコミットで再実行した。いずれも `Passed`、終了0、エラー0件。
各2クローンの適合レポートの SHA-256 は `2a7abbd39f0c7f068db8271724d55f33fdb604927352d7b8275557f75fc7efbf` で一致した。
各クローンで書込み21件、`verify` の補助操作40件、[索引47件](../../fixtures/core/index/vectors.json) が通過した。

初回の適合試験では検出できなかった、途中の文書消失と YAML の変換例外を独立検分で確認し、回帰試験を追加した。
文書集合が途中で変わる試験と、初回・カタログ作成時・最終確認の各段階で親をリンクに差し替えた試験では終了3、
サロゲートや変換できない整数を含む文書は終了1で、いずれも一覧と件数は `null` となった。
`PYTHONHASHSEED=123 uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/bitz-core/test_*.py` で1799件合格。

環境は CPython 3.12.3、Git 2.43.0、uv 0.11.28、Linux x86_64。ローカルの認定であり GitHub Actions と Gate C は含めない。

## 2026-12-19 Core 1.1.0 の版更新と追加3群の共通化（ADR-105）

[Gate A](../../fixtures/core/conformance/適合fixture検証記録.md) の再認定後、`afdad25b4f6a05c446705a1b4e9ae2ae5e4200a7` の
クリーンな作業ツリーで `uv run tests/bitz-core/certify_gate_b.py --step 5` を実行した。
独立検分でも同じコミットで実行し、いずれも `Passed`、終了0、エラー0件。
各2クローンで適合試験1,042件と書込み21件、検証補助40件、予約・索引47件が通過した。
適合レポートの SHA-256 は `2a7abbd39f0c7f068db8271724d55f33fdb604927352d7b8275557f75fc7efbf` で一致した。
環境は Linux x86_64、CPython 3.12.3、Git 2.43.0、uv 0.11.28。

追加3群は [Gate B・C の共通処理](cli_suites.py) で実行し、試験定義から件数を求めた。
`PYTHONHASHSEED=306 uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/bitz-core/test_*gate*.py` は48件合格。
基準環境での事前確認は[提案42 §3.3](../../docs/04.提案資料/42_Core-1.1開発計画と進捗.md)に記載した。公開判定は未実施。
