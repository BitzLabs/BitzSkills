---
id: NOTE-004
title: "適合 fixture と harness の ADR 8件の仕分け"
status: open
kind: investigation
question: "適合 fixture と harness を決めた ADR 8件の守る内容は、仕様か運用の規則にあるか"
relations:
  analyzes: [ADR-046, ADR-048, ADR-050, ADR-051, ADR-080, ADR-085, ADR-094, ADR-099]
  related: [REQ-040, TASK-116, NOTE-001]
---

# NOTE-004 適合 fixture と harness の ADR 8件の仕分け

## 問いと背景

PLAN-031 の P2 のうち、分野 C の適合 fixture と harness の8件を、NOTE-001 の「方法の直し」に従って仕分けた（TASK-116）。
対象は `main` のコミット `d73741d50` の内容で、本書のパスと行の番号はすべてこのコミットのものである。

- 後の ADR が改めた項目は、改めた後の内容で見た。改めた ADR が触れない残りは、元の ADR の側で見た。
- 改めた ADR は本文から探した。見つけたのは次のもの: ADR-046 は ADR-053、ADR-048 は ADR-076、ADR-080、ADR-084、ADR-085、ADR-094、ADR-050 は ADR-113 と ADR-099（2の置き場）、ADR-080 は ADR-084、ADR-085 は ADR-086（明確化）、ADR-094 は ADR-099。ADR-051 を改めたものは見つからなかった。ADR-062 は ADR-051 の当てはめで、改訂ではない。
- ADR-053、ADR-076、ADR-084、ADR-086、ADR-113 自身の仕分けは、本書では行っていない。
- ADR-099 が改めた ADR-049 の5と6、ADR-091 の4は、ADR-099 の1〜3で見た。
- 各 ADR の `Decision` の冒頭にある `[DECISION]` と `[RATIONALE]` の要約、変えない決定を並べた前置きは、項目に数えない。
- `docs/表記規則.md` は、AGENTS.md と TECH-010 §1.1 が従う先として示すので、運用の規則に含めた。性能 fixture の README は、TECH-003 §4 と TECH-010 §8 が正とするので、根拠に含めた。

## 検討の内容

### 結果

| ADR | 項目 | 反映済み | 記録だけ | 経緯だけ |
|---|---|---|---|---|
| ADR-046 | 5 | 4 | 1 | 0 |
| ADR-048 | 5 | 5 | 0 | 0 |
| ADR-050 | 5 | 1 | 4 | 0 |
| ADR-051 | 5 | 4 | 1 | 0 |
| ADR-080 | 4 | 2 | 2 | 0 |
| ADR-085 | 3 | 3 | 0 | 0 |
| ADR-094 | 6 | 2 | 4 | 0 |
| ADR-099 | 3 | 1 | 2 | 0 |
| 合計 | 36 | 22 | 14 | 0 |

「記録だけ」の14項目のうち、全部がないのは ADR-050 の5だけで、残る13項目は一部がない。

### 項目ごとの根拠

食い違いの番号は、下の「見つけた食い違い」の番号である。根拠の行は、特に書かなければ示したファイルの行である。

| ADR | 項目 | 区分 | 根拠の場所 | 足りない範囲と今ある場所 | 行き先の案 | 食い違い |
|---|---|---|---|---|---|---|
| ADR-046 | 1 検査対象の受取り | 反映済み | TECH-010 §3.5: ソースか wheel を引数で受け、マニフェストに書かない（372行）。マイナー版ごとに `uv` で、リポジトリと `HOME` の外に作り、候補とロック済みの依存だけを入れる。準備の前に作り、副作用の比較に含めない（373〜374行）。シェルなしで `bitz` を起動する（§3、246行） | — | — | 12 |
| ADR-046 | 2 Python の版（ADR-053 が下限の値を改めた） | 記録だけ | TECH-010 §3（222行）、§3.5（376〜377行）: 任意の `python`、ない版はエラーにしてスキップしない、省略時は基準環境。TECH-011 の `SINGLE-127-19`: 3.12 で `doctor` | 一部。Gate C で全 matrix を下限と基準の2つの環境で通すことと、その例外として、`python` を指定した fixture は指定した版だけで判定すること。どちらも提案12 §9.1 にだけある。TECH-010 §1.6 は「従来の試験」とだけ書く。ADR-053 の2と同じ不足 | 公開の手順 | 2 |
| ADR-046 | 3 Git の版の差替え | 反映済み | 任意の `gitVersion` は TECH-010 §3（223行）。シムの置き場、`PATH` の先頭、`--version` だけの応答、ほかは実際の Git へ渡すこと、準備で使わないこと、`env.PATH` と同時に指定しないことは §3.5（379〜383行）。Core の版の解析、数値の比較、失敗と解析不能を Git 不在とすることは TECH-013 §4（42〜45行） | — | — | なし |
| ADR-046 | 4 JSON 互換のランナー | 反映済み | TECH-010 §3: `python -m bitz.compat`、シェルなし（247〜248行）、出力と終了コード、ほかの終了はエラー（250〜252行）、`result-shape` の判定（256行、266〜272行）、`migration` を `MULTI-024` で固定すること（257行） | — | — | 1 |
| ADR-046 | 5 パッケージのランナー（ADR-053 が版を改めた） | 反映済み | TECH-010 §3: harness の参照実装が行い、Core を起動せず、ソース、成果物、導入のメタデータを見る（248〜249行）。出力と終了コード（250〜252行）。`metadata` と `dependencies` の中身（258〜259行） | — | — | 14 |
| ADR-048 | 1 生成入力 | 反映済み | TECH-010 §3.4: `repo/` の代わり、2つの必須のキー、準備の前の決定論的な生成、不一致はエラー（347〜350行）。`resultDigest` と `stateDigest`、生成物を管理しないこと、レビューの対象（356〜358行）。越える1つの次元とベースラインだけ、生成器は harness 側（360〜361行）。`repo/` との排他は §3（214行） | — | — | 3 |
| ADR-048 | 2 木構造のハッシュ値 | 反映済み | 計算の定義と、書かずに流せること、実体化を求めないことは TECH-010 §3.4（352〜354行）。性能 fixture と同じ定義であることは、性能 fixture の README §2 と読み比べた | — | — | なし |
| ADR-048 | 3 段階的な検証（ADR-076 が、Gate A に記録を求める点を改めた） | 反映済み | 縮小した規模で決定論と計数を見ること、実寸は `validate_scale.py` で行うことは TECH-010 §3.4（361〜363行）。結果を記録に残すこと、Gate A に求めないことは同 366〜368行 | — | — | 4 |
| ADR-048 | 4 `submodule` と `worktree`（ADR-080 などが操作と入力を加えた） | 反映済み | TECH-010 §3.2 の表: 必須の `path` と `source`、事前条件、結果（315〜316行）。`source` は `changes/` のディレクトリ（324行）。固定した値で2回とも同じ結果（325〜326行）。固定値は §3.1（291〜293行） | — | — | なし |
| ADR-048 | 5 スナップショットの範囲（ADR-094 が `stateDigest` の対象を広げた） | 反映済み | TECH-010 §5: 入れ子を含む `.git` と別ワークツリーの `.git` ファイルの除外、作業ツリーと状態とインデックスで見ること（445〜446行）。正規 JSON の SHA-256 で固定し、前後が同じであること（442〜443行）。生成したものを一覧で管理しないことは §3.4（356〜358行） | — | — | 8 |
| ADR-050 | 1 正本の配置（ADR-113 が改めた） | 反映済み | AGENTS.md の「構成」（`schemas/core/`、4件の正本）。結果のスキーマは TECH-007 §1（18行）、フロントマターは TECH-018 §2 と TECH-010 §2（159行）、索引は TECH-028、補助操作は TECH-027 | — | — | 5 |
| ADR-050 | 2 fixture 形式のスキーマ（置き場は ADR-099 が改めた） | 記録だけ | `manifest.schema.json` は TECH-010 §2（150行、158行） | 一部。`side-effects.schema.json` の置き場と役割。実物が `fixtures/core/conformance/` にあるだけ | TECH-010 §2 | なし |
| ADR-050 | 3 参照の向き（ADR-113 が改めた） | 記録だけ | fixture が写しを持たないことは TECH-010 §2（159〜160行） | 一部。`tests/` と `evals/` も写しを持たず直接読むこと、Gate A と B の基準をこの正本だけとすること。`fixtures/` の道具は実装がそうなっている（`conformance/schemas.py`） | TECH-010 §2、AGENTS.md | 5 |
| ADR-050 | 4 Core での扱い | 記録だけ | フロントマターについて、同じ判定をすること、実行時にスキーマを読まなくてよいことは TECH-018 §2 | 一部。公開結果のスキーマについての同じ扱いと、JSON Schema の検証プログラムを求めないこと。依存を YAML の1つに限ること（TECH-013 §2）から読めるが、文はない | TECH-007 §1、TECH-018 §2 | なし |
| ADR-050 | 5 Core への同梱 | 記録だけ | — | 全部。同梱するなら写しとし、正本とのバイトの一致を `fixtures/` か `tests/` で検査し、写しを正本にしないこと。どこにもない（今は同梱していない） | TECH-013 §2 か TECH-002 §7 | なし |
| ADR-051 | 1 変更の種類 | 反映済み | TECH-010 §1.1 の表（30〜39行） | — | — | なし |
| ADR-051 | 2 根拠 | 反映済み | TECH-010 §1.1: 規範文に合わせ、直すなら先に規範文を変え、決定に関われば ADR を起こす（37〜38行）。Core の出力を根拠にしない（45〜46行） | — | — | 11 |
| ADR-051 | 3 承認 | 反映済み | 訂正と、削除・緩和の承認は TECH-010 §1.1 の表（37〜38行）。追加と非意味的な変更の条件に承認がないことは同 36行、39行。通常のレビューは AGENTS.md の「レビューの実施」 | — | — | なし |
| ADR-051 | 4 緩和の定義 | 反映済み | TECH-010 §1.1（46〜50行）の3つ | — | — | なし |
| ADR-051 | 5 共通の手順 | 記録だけ | TECH-010 §1.1 の1〜5（54〜59行）: 記録、コミットを分けること、Gate A の再認定、Gate B の判定のし直し | 一部。再認定が通過するまで Gate A を `Blocked` とすること。提案12 §1.1 にだけある | TECH-010 §1.1 | 6 |
| ADR-080 | 1 加える準備の処理（ADR-084 が入力を加えた） | 記録だけ | TECH-010 §3.2 の表（317〜321行）に5つの操作の条件と結果。衝突、親の順序、空のコミット、オブジェクトを消さないことを含む。固定した値で2回とも同じことは 325〜327行。衝突の後の進め方は 329行 | 一部。同じ名前の枝がある `branch`、`HEAD` と違う状態の `checkout`、解決できないリビジョンの `shallow` を、準備の誤りとすること。表には事前条件だけがあり、満たさない時の扱いがない。参照 harness の実装だけにある | TECH-010 §3.2 | なし（下の「迷った項目」に補足） |
| ADR-080 | 2 マージの途中 | 記録だけ | TECH-010 §3.2: 途中の定義と、最後に途中なら準備の誤り（328行）。4つの操作を使えないことは表の事前条件（318〜321行） | 一部。途中に4つの操作を使った時に、準備の誤りとすること。参照 harness と監査の実装だけにある | TECH-010 §3.2 | なし |
| ADR-080 | 3 起動の `--base` | 反映済み | TECH-010 §3.1（297行） | — | — | なし |
| ADR-080 | 4 扱わないもの | 反映済み | TECH-010 §3.2（332行）: 欠けたオブジェクトを作らず、Core の単体試験で確かめる | — | — | なし |
| ADR-085 | 1 名前をバイト列で指定する | 反映済み | TECH-010 §3.1 の1.5（285行）: 小文字の16進、`2f` を区切りとして含むこと、`to` との排他、Linux 専用 | — | — | なし |
| ADR-085 | 2 コミット ID の桁数 | 反映済み | TECH-010 §4（391〜392行）: 形式ごとの40桁と64桁、小文字の16進だけの検査、同じ桁数の `0` | — | — | なし |
| ADR-085 | 3 壊れた設定の診断の形 | 反映済み | TECH-021 §2（103行）: `kind`、`workspaceId`、`path`、`key` を置かないこと | — | — | なし |
| ADR-094 | 1 データ駆動の監査 | 記録だけ | 監査の対象と2回の準備は `fixtures/core/conformance/README.md` §1。道具の役割は同 §2。2回の準備の決定性の一部は TECH-010 §3.2、§4 | 一部。データを唯一の正本とし、同じ入力と期待値を Python に書かないこと（`bitz-sdd` の側だけは `plugins/bitz-sdd/spec/03_fixtureの形式.md` §1 にある）。`cli-output.json` と要約行の照合。`context.canonical.json` の25件のうち17件を2系統、8件を1系統で確かめる分け方と、維持する検証の範囲。監査の実装だけにある | TECH-010、`fixtures/core/conformance/README.md` | 7 |
| ADR-094 | 2 全文の SHA-256 の廃止 | 記録だけ | 条件との1対1と根拠文書の実在は `agents/verification.md`（64〜65行）。条件を変えない変更でハッシュの更新を求めないことは表記規則 §8 の3 | 一部。`targets/cases.json` の `contractSha256` を使わないこと、群の `sources` の参照の整合、未解決の論点が0件で `reviewStatus` が `Passed` であることを通過の条件とすること。監査の実装だけにある | `agents/verification.md`、`fixtures/core/conformance/README.md`、`fixtures/core/conformance/targets/README.md` | 7、13 |
| ADR-094 | 3 監査と単体試験の分離、Gate A（置き場は ADR-099 が改めた） | 記録だけ | 監査と単体試験の別のコマンド、`unittest discover`、終了コード0、`pending: []` は `fixtures/core/README.md` §2。PEP 723 は同 5行。clean tree、独立の2クローン、レポートの完全一致、両方での単体試験の通過、`Allowed` は同 §3 | 一部。単体試験の入口が、PEP 723 で宣言する依存の版を固定すること。README はメタデータがあることだけを書く。道具の先頭の指定だけにある | `fixtures/core/README.md` | なし |
| ADR-094 | 4 偽 Core の廃止と自己試験 | 記録だけ | 参照 harness とランナーの単体試験があることは `fixtures/core/README.md` §1、Gate A で毎回実行することは同 §3、CI で実行することは `agents/verification.md`（41行） | 一部。自己試験が、正常な通過、出力の1箇所の改変の検出、正規化、副作用の判定を確かめること。`fixtures/core/tests/test_runner.py` にだけある。偽 Core の廃止は済んだ作業 | `fixtures/core/README.md` | なし |
| ADR-094 | 5 出力文言の変更の手順 | 反映済み | 表記規則 §8 の8: 4つを同じ PR で直すこと、別のコミット、§3.5、管理者の承認、レビュー記録、Gate A と B。TECH-010 §1.1（41〜43行、54〜59行） | — | — | なし |
| ADR-094 | 6 `stateDigest` の統一と性能の回帰比較 | 反映済み | 全 fixture の `stateDigest`、`read-only` の一致、`explicit-report` の既存パスの不変は TECH-010 §5（442〜443行）。`regression` による比較と不合格は性能 fixture の README §3、ベースラインの監査は同 §4。監査の範囲に `comparison/` を含むことは `fixtures/core/README.md` §2。依存の向きは ADR-049 の6の側で見た（NOTE-001）。`gate_c.py` の出力契約の互換は、性能の道具を作り直す1回の作業の条件なので、守る内容に数えない | — | — | 8 |
| ADR-099 | 1 系統別の構成 | 記録だけ | 全系統を `fixtures/` に集めることと3つの系統は `fixtures/README.md` §1、AGENTS.md の「構成」。Core の道具は `fixtures/core/README.md` §1、§2。`bitz-sdd` は `plugins/bitz-sdd/spec/03_fixtureの形式.md` §1 | 一部。`fixtures/core/environment/` の置き場と役割。実物と、それを読む試験（`tests/bitz-core/test_discovery_io.py`）だけにある | `fixtures/core/README.md` | 10 |
| ADR-099 | 2 共通の確認入口 | 反映済み | 2つの入口、対象、`--target`、実装を実行しないことは `fixtures/README.md` §2 と `agents/verification.md`（8〜9行）。quality が静的な監査であることは `fixtures/README.md` §3。Gate A の2クローンと2つのコマンドは `fixtures/core/README.md` §3 | — | — | なし |
| ADR-099 | 3 参照の向き | 記録だけ | 実装をインポートしないことは `fixtures/README.md`（4行）。`bitz-sdd` のスキーマだけを参照することと、CLI の引数は `plugins/bitz-sdd/spec/03_fixtureの形式.md` §1、§3 | 一部。`fixtures/` が `tests/` を参照しないこと。quality の監査が評価のケースとプロトコルを読み、参照先の実在と、リンクと `.git` がないことを見ること。`preflight.py` が `fixtures/...` を `fixtures/quality/` と読み替え、承認済みのハッシュを変えないこと。後の2つは実装だけにある | TECH-010、評価の README | 9 |

### 見つけた食い違い

どちらが正しいかは決めていない。

1. **仕様と実装（結果の外形の判定）**: TECH-010 §3（271〜272行）は、`workspace` と、`multiWorkspace` または `workspaces` を同時に持つ JSON を `rejected` とする。§3（268行）と TECH-007 §2 も、単独の形は両方を持たないとする。
   実装（`plugins/bitz-core/src/bitz/compat.py` の `_result_shape_outcome`）は、`multiWorkspace` と `workspaces` の片方だけなら受理する。`{"workspace":{},"multiWorkspace":{}}` と `{"workspace":{},"workspaces":[]}` を渡すと、どちらも `accepted`、終了コード0だった。3つとも持てば `rejected` だった。`MULTI-023-03` は3つとも持つ形だけを固定する。
2. **ADR と仕様と道具（Gate C の全 matrix）**: ADR-046 の2と ADR-053 の2は、全 matrix を2つの環境で通すとする。TECH-010 §3.4（366〜367行）は、実寸の上限の fixture を手動の検証とし、最終の集約の前に1回実行するとする。
   Gate C の道具は、各環境で `run_conformance.py --step 5` を実行し、これは実寸の28件を含まない。ADR-076 は、ADR-048 と ADR-056 を改めると書くが、ADR-046 と ADR-053 には触れない。
3. **ADR、仕様と fixture（越える次元の数）**: ADR-048 の1と TECH-010 §3.4（360行）は、データセットが上限を越える次元を1つだけとする。`MULTI-041-01` は、`verifyBindingCount` と `commandDefinitionCount` の両方を10,001件にして越える（TECH-011 の1104行）。`MULTI-021-08` のデータセットも、両方を10,001件にする。TECH-011 の1008行は `verifyBindingCount` だけを書く。
   生成 fixture の28件のうち、`dataset.json` に `companionDimensions` を持つのは、この2件である。
4. **運用の規則どうしと道具（実寸の実行コマンド）**: `agents/verification.md`（74行）のコマンドには `--step` がない。`agents/release.md`（28行）と `fixtures/core/conformance/README.md` §1 には `--step 5` がある。
   `--step` なしで実行すると、`one of the arguments --step --fixture is required` と出て終了コード2になった。
5. **仕様の表示と実際の置き場（契約のスキーマ）**: TECH-010 §2（159行）は、置き場を `docs/03.詳細設計/schemas/` と書き、リンクの先だけが `schemas/core/` である。前者のディレクトリはない。ADR-113 と AGENTS.md は `schemas/core/` とする。
   `approved` の REQ-015 の AC-01 と REQ-019 の AC-02 も、前のディレクトリを書く。実際の `.spec/extensions/bitz-doc.yaml` は `schemas/core/` の4件を指す。
   `fixtures/README.md`、`fixtures/core/README.md`、`fixtures/core/conformance/README.md`、表記規則のリンクにも、今はない `docs/02.設計書/` と `docs/03.詳細設計/` を指すものがある。
6. **ADR と仕様（変更の記録の対象）**: ADR-051 の5は、4種類に共通の手順として、根拠と内容をレビュー記録に残すとする。TECH-010 §1.1 の1（54行）は、追加、訂正、削除・緩和だけに求め、非意味的な変更に求めない。
7. **ADR、仕様、規則と実物（診断の網羅の対象）**: ADR-094 の2は診断レジストリを `docs/03.詳細設計/00_共通契約/05_診断レジストリ.md`、根拠文書を17件とし、同1は条件を133とする。今の監査は `.spec/technical/TECH-012.md` を読み、根拠文書は18件、条件は139件である。
   TECH-010 §1.1 の4（58行）、表記規則 §8 の3と4、`fixtures/core/conformance/README.md`（70行）は、古いファイル名 `05_診断レジストリ.md` のままである。`agents/verification.md`（64行）は TECH-012 とする。
8. **ADR、仕様と道具（副作用の期待値の形）**: ADR-094 の6と TECH-010 §5（442行）は、全 fixture を `stateDigest` に統一する。今の1,070件はすべてこの形である。`side-effects.schema.json`、`audit.py`、`runner.py` は、前の `before` と `after` の形も受け入れる。
9. **ADR と道具（Core の場所の受取り）**: ADR-099 の3は、対象のコマンドを引数で受け取るとする。`plugins/bitz-sdd/spec/03_fixtureの形式.md` §3 と `run_fixtures.py` は、引数がない時の既定値を持つ。性能の測定の道具は Core の場所を定数で持つ。NOTE-001 の問題6と同じで、利用者が扱いを決めている。
10. **README と実物（Core の fixture の構成）**: `fixtures/core/README.md` §1 の表には、実在する `environment/`、`index/`、`verify_aux/` がない。後の2つは TECH-010 §1.3、§1.5 にある。ADR-099 の1の木構造には `environment/` があり、後から加わった `write/`、`index/`、`verify_aux/` はない。
11. **ADR と運用の規則（期待値の根拠）**: ADR-051 の2と TECH-010 §1.1 は、根拠を規範文とする。`agents/fixture-author.md`（6行）は「仕様だけ」とした上で、根拠に `.spec/decisions/` を挙げ、REQ の置き場を挙げていない。`fixtures/core/README.md`（55行）は「仕様文書（`docs/`）だけ」とするが、`docs/` には生成した文書と提案資料があり、ADR も含む。REQ-040 の区分では、ADR は記録で、REQ は仕様である。
12. **仕様と harness（環境を作る時）**: TECH-010 §3.5（374行）は、環境を準備手順より前に作るとする。`fixtures/core/conformance/runner.py` の `run_fixture` は、準備と実行前の観測の後に環境を求め、その版を最初に使う時に作る。
    偽の環境を渡して `SINGLE-042` を実行すると、環境を求めた時に、準備したリポジトリの `.spec` と `.git` がすでにあった。ADR-046 の1は「起動の前」とだけ決めるので、harness は ADR とは合う。
13. **ADR、道具と運用の規則（根拠契約のハッシュ値）**: ADR-094 の2は、`targets/cases.json` の `contractSha256` による固定を廃止した。`cases.json` にその値はなく、スキーマは未知のキーを拒む。
    `fixtures/core/conformance/targets/README.md`（9行、37行）は、今も、根拠契約のハッシュ値を固定し、検査するとする。
14. **ADR、仕様と道具（`requires-python` の判定）**: ADR-046 の5（ADR-053 の改訂の後）と TECH-010 §3（258行）は、3.12以上を許すこととする。`package_check.py` は、3.12 を許すかだけを見る。
    `==3.12.*` と `<3.13,>=3.12` を渡すと、どちらも許すと判定した。3.13 を拒む配布物も、この判定では合格する。

### 改訂の記録の漏れ

- ADR-094 の `Notes` と `Revision History` に ADR-099 がない（NOTE-001 の問題5と同じ）。
- ADR-099 は、ADR-050 の2が決めた fixture 形式のスキーマの置き場も変えた。ADR-050 の `Notes` と `Revision History` に ADR-099 がなく、ADR-099 も ADR-050 を改めるとは書いていない（ADR-113 が触れている）。
- ADR-086 の4は ADR-085 の明確化と書くが、ADR-085 の `Notes` と `Revision History` に ADR-086 がない。

### 仕様の中の委ねる文

調べる中で見つけたもので、全件の一覧ではない。運用の規則の文も含む。

| 場所 | 委ねる先 | 読まないと分からないこと |
|---|---|---|
| TECH-010 §1.6（122〜123行） | ADR-105 | 3群の条件は同じ節にあるが、「従来の試験」が何かの説明がない。中身は提案12 §9.1 にある |
| `agents/release.md`（20〜23行） | 提案12 §9.1、ADR-090 | Gate C の合格の条件 |
| `fixtures/core/conformance/README.md`（48行） | ADR-056、ADR-069、ADR-088 | CI の分割と集約の条件の細部 |
| `fixtures/core/conformance/README.md` §2（`steps.json` と実装計画の整合） | 提案12 | Step ごとの完了の fixture の正本。提案12 §1.1 は、Gate の条件の正本も自分とする |
| 用語集 `09-conformance.yaml` の「認定」「Gate A、Gate B、Gate C」「Step」 | 提案12 §1、§1.1（「計画」と書く） | 定義元。定義の文は用語集にある |
| `fixtures/core/README.md`（58行） | 提案39 | 「詳細な仕様」が何を指すか |
| `plugins/bitz-sdd/spec/03_fixtureの形式.md`（22行） | ADR-094 | 「再編と同じ形」。守る内容（データだけを足す）は同じ文にある |

### 食い違いの扱い（2026-12-28、利用者の決定）

利用者は種類ごとの方針を決めた。番号の振り分けは、方針に合わせて司令塔が行った。直すのは、表に書いた作業か、MS-004 の2番目か3番目の計画で行う。直すまでは REQ-040 の AC-14 による。利用者がまだ決めていないもので、運用の規則が ADR と違う場合は、守りの厳しい方に従う。`accepted` の ADR の決定を改めるか例外を設けるものは、直す変更と同じ時に新しい ADR に書く。

| 方針 | 番号 |
|---|---|
| 仕様に合わせて、道具と実装を直す。どれもほかの作業と分ける。1は Core の実装の手順で、8、12、14は適合 fixture の基盤の変更として、TECH-010 §1.1 の手順と Gate の再認定で行う | 1、8、12、14 |
| 今の実際に合わせて、古い置き場、動かないコマンド、廃止した規則の記述を直す | 4、5、7、10、13、11 のうち `fixtures/core/README.md` の古い置き場 |
| NOTE-001 の問題6の決定による | 9 |
| 直す時に、1件ずつ利用者に聞く | 2、3、6、11 の残り（期待値の根拠に ADR を含めるか） |
| 改訂の記録を書き足さない（NOTE-001 の問題5と同じ） | 「改訂の記録の漏れ」の3件 |

## 推奨と未解決の点

### 推奨

- 先に直すのは食い違いの1、4、13、14。1は、仕様が拒む形を Core が受け入れる。4は、書かれたコマンドが動かない。13は、廃止した規則が残っている。14は、条件を満たさない配布物が合格する。扱いは、上の「食い違いの扱い」のとおり利用者が決めた。
- Gate C の合格の条件と、再認定までの Gate A の扱いは、提案12 にだけある。公開の手順と TECH-010 へ移すまで、提案12 を外さない。
- 監査が確かめる範囲（ADR-094 の1、2、4）は、件数を写さず、何を確かめるかで書く。件数は今も増えている（食い違いの7）。

### 判断に迷った項目

- ADR-046 の4: `migration` のケース名（`to-multi-workspace`、`rollback`）は、仕様に書かれておらず、fixture のマニフェストと実装にだけある。ADR も名前を決めず、`MULTI-024` で固定するとだけ決めたので、「反映済み」とした。
- ADR-050 の4: 足りないのは「求めない」という許しの文だけで、守る内容といえるかに迷った。公開結果のスキーマの扱いもないので、「記録だけ」とした。
- ADR-051 の3: 通常のレビューでよいことは、TECH-010 §1.1 の表に承認の条件がないことと、AGENTS.md の全般の規則を合わせて読んだ。1か所には書かれていない。
- ADR-080 の1と2: はじめは、事前条件に反したら準備の誤りになることを、TECH-010 §3.2 の「事前条件」の列の意味と読んだ。列の意味を定めた文はなく、同じ節はほかの準備の誤りをそのつど書いているので、「記録だけ」に改めた。
  TECH-010 §3.2 は、未追跡のファイルがある時の `checkout` と、取り込み済みの枝の `merge` も認めず、ADR の本文より厳しい。ADR-080 の `Notes` が、TECH で明確にしたと書いているので、食い違いに数えない。
- ADR-094 の5: 根拠の中心が表記規則である。表記規則を運用の規則とみなさなければ、同じ PR で4つを直すことが足りなくなる。
- ADR-099 の1: 足りないのは1つのディレクトリの説明だけである。

### 確かめていないこと

- Gate A、Gate B、Gate C、適合試験の全件、性能の測定は実行していない。食い違いの2は、道具のソースと TECH を読んだ結果である。
- ADR-094 の1が挙げた独立の計算の件数のうち、数えたのは、fixture の全件（1,070）、`context.canonical.json`（25）、`parser-ir.json`（4）、生成 fixture（28）、target vector（25）、`digest_reference` のケース（15）である。
- 提案27 と提案39 の決定は、項目ごとに照合していない。8件の `Decision` に、提案を丸ごと採用する項目はなかった。

## 出典

- 対象の8件の ADR の全文。改めた側として、ADR-053、ADR-076、ADR-084、ADR-086、ADR-113 の `Decision`。ほかに ADR-052、ADR-056、ADR-062、ADR-077
- 表に示した仕様と運用の規則、`fixtures/core/` の監査、harness、ランナー、Gate A の道具、`tests/bitz-core/certify_gate_c.py`、`plugins/bitz-core/src/bitz/compat.py`（コミット `d73741d50`）
- 提案12 §1.1、§9.1
- 食い違いの1は `python -m bitz.compat consumer result-shape`、4は `uv run fixtures/core/run_conformance.py --core plugins/bitz-core --suite scale` を実行した結果。12と14は、`run_fixture` と `requires_python_allows` を呼んだ結果
