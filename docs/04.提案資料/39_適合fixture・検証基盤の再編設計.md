# 適合fixture・検証基盤の再編設計

> **更新区分**　継続更新
>
> **位置づけ**　適合fixture監査基盤（`fixtures/`）の汎用データ駆動化、仕様文書全文SHA-256固定の構造化照合への簡素化、`side-effects.json`軽量化、性能回帰比較の実装、およびドキュメント・試験体系の一括整理設計案
>
> **判断理由**　**`Accepted`**（2026-12-09 に §7 の全 6 項目を利用者が承認［`side-effects.json` 案 1・レビュー記録 案 A を採択］し、[ADR-094](../02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md) を `accepted` とした。PR 1〜5 を順次実施中）
>
> **参照先**　[決定記録](../02.設計書/10_決定記録/README.md)、[提案34](34_Coreと評価処理の現状整理と今後の方向性.md)、[提案38](38_評価基盤の再編設計.md)
>
> **更新・再確認条件**　ADR-094 が裁定されたとき、各段階の PR が完了したとき
>
> **確認日**　2026-12-09

- 状態: `Accepted`（2026-12-09 裁定済み。全 6 項目承認、案 1・案 A 採択。PR 1〜5 を順次実施中）
- 起草日: 2026-12-09
- 測定の基準: `origin/main` の `e98cbac9`（clean な作業ツリー）
- 対象: `fixtures/`、`tests/bitz-core/`（Gate A/B/C 接続部）、`.github/workflows/ci.yml`、[ADR-048](../02.設計書/10_決定記録/ADR-048_適合fixtureの生成入力とGit構造の準備の処理を確定する.md)（§7 案 1 採択時）、[ADR-052](../02.設計書/10_決定記録/ADR-052_Gate-Bの実行と認定の構成を確定する.md)、[ADR-062](../02.設計書/10_決定記録/ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)、[ADR-077](../02.設計書/10_決定記録/ADR-077_Gate-Aの2つのチェックアウトの比較から監査の自己試験を外す.md)、[適合fixture仕様](../03.詳細設計/00_共通契約/04_適合fixture仕様.md)、[表記規則](../表記規則.md)
- 位置付け: 非規範の設計資料。規範・ADR の判定条件は変更しない。既存の決定の変更は [ADR-094](../02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md)（`proposed`）として起票し、利用者の承認を経て確定する

本文では、実行・集計して確かめた事実（ファイル数・行数・容量・Git 履歴・import 依存関係）と、コード読解に基づく設計案・見込み値を区別して書く。

---

## 1. 背景と現状の定量把握（実測）

### 1.1 規模と構造の現状（基準コミット `e98cbac9` 実測）

2026-12-08 に完了したスキル評価基盤の再編（[提案38](38_評価基盤の再編設計.md)・[ADR-092](../02.設計書/10_決定記録/ADR-092_評価基盤を共通実行基盤と3エージェント対応へ再編する.md)・[ADR-093](../02.設計書/10_決定記録/ADR-093_評価基盤の条件束縛と原記録照合をSHA-256から構造化条件へ簡素化する.md)）では、評価基盤を 199 本・42,760 行から 66 本・14,086 行（約 67% 削減）へ軽量化し、過剰な SHA-256 束縛を構造化比較へ簡素化した。

同じ観点で `fixtures/` 全体を実測した結果、Core 1.0 の実装前（Step 0B）に積み上げた監査コードと運用制約が、Core 本体を大きく上回る規模と保守負荷になっていることが分かった。

| 領域 | 本数・件数 | 行数・容量 | 備考 |
|---|---:|---:|---|
| Core 1.0 本体（`plugins/bitz-core/src/**/*.py`） | 41 本 | 18,349 行 | 比較基準 |
| `fixtures/` の Python 全体（`repo/`・`changes/`・`harness-input/` 除外） | **140 本** | **68,808 行** | **Core 本体の約 3.75 倍** |
| └ `fixtures/conformance/*_fixtures.py`（群別監査） | **106 本** | **43,803 行** | 1 群追加ごとに専用 Python を 1 本追加する構造 |
| └ `fixtures/test_conformance_audit.py`（監査自己試験） | **1 本** | **17,050 行**（1.34 MB） | 単一クラス `AuditTests` に 483 テスト（テストメソッド本体計 16,224 行） |
| └ `fixtures/conformance/` 共通基盤・オラクル・試験 | 25 本 | 5,694 行 | `runner.py` 799 行、`harness.py` 371 行、`test_{harness,runner,execution}.py` 712 行 等 |
| └ `fixtures/*.py`（`test_conformance_audit.py` 除く入口 6 本） | 6 本 | 1,232 行 | `validate_conformance.py` 545 行 等 |
| └ `fixtures/performance/**/*.py` | 2 本 | 1,029 行 | `run_benchmarks.py` 664 行、`generate_fixture.py` 365 行 |
| 適合ケースデータ（`single/` 636 + `multi/` 434） | 1,070 件 | 9,775 件（通常 9,725 + symlink 50）/ 19.53 MB | うち `side-effects.json` が **10.29 MB（52.7%）** |
| 非ケース Markdown 全体（`fixtures/` 配下） | 101 本 | 15,710 行 | うち README 4 本を除くレビュー・検証記録 97 本（`single/` 58 + `multi/` 35 + 直下 3 + `Step-0-P検証記録.md` 1） |
| （参考）最新の `tests/bitz-sdd/` | 255 件 | **2 本 / 698 行** | `validate_fixtures.py` 343 行、`run_fixtures.py` 355 行 |

### 1.2 外部依存の実測（`*_fixtures.py` はほぼ完全に閉じた層）

`fixtures/` の実行系・`tests/bitz-core/**/*.py` 全 99 本を含む計 109 ファイルから、106 本の `*_fixtures.py` および参照モジュール 9 本への直接 import を走査した結果、外部参照は次の 2 ファイルだけである（実測）。

1. `fixtures/conformance/runner.py`:
   - `digest_reference`（`canonical_bytes`, `digest`）
   - `initial_fixtures`（`observe`, `compare_state`）
2. `fixtures/validate_scale.py`:
   - `multi_crosscheck`、`multi_limit_fixtures`、`multi_single_verify_limit_fixtures`、`initial_fixtures.observe`

`tests/bitz-core/**/*.py` 全 99 本から `*_fixtures.py`（106 本）への直接 import は **0 件** である（`selection`, `reports`, `harness`, `timing`, `diagnostic_coverage` のみ参照）。

### 1.3 検出された 6 つの構造的課題（実測）

1. **群別監査 106 本（43,803 行）＋単一自己試験 17,050 行の肥大と二重正本**:
   - 全 106 本が `validate_conformance.py`（L22-127, L408-510）へハードコード列挙され、コミット済み 1,070 ケースの `repo/`・`manifest.json`・`expected/*`・`side-effects.json` と同じ内容を Python コード内に二重記述して照合している。
   - 106 本すべてに `Draft202012Validator` 生成、102 本に 2 回 `setup()` ループ、103 本に `initial_fixtures` への逆流 import、82 本に他 `*_fixtures.py` との相互依存がある。
   - `test_conformance_audit.py`（ファイル全体 17,050 行、うち 483 テストメソッド本体計 16,224 行）の中で **429 テスト・15,113 行（テストメソッド本体行数の 93.2%）** が 106 本固有のミューテーション試験等であり、監査時間の約 9 割（遅い環境で 530〜580 秒）を占めている（[ADR-077](../02.設計書/10_決定記録/ADR-077_Gate-Aの2つのチェックアウトの比較から監査の自己試験を外す.md)）。
2. **`diagnostic-coverage.json` による 17 仕様文書全文 SHA-256 固定の運用摩擦**:
   - `diagnostic_coverage.py`（L23-26）が `docs/03.詳細設計/` 配下 17 文書の全文バイト列 SHA-256 を固定している。
   - Git 履歴 162 回の変更を実測すると、`conditionIds` が実際に変わったのは **13 回（8.0%）** のみで、**149 回（92.0%）は診断条件不変**、うち **125 回（77.2%）は純粋な SHA-256 張替えのみ** である。直近の [ADR-090](../02.設計書/10_決定記録/ADR-090_Core-1.0をGitHub-Releaseで配布しMITライセンスとする.md)（配布方法の追記）のような診断と無関係な更新でも毎回監査失敗 → 再レビュー → Gate A 再認定（約 12 分）が発生している。
3. **`side-effects.json`（10.29 MB）の完全二重保持**:
   - 通常 fixture 1,042 件（`read-only` 1,023 件 + `explicit-report` 19 件）を全件実測した結果、**1,042 件すべてで `before == after`（差分 0 件）** である。`explicit-report` も新規レポート生成は `report` キーで別管理しているため、`after` の約 5 MB は完全な冗長データになっている（生成 fixture 28 件は `stateDigest` 形式で `read-only`）。
4. **`fixtures/performance/` の仕様乖離と監査品質の課題**:
   - `benchmark-plan.json`（L7）と `fixtures/performance/README.md` §3 は「既存ベースライン比 10% かつ 50ms 超過で不合格（`regression`）」を規定しているが、`run_benchmarks.py`・`validate_benchmarks.py` ともに `plan["regression"]` を一切参照しておらず**未実装**である。
   - `validate_benchmarks.py` は全検査が `assert` で失敗時に Traceback 終了し単体試験がなく、`sys.dont_write_bytecode = True` が欠けている。また `comparison/` の検証に `taskId` 一致・`answer-key.json` キー一致・欠陥 ID 一意性の抜けがある。環境計測ロジック（`run_benchmarks.py` vs `certify_gate_c.py` / `gate_c.py`）と `treeDigest` 計算（`generate_fixture.py` vs `harness.py`）も重複している。
5. **CLI・終了コード・メタデータ・自己試験の歪み**:
   - `validate_conformance.py` は正常時でも常に `exit 1`（`pending` 1 件常駐）かつ `--help` 非対応のため、`.github/workflows/ci.yml`（L60-74）に `set +e`＋インライン Python ラッパーが必要になっている。
   - `fixtures/` 配下の独立スクリプト 9 本のうち、PEP 723 の `requires-python` が `>=3.11`（4 本：`validate_conformance.py`, `certify_gate_a.py`, `validate_scale.py`, `validate_benchmarks.py`）、`>=3.12`（2 本：`run_conformance.py`, `run_benchmarks.py`）、未記載（3 本：`plan_conformance.py`, `generate_fixture.py`, `test_conformance_audit.py`）に分裂している（ADR-053 は CPython 3.12 以上）。
   - `fixtures/conformance/test_fake_core.py`（191 行）は CI でも `validate_conformance.py` でも一切自動実行されておらず、ADR-052 `Decision` 5 が空文化している。
   - `tests/bitz-core/test_ci_gate_b.py`（L68-77）が `1042` 件・全分割 `"42秒"` をハードコードしており、fixture 追加のたびに壊れる。
   - `fixtures/conformance/runner.py` L273 に未実装 TODO が残存している。
6. **README・レビュー記録の陳腐化と混在**:
   - `fixtures/conformance/README.md` はタイトルが `# Step 0Bの適合fixture準備` のまま、本文内に「5 分割」と「分割 1〜4（L274）」の矛盾、「準備済み 205/311」「matrix 310 件」など旧進捗日記が約 150 行残存し、`single/*.md` 22 本・`multi/*.md` 25 本が未リンクである。
   - `fixtures/performance/README.md`・`fixtures/comparison/README.md` にも「Core ができるまで」「CPython 3.11 以上」などの旧表記が残る。

### 1.4 前提の変化

1. **Core 1.0 は 2026-12-07 に Gate C を通過し `v1.0.0` を公開済み**（ADR-090）。Step 0B（Core 実装前）に「Core がまだない状態で、Python 側の二重記述で期待値の整合を検算する」役割はすでに一巡している。
2. **評価基盤の再編（ADR-092・ADR-093）で設計原則が確立済み**: データ駆動・単一正本・構造化条件比較・不要資産の一括整理により、品質保証の強度を落とさずに保守コストを大幅に下げられることが実証されている。
3. **1.1 以降の開発（書く操作・SDD 拡張の取り込み）に備える段階**: 今後 fixture と仕様を継続的に追加・保守するうえで、監査 1 回 12 分・4 箇所同時修正・非規範追記でのハッシュ破損を解消しておく価値が高い。

---

## 2. 設計原則

1. **単一正本と汎用データ駆動監査（二重定義の廃止）**: コミット済みの 1,070 ケース（`repo/`、`changes/`、`manifest.json`、`expected/*`、`side-effects.json`、`dataset.json`）を唯一の正本とする。106 本の `*_fixtures.py` による Python リテラル二重照合を廃止し、1 つの汎用データ駆動監査モジュール（`conformance/audit.py`）で全 1,070 件の契約整合と 2 回隔離準備の決定性を並列検証する。
2. **独立オラクルの選択的維持**: Core に依存しない本質的な独立検算は残す。具体的には、Context Digest の 2 系統独立参照計算（`digest_reference` 15 件 + `multi_reference` 2 件の代表 17 件）および系統 B 導出照合（`expected/context.canonical.json` 残り 8 件を含む全 25 件）、`expected/parser-ir.json`（4 件）、Markdown 参照描画（`markdown_reference`、`SINGLE-104-01`）、text 要約行整合（`expected/*.txt` 残り 15 件）、実寸上限生成（`multi_generator` + `scale_audit`、28 件）、target vector 順序非依存性（`target_vectors`、25 件）、診断レジストリ構造化網羅（`diagnostic_coverage`、133 条件）、`steps.json` と実装計画の整合（`step_assignment`）を維持する。
3. **仕様文書全文 SHA-256 固定から構造化条件照合への簡素化（ADR-093 準拠）**: `diagnostic-coverage.json` の 17 仕様文書全文 SHA-256 固定と `targets/cases.json` の `contractSha256` を廃止する。`diagnostic-coverage.json` の `sources` は「`{path: sha256}` 辞書」から「根拠文書パス配列（`string[]`）」へ簡素化し、文書の実在性と `group["sources"]` の整合のみ検査する（戻り値 `sourceDocuments` は維持）。診断の意味の網羅は `05_診断レジストリ.md` の構造化 9 列表（133 `conditionId`・重大度・状態・継続単位・回帰防止行）との 1 対 1 照合・`openIssues == []`・`reviewStatus == "Passed"` で機械検証し、`targets/cases.json` はスキーマとグラフ参照計算の一致・順序非依存性で検証する。
4. **監査本体と単体試験の責務分離および正常時 `exit 0`**: `validate_conformance.py` は純粋なデータ・オラクル・文書監査コマンドとして正常時に **`exit 0`** を返す（`pending` 常駐による常時 `exit 1` を廃止）。監査基盤・harness・runner・benchmark の単体試験は `fixtures/tests/test_*.py` へモジュール分割し、PEP 723 で依存を固定した薄い試験ランナーまたは `uv run` で `unittest discover` 一括実行する。`certify_gate_a.py` は clean tree の `HEAD` から独立 2 クローンを作り、両クローンで `validate_conformance.py`（`exit 0` かつレポート完全一致）および `fixtures/tests/` の全件通過を判定する。
5. **副作用検証の強度維持と `side-effects.json` 軽量化**: 実行前後の状態一致検証（ADR-051 `Decision` 4 の緩和禁止）および `explicit-report` 19 件の新規レポート検証を一切弱めずに、`side-effects.json` の重複を解消する（方式は §5.1・§7 で裁定）。
6. **性能・比較監査の仕様一致と品質強化**: 未実装の `benchmark-plan.json` 回帰比較（`regression`）を `run_benchmarks.py` へ実装し、`validate_benchmarks.py` の構造化エラー化・単体試験追加・`comparison/` 検証補完・重複ロジック統合を行う。
7. **Core 1.0 の不変規範と置き場は維持**:
   - [ADR-049](../02.設計書/10_決定記録/ADR-049_Coreのソースの配置と試験の構成を確定する.md)（`fixtures/` の置き場維持、`plugins/`・`tests/` への参照禁止・`bitz` import 禁止）
   - [ADR-050](../02.設計書/10_決定記録/ADR-050_契約スキーマの正本を詳細設計へ置く.md)（契約スキーマ正本は `docs/03.詳細設計/schemas/`、`manifest.schema.json` / `side-effects.schema.json` は `fixtures/conformance/` に保持）
   - [ADR-051](../02.設計書/10_決定記録/ADR-051_適合fixtureの変更手続きを確定する.md)（規範文根拠・管理者承認・Core 実装と別コミット・Gate A/B 再認定・緩和禁止）
   - [ADR-056](../02.設計書/10_決定記録/ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md) / [ADR-069](../02.設計書/10_決定記録/ADR-069_適合試験のCIをdigestで固定したコンテナで実行する.md) / [ADR-088](../02.設計書/10_決定記録/ADR-088_適合試験のCIの分割の数を5に改める.md)（CI 5 分割コンテナ集約）
   - [ADR-058](../02.設計書/10_決定記録/ADR-058_Gate-Cから比較タスクの実測を外す.md)（`fixtures/comparison/` の資産と監査は保持）
   - [ADR-076](../02.設計書/10_決定記録/ADR-076_上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする.md)（実寸上限 28 件と `validate_scale.py` の手動検証化を維持）

---

## 3. ターゲット構成と削減規模の見込み

### 3.1 再編後のディレクトリ構成（設計案）

```text
fixtures/
├── validate_conformance.py    # 統一監査CLI（--help / --jobs / --check 対応、正常時 exit 0）
├── certify_gate_a.py          # Gate A 認定（独立2クローンで監査完全一致＋fixtures/tests通過）
├── run_conformance.py         # 参照適合 harness CLI（ADR-052、既存I/F維持）
├── plan_conformance.py        # CI 5分割計画 CLI（PEP 723 追加、既存I/F維持）
├── run_fixture_tests.py       # 【新設】PEP 723 固定依存で fixtures/tests/ を unittest discover 実行する薄い入口
├── validate_scale.py          # 実寸上限28件の手動検証 CLI（ADR-076、既存I/F維持）
├── validate_benchmarks.py     # 性能・比較監査 CLI（構造化エラーJSON出力・comparison検証補完）
├── conformance/
│   ├── README.md              # 現行基準（1,070件・5分割・CPython 3.12+）へ刷新
│   ├── audit.py               # 【新設】全1,070件の汎用データ駆動監査（スキーマ・整合・並列2回準備）
│   ├── canonical.py           # 【新設】正規JSON・SHA-256・treeDigest の共通ユーティリティ
│   ├── scale_audit.py         # 【新設】生成fixture 28件の縮小計画・実寸照合ロジック（2本から完全移設）
│   ├── harness.py             # 準備手順・スナップショット（observe/compare_state を統合）
│   ├── runner.py              # 適合実行エンジン（initial_fixtures 依存を解消）
│   ├── package_check.py       # runner: package 参照実装
│   ├── selection.py           # Step・manual 選択と LPT 分割
│   ├── reports.py             # 分割レポート統合・環境差分比較
│   ├── timing.py              # 工程別計時
│   ├── schemas.py             # スキーマパス解決
│   ├── process_helper.py      # test_harness 用子プロセス補助
│   ├── step_assignment.py     # steps.json と実装計画の整合検査
│   ├── diagnostic_coverage.py # 診断レジストリ構造化網羅検査（17文書全文SHA-256廃止、パス実在確認維持）
│   ├── target_vectors.py      # target vector 参照計算・順序非依存性（contractSha256廃止）
│   ├── parser_expectations.py # parser-ir.json 検証
│   ├── multi_generator.py     # 生成fixture生成器
│   ├── digest_reference.py    # 系統A: 単一Context Digest参照計算（15件）
│   ├── digest_crosscheck.py   # 系統B: 単一Context Digest木構造導出
│   ├── multi_reference.py     # 系統A: 複合Context Digest参照計算（2件）
│   ├── multi_crosscheck.py    # 系統B: 複合Context Digest木構造導出
│   ├── closure_reference.py   # 閉包参照計算
│   ├── markdown_reference.py  # context Markdown 参照描画
│   ├── steps.json / manifest.schema.json / side-effects.schema.json / diagnostic-coverage.json
│   ├── Coreの出力文言のレビュー記録.md / 適合fixture検証記録.md / 診断の意味の網羅のレビュー.md
│   ├── reviews/{single,multi}/ # （§7 裁定案A）single/・multi/ 直下のレビュー記録93本を分離
│   ├── single/                # 636 ケースディレクトリ（データのみ）
│   ├── multi/                 # 434 ケースディレクトリ（データのみ）
│   ├── targets/               # target vector データとスキーマ
│   └── harness-input/         # harness 単体試験入力
├── tests/                     # 【新設】run_fixture_tests.py / unittest discover で一括実行する単体試験群
│   ├── test_audit.py          # 汎用監査・ミューテーション拒否・frontmatter反例・links/grammar/matrix/executable_bits
│   ├── test_harness.py        # conformance/test_harness.py から移設＋履歴操作・materialize試験統合
│   ├── test_runner.py         # conformance/test_runner.py から移設＋合否・1箇所改変検出試験を強化
│   ├── test_execution.py      # conformance/test_execution.py から移設
│   ├── test_oracles.py        # Context Digest 2系統・target_vectors・diagnostic_coverage・multi_generator
│   ├── test_gate_a.py         # certify_gate_a・step_assignment
│   ├── test_scale.py          # validate_scale・scale_audit
│   └── test_benchmarks.py     # validate_benchmarks・comparison 整合・異常系
├── performance/               # 性能データセット・環境・計画・ベースライン・env_info.py・run_benchmarks.py（regression実装）
└── comparison/                # 比較タスク固定資産（ADR-058 維持）
```

### 3.2 削除・移設・置換する対象と規模見込み

| 対象 | 現行規模（実測） | 再編後（見込み） | 根拠・処置 |
|---|---:|---:|---|
| `conformance/*_fixtures.py`（106 本） | 43,803 行 | **0 行**（`audit.py` + `scale_audit.py` 計 ~1,200〜1,500 行へ置換） | 二重リテラル定義を廃止。`observe`/`compare_state` は `harness.py`、`multi_limit_fixtures`（342 行）・`multi_single_verify_limit_fixtures`（415 行）の実寸照合全シンボルは `scale_audit.py` へ完全移設 |
| `fixtures/test_conformance_audit.py`（1 本） | 17,050 行 | **0 行**（`fixtures/tests/test_*.py` へ再編） | 106 群コピペ試験 429 件を廃止し、汎用監査・オラクル・基盤の本質試験へ集約 |
| `conformance/test_{harness,runner,execution}.py`（3 本） | 712 行 | `fixtures/tests/` へ移設・統合（計 ~2,500 行に含む） | 単体試験を `fixtures/tests/` へ一元化し、CI・Gate A の実行経路を統一 |
| `conformance/fake_core.py` + `test_fake_core.py`（2 本） | 734 行 | **0 行**（ADR-094 で ADR-052 D5 部分改訂） | Core 1.0 実装済み・CI 未実行。参照 harness の合否・1 箇所改変検出は `fixtures/tests/test_runner.py` へ一本化 |
| `conformance/lexical_path_reference.py`（1 本） | 66 行 | **0 行**（または `test_oracles.py` 統合） | 呼び出し元は削除対象の 5 本のみ |
| **`fixtures/` Python 合計** | **140 本 / 68,808 行** | **約 32 本 / 約 7,500〜9,000 行（約 87〜89% 削減）** | 保守対象を Core 本体の半分以下へ圧縮 |
| **監査・Gate A 所要時間** | 単独 ~10 分 / Gate A ~12 分 | **単独 30〜60 秒 / Gate A 1〜2 分未満（見込み）** | 17,050 行直列試験の解消＋汎用監査の並列準備（`--jobs`） |

### 3.3 汎用データ駆動監査（`conformance/audit.py`）が全 1,070 件に担保する検査

106 本の `*_fixtures.py` を削除しても、以下の契約検証を 1 つの共通エンジン＋単体試験で全 1,070 件へ漏れなく適用する：

1. **スキーマ完全検証とフロントマター反例試験（適合fixture仕様 §2）**:
   - `manifest.schema.json`、`result.schema.json`、`side-effects.schema.json` をキャッシュ付き `Draft202012Validator` で全件検証する。
   - `frontmatter.schema.json` については、PEP 723 固定依存へ YAML パーサ（`PyYAML` または `ruamel.yaml`）を追加する（または `digest_crosscheck` パーサを適用）ことで正例ケースのフロントマター構造を検証するとともに、仕様 §2 L76-77 が要求する「正例受理・反例拒否および `tests` 重複判定（旧 `frontmatter_boundary_fixtures.py` L227-236）」を `fixtures/tests/test_audit.py` で単体試験として維持する。
2. **マニフェストと期待値の構造整合**:
   - `fixtureId`＝ディレクトリ名、操作名・`status`・`exitCode`・`outcome`・`stdout`・`resultFile`・`textFile`・`cli-output.json`（61 件）・`parserChecks`（4 件）・`dataset.json`（28 件）の整合、未参照期待値禁止、`base_option_errors`、`merge_sequence_errors`、`setup.git: false` 制約を検証する。
   - `expected/*.txt`（全 16 件）のうち、`SINGLE-104-01`（Markdown 1 件）は `markdown_reference` で検証し、残り 15 件（text 出力）は対応する `expected/*.json` との要約行整合（状態・件数・操作名）を `audit.py` で検証する。
3. **隔離 2 回準備の再現性と副作用整合**:
   - 全通常 fixture 1,042 件について一時ディレクトリで `setup()` を 2 回実行（`--jobs` 並列ワーカー対応）し、2 回の観測状態が完全一致し、`side-effects.json` と一致することを検証する。
   - 生成 fixture 28 件は `scale_audit.py`（`multi_limit_fixtures` と `multi_single_verify_limit_fixtures` から全照合ロジックを移設）が縮小計画で決定論と次元計数を照合する（実寸は `validate_scale.py` が同じ `scale_audit.py` を呼んで検証する）。
4. **独立オラクル検証**:
   - **`expected/context.canonical.json`（全 25 件）**:
     - `digest_reference.py`（15 件）と `multi_reference.py`（2 件）が系統 A リテラルを持つ **代表 17 件**（`SINGLE-042`・`MULTI-002-01` 等の golden を含む）は、系統 A と系統 B（`digest_crosscheck.build` / `multi_crosscheck.build`）の **2 系統独立一致** および `context.canonical.json` バイト一致を検証する。
     - 残り **8 件**（`SINGLE-049`, `054`, `122`, `123`, `124`, `153`, `154`, `MULTI-031-02`）は、`audit.py` が `manifest.json` の `invocation.argv`・`invocation.cwd` から起点・`purpose`・`detail`・`expand`・`workspace` を解釈し、系統 B の独立木構造導出結果と `expected/context.canonical.json` のバイト一致・`expected/*.json` の `contextDigest` 一致を検証する（これにより 106 本の削除対象内にある系統 A 複製を廃止しつつ全 25 件の独立検算を維持する）。
   - `targets/cases.json`（25 件）のグラフ参照計算と順序非依存性。
   - `diagnostic-coverage.json`（133 条件）と `05_診断レジストリ.md` 9 列表の 1 対 1 照合・8 件の回帰防止行検証・根拠文書パスの実在確認。
   - `steps.json`（1,042 件 + manual 28 件）と `12_Core-1.0実装計画.md`・`04_適合fixture仕様.md` の整合。
5. **仕様文書・表記規則 §8.4・Git 整合**:
   - `links()`、`public_json()`、`grammar()`、`executable_bits()`、`validate_benchmarks.py` を維持する。
   - 旧 `environment_fixtures.py`（L34-43, L105-110）が担っていた [表記規則 §8.4](../表記規則.md#8-変更の手順) の文字列照合（`06_Core実行環境・CLI基盤契約.md` の下限 CPython 3.12・Git 2.30、`04_適合fixture仕様.md` の `package test | accepted／0`）も `audit.py` の文書整合検査へ引き継ぐ。

---

## 4. 既存 ADR・仕様書・CI への影響と ADR-094 部分改訂設計

### 4.1 ADR-094 による部分改訂（ADR-033）の対象

| 対象 ADR | 改訂する `Decision` 項目 | ADR-094 での改訂内容 | 変更しない項目 |
|---|---|---|---|
| **[ADR-077](../02.設計書/10_決定記録/ADR-077_Gate-Aの2つのチェックアウトの比較から監査の自己試験を外す.md)** | `Decision` 2・3・4・5・6 | 監査本体（`validate_conformance.py`）と単体試験（`fixtures/tests/`）を分離し、`validate_conformance.py` の正常時終了コードを `0`（`pending: []`）へ改める。`--skip-self-tests` / `NotRun` の特例を廃止し、`certify_gate_a.py` は独立 2 クローン双方で `validate_conformance.py` の完全一致（`exit 0`）と `run_fixture_tests.py`（`fixtures/tests/`）の通過を判定する | `Decision` 1（`HEAD` から独立したクローンを 2 つ作り、それぞれで監査を実行する） |
| **[ADR-052](../02.設計書/10_決定記録/ADR-052_Gate-Bの実行と認定の構成を確定する.md)** | `Decision` 5（偽の Core による自己試験） | `fake_core.py` と `test_fake_core.py` を廃止し、参照 harness の合否判定・1 箇所改変検出の自己試験は `fixtures/tests/test_runner.py` へ一本化する | `Decision` 1〜4（`run_conformance.py`、`steps.json`、累積判定、`certify_gate_b.py`） |
| **[ADR-062](../02.設計書/10_決定記録/ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)** | `Decision` 3（「適合fixtureの期待値と生成器、監査の回帰試験」） | 106 本の群別生成器・回帰試験の廃止に伴い、文言変更時の更新対象を「Core の文言、適合 fixture の期待値、影響するオラクル・単体試験、Core の単体試験」へ改める | `Decision` 1・2・4（表記規則 §3.5 準拠、管理者承認、別コミット、Gate A/B 再認定、`summary` 完全一致） |
| **[ADR-048](../02.設計書/10_決定記録/ADR-048_適合fixtureの生成入力とGit構造の準備の処理を確定する.md)**（§7 案 1 採択時） | `Decision` 5（`stateDigest` の対象範囲） | `stateDigest` 形式を通常 fixture（`read-only` および `explicit-report` の実行前状態固定）へ拡張する。実行前後の差分検証（`explicit-report` の新規レポート許容・既存パス不変検証を含む）の制約は維持する | `Decision` 1〜4（生成入力・Git 構造・段階的検証・`.git` 除外） |

※ 仕様文書の全文 SHA-256 固定（`diagnostic-coverage.json` の `sources`、`targets/cases.json` の `contractSha256`）は既存の `accepted` ADR の `Decision` には直接規定されていないため ADR-033 対象外だが、ADR-094 の正式決定として記録し、規範文書・規則を更新する。なお `diagnostic_coverage.validate(ledger=..., root=...)` の戻り値キー（`semantic_coverage`, `openIssues`, `sourceDocuments`）を維持するため、`tests/bitz-core/priority_closure.py` と [ADR-059](../02.設計書/10_決定記録/ADR-059_Gate-CのP0-P1閉包を既存受入証拠で判定する.md) の契約はそのまま保たれる。

### 4.2 規範文書・規則・CI・試験の更新箇所

- **`docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md`**: §1.1（L44-46: 網羅表の再レビュー契機を構造化条件変更へ整理、レビュー記録パス）、§5（`side-effects.json` の軽量化形式）、§6.24 L1117（§7 案 A 採択時のレビュー記録リンク）。
- **`docs/表記規則.md`**: §8.3（L368-371: 文書全文ハッシュ更新手順の廃止）、§8.4（L374-379: 本文照合文字列一覧の現行化）、§8.8（L387: 「生成器、監査の回帰試験」の記載を ADR-094 に合わせて更新）。
- **`docs/用語集.md`**: L292（`診断の網羅表` の定義から全文ハッシュ鮮度の記載を改訂）。
- **`docs/04.提案資料/12_Core-1.0実装計画.md`**: §3.1（L173-174, L196: `validate_conformance.py` の `exit 0` と `certify_gate_a.py` の手順）、§4（L212-213: 偽 Core の記載整理）。※ `step_assignment.py` が正規表現で読む `## 4. Step 1`〜`## 8. Step 5` と各 `完了条件` 段落の ID 表記は崩さない。
- **`AGENTS.md` / `agents/fixture-author.md`**: 検証コマンド表（`validate_conformance.py` の `exit 0`、`uv run fixtures/run_fixture_tests.py` 追記、`diagnostic-coverage.json` ハッシュ説明の更新、`fixture-author.md` の `*_fixtures.py` 参照削除）。
- **`.github/workflows/ci.yml`**:
  - `audit` ジョブ（L58-74）: `set +e`＋インライン Python ラッパーを廃止し、`uv run fixtures/validate_conformance.py` の素直な `exit 0` 判定へ簡素化。
  - `unit` ジョブ（L88-89）: `fixtures.conformance.test_runner fixtures.conformance.test_execution` の個別指定を、`uv run fixtures/run_fixture_tests.py` へ統一。
- **`tests/bitz-core/`**:
  - `test_ci_gate_b.py`（L68-77）: 件数 `1042`・全分割 `"42秒"` のハードコードを、実 `steps.json` 件数との一致および妥当範囲検査へ緩和。
  - `certify_gate_c.py` / `gate_c.py`: `validate_benchmarks.py` の出力契約（トップレベルキー `status`, `schemas`, `inputs`, `generationRunsPerDataset == 2`, `shapeRejectionChecks`, `datasets[]`, `baselines[]` および `sort_keys=True, indent=2` 出力）を完全維持する。重複している環境計測関数は ADR-049 `Decision` 6 に従い **`fixtures/performance/` 側へ共通モジュールを置き、`tests/bitz-core/` から参照する向き（`tests → fixtures`）** で統合する。

---

## 5. `side-effects.json` 軽量化と `fixtures/performance/` 改善の詳細

### 5.1 `side-effects.json`（10.29 MB）の軽量化案（§7 で選択）

全 1,070 件の実測により、通常 fixture 1,042 件は `read-only`（1,023 件）・`explicit-report`（19 件）とも **100% が `before == after`** であることが判明している（生成 fixture 28 件は `read-only` の `stateDigest` 形式）。

| 案 | 内容 | 容量削減（見込み） | 検証強度・デバッグ性・`explicit-report` 対応 | ADR・スキーマ影響 |
|---|---|---:|---|---|
| **案 1（推奨）: 全件 `stateDigest` 統一** | 生成 fixture 28 件の `stateDigest` 形式を通常 fixture 1,042 件へ拡張する。`runner.py` の `L610-614`（`stateDigest` 時の `policy != "read-only"` 拒否）を解除し、`setup()` 直後のメモリ上スナップショット `before_obs` の SHA-256 を `stateDigest` と照合する。実行後は、`read-only` なら `after_obs == before_obs`、`explicit-report` 19 件なら `before_obs` を基準に `_state_diff_allowing_new_reports(before_obs, after_obs, allowed_new)` と `report.namePattern`・`reportFileCount`・`temporaryFilesRemaining` を検証する。`executable_bits()` は通常ファイル（symlink 50 件・モード `120000` を除外）の `repo/` と `git ls-files -s` を直接照合し、`core.fileMode=false` 環境での期待ビット不一致は `setup()` 後の `stateDigest` 照合で捕捉する | **10.29 MB → 約 0.2 MB（約 98% 削減）** | 検証強度は完全維持。実行前後の差分はメモリ上の `before_obs` vs `after_obs` でファイル単位の詳細差分を出せるためデバッグ性も維持 | `side-effects.schema.json` は残置（ADR-050 非抵触）、緩和なし（ADR-051 D4 非抵触）。**ADR-048 `Decision` 5 の部分改訂を ADR-094 に含める** |
| **案 2: `after` 重複削除のみ** | `before` のみ残し `after` キーを廃止。`runner.py` は実行前の `before` 一致に加え、実行後も `before` を基準に `read-only` / `explicit-report` を照合 | 10.29 MB → 約 5.2 MB（約 50% 削減） | 検証強度・デバッグ性とも完全維持、`executable_bits()` の変更不要 | ADR-048 改訂不要、ADR-050 / 051 非抵触 |

### 5.2 `fixtures/performance/` と `validate_benchmarks.py` の改善

1. **未実装の回帰比較（`regression`）の実装**:
   - `fixtures/performance/run_benchmarks.py` に、既存 `baselines/<environment-id>/`（または `--baseline <path>`）との回帰比較を実装する。
   - `benchmark-plan.json` の `regression: {"relativePercent": 10, "absoluteNoiseMs": 50}` に従い、各ケースの中央値経過時間が「ベースライン比 +10% 超 **かつ** +50ms 超」悪化した場合を不合格とする（ADR-057 `Decision` 5・`performance/README.md §3` 準拠）。
   - `tests/bitz-core/test_performance_runner.py` に回帰判定（境界内合格・相対のみ超過合格・両方超過不合格・ベースライン不在時参考扱い）の単体試験を追加する。
2. **`validate_benchmarks.py` の品質強化と `comparison/` の整理**:
   - `sys.dont_write_bytecode = True` を追加し、`assert` 連鎖を構造化エラー配列（失敗時も JSON 出力＋`exit 1`）へ改める。
   - `comparison/` の検査抜け（`taskId`＝ファイル名、`answer-key.json` キー集合＝`protocol.taskIds`、欠陥 ID プレフィックス・一意性）を補完する。
   - ADR-058 に従い `fixtures/comparison/` の資産と監査は維持しつつ、出力 JSON に `performance` / `comparison` の内訳を追加する。なお、`tests/bitz-core/gate_c.py:119-137` が要求する既存トップレベルキー（`status`, `schemas`, `inputs`, `generationRunsPerDataset`, `shapeRejectionChecks`, `datasets`, `baselines`）および `sort_keys=True, indent=2` 形式は完全互換を維持する。
   - `fixtures/tests/test_benchmarks.py` に異常系単体試験を追加する。
3. **重複ロジックの統合と運用記録の整合**:
   - `treeDigest` 計算を `conformance/canonical.py` へ統一（`generate_fixture.py` と規格・実装を共有）、環境計測ロジックは `fixtures/performance/` 側に共通モジュール（例: `env_info.py`）を切り出し、`run_benchmarks.py` と `tests/bitz-core/{certify_gate_c,gate_c}.py` が共有する（ADR-049 `Decision` 6 の `tests → fixtures` 向きを厳守）。
   - `fixtures/conformance/runner.py:273` の未実装 TODO を仕様 §4 と照合して解消または理由を明文化する。
   - ADR-076 `Decision` 8（Gate C 最終集約前の `validate_scale.py` / `--suite scale` 実行記録）について、次回の Gate C 認定手順へ確実に組み込まれるよう `AGENTS.md` と `fixtures/conformance/README.md` へ手順を明記する。

### 5.3 レビュー記録 `.md` の整理方針（§7 で選択）

- `Coreの出力文言のレビュー記録.md`、`適合fixture検証記録.md`、`診断の意味の網羅のレビュー.md` の 3 本は、`docs/03.詳細設計/`（`links()` 対象）や `Gate-B認定記録.md` から直接参照されているため、`fixtures/conformance/` 直下に据え置く（`適合fixture検証記録.md` の冒頭サマリーは現行件数 1,070 件基準へ更新し、過去履歴は保持）。
- `single/` 直下の 58 本・`multi/` 直下の 35 本（計 93 本）および `fixtures/Step-0-P検証記録.md` については次の 2 案を比較する：
  - **案 A（推奨）**: `fixtures/conformance/reviews/{single,multi}/` へ移し、`04_適合fixture仕様.md:L1117`、`conformance/README.md`、据え置き 3 文書内のリンク計 **52 箇所**（`Coreの出力文言のレビュー記録.md` 7 箇所、`診断の意味の網羅のレビュー.md` 11 箇所、`適合fixture検証記録.md` 34 箇所）、およびレビュー記録間の相互リンクを一括更新する（`Step-0-P検証記録.md` も `fixtures/performance/` 等へ移動し `12_Core-1.0実装計画.md:L97` を更新）。※ 裁定済みで本文を書き換えない [提案25](25_Core-1.0実装前最終reviewと修正提案.md)（`links()` 対象外）内のリンク 15 箇所のうち、移動対象に当たる **11 箇所** のみ履歴上の旧パスとして残る。
  - **案 B**: 裁定済み提案からのリンク互換を最優先し、物理移動は行わず `conformance/README.md` の全 93 本索引整備と旧記述解消のみを行う。

---

## 6. 移行計画（段階的 5 PR 構成）

1 PR = 1 関心事とし、各 PR で独立検分（`reviewer`）および該当検証コマンドの実実行を経て次へ進む。`fixtures/` の変更と Core 実装の変更は別コミットとし、再編完了後に clean な状態で Gate A 再認定および適合試験全件通過を確認する。

| PR | 名称 | 主な作業内容 | 完了条件 |
|---|---|---|---|
| **PR 1** | 規範・ADR-094 確定と全文 SHA-256 固定の簡素化 | ADR-094 を `accepted` 化（§7 裁定結果へ一本化）、ADR-052/062/077（および案 1 採択時は ADR-048）へ部分改訂 3 点記録を反映。`diagnostic-coverage.json` の `sources` をパス配列へ簡素化し `diagnostic_coverage.py` 更新、`targets/cases.json`・`targets/cases.schema.json`・`target_vectors.py` から `contractSha256` を廃止。既存の `test_conformance_audit.py` の該当 2 試験（L15169-15171, L15186-15188）を新仕様へ同時更新。`04_適合fixture仕様.md` §1.1・`表記規則.md` §8.3/§8.8・`用語集.md`・`AGENTS.md` 更新 | `validate_conformance.py`・`priority_closure`・`test_gate_c.py` が全件通過。仕様書の非規範追記で監査が壊れないことを確認 |
| **PR 2** | 汎用データ駆動監査・`fixtures/tests/` 新設と 106 本・17,050 行自己試験・`fake_core` の置換 | `conformance/{audit,canonical,scale_audit}.py` と `fixtures/run_fixture_tests.py`・`fixtures/tests/test_*.py` を新設、`observe`/`compare_state` を `harness.py` へ移動、`conformance/test_{harness,runner,execution}.py` を `fixtures/tests/` へ移設統合。`validate_conformance.py` を `exit 0`・`--help`・`--jobs` 対応へ刷新、`certify_gate_a.py`・`.github/workflows/ci.yml` を同時更新。106 本の `*_fixtures.py`・`test_conformance_audit.py`・`fake_core.py`・`test_fake_core.py` を一括削除 | `validate_conformance.py` が `exit 0`、`run_fixture_tests.py` 全件通過、`certify_gate_a.py` が `Allowed`、`run_conformance.py --step 5` 全 1,042 件通過 |
| **PR 3** | `side-effects.json` の軽量化 | §7 の裁定案（案 1: `stateDigest` 統一＋`explicit-report` 19 件対応、または案 2: `after` 廃止）に従い `side-effects.schema.json`・`runner.py`・`audit.py`・全 1,042 件の `side-effects.json`・`04_適合fixture仕様.md` §5 を更新 | `run_fixture_tests.py`・`certify_gate_a.py`・`run_conformance.py --step 5` 全 1,042 件通過（`read-only` / `explicit-report` 双方の改変検知陰性対照試験含む） |
| **PR 4** | `fixtures/performance/` 回帰比較実装・監査品質強化・重複解消 | `run_benchmarks.py` の `regression` 実装と単体試験、`validate_benchmarks.py` の構造化エラー化・`comparison/` 検証補完・`test_benchmarks.py` 追加（`gate_c.py` 出力契約維持）、環境計測（`fixtures/performance/` 側配置）・`treeDigest` 重複解消、`test_ci_gate_b.py` ハードコード緩和、`runner.py:273` TODO 整理 | `validate_benchmarks.py`・`run_fixture_tests.py`・`tests/bitz-core/` 全件通過、Gate C 集約ロジックとの互換確認 |
| **PR 5** | ドキュメント・レビュー記録・メタデータ刷新と最終認定 | README 3 本（`conformance`・`performance`・`comparison`）の刷新、レビュー記録の整理（§7 裁定案・据え置き 3 文書 52 箇所含むリンク更新）、全スクリプトの PEP 723 `>=3.12` 統一、`AGENTS.md`・`agents/fixture-author.md`・`12_Core-1.0実装計画.md`・`表記規則.md` §8.4・提案39 実績反映。最終 Gate A 再認定 | リンク切れ 0 件、`certify_gate_a.py` `Allowed`、適合試験全件通過、独立検分通過 |

---

## 7. 裁定事項（利用者への確認項目）

PR 1 着手の前に、次の 6 項目について承認・選択を求める。

1. **全体の進め方**: 本書の **5 PR 構成（ディープ再編）** を採用してよいか。
2. **ADR-094 の承認**: [ADR-094](../02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md) を `accepted` とし、[ADR-033](../02.設計書/10_決定記録/ADR-033_部分改訂ADRの記録規約.md) に従い ADR-052（`Decision` 5）・ADR-062（`Decision` 3）・ADR-077（`Decision` 2〜6）（および下記 4 で案 1 採択時は ADR-048 `Decision` 5）へ部分改訂の 3 点記録を反映してよいか。
3. **仕様文書全文 SHA-256 固定の簡素化**: `diagnostic-coverage.json` の `sources` を 17 文書全文 SHA-256 からパス配列（実在確認）へ簡素化し、`targets/cases.json` の `contractSha256` を廃止して構造化照合・参照計算照合へ移行してよいか。
4. **`side-effects.json` の軽量化方式**:
   - **案 1（推奨）**: 全 1,070 件を `stateDigest` 形式へ統一する（10.29 MB → 約 0.2 MB、約 98% 削減。`explicit-report` 19 件も `before_obs` 基準で差分検証。ADR-048 `Decision` 5 を部分改訂）。
   - **案 2**: `after` の重複削除のみ行う（10.29 MB → 約 5.2 MB、約 50% 削減。ADR-048 改訂不要）。
   - **案 3**: 現行のまま変更しない。
5. **レビュー記録 `.md`（`single/` 58 本・`multi/` 35 本・`Step-0-P検証記録.md`）の配置**:
   - **案 A（推奨）**: `fixtures/conformance/reviews/{single,multi}/` 等へ分離し、正本・README・据え置き 3 文書（52 箇所）・相互リンクを一括更新する（裁定済み提案25の過去リンク 11 箇所のみ履歴として残す）。
   - **案 B**: 物理移動せず、`fixtures/conformance/README.md` の全件索引整備と旧記述解消のみ行う。
6. **`fixtures/` の置き場と `fixtures/comparison/`**: 置き場は `fixtures/` のまま据え置き（`evals/` へ移動しない）、`fixtures/comparison/` は ADR-058 に従い資産と監査を維持したまま性能監査の集計内訳から分離する方針でよいか。

---

## 8. 裁定の結果（2026-12-09、利用者承認）

§7 の全 6 項目を利用者が承認し、推奨案（`side-effects.json` は **案 1: 全件 `stateDigest` 統一**、レビュー記録 `.md` は **案 A: `reviews/{single,multi}/` 等へ分離**）を採択した。これを受けて [ADR-094](../02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md) を `accepted` とし、ADR-048・052・062・077 へ部分改訂の 3 点記録を反映した。PR 1〜5 は PR ごとに作成・マージする。

---

## 9. 実施結果（2026-12-09 完了）

PR 1〜5 を計画どおり段階的に実施・統合した。

| PR | 番号 | 主な実施内容 | CI 監査所要時間（`CI/適合fixtureの監査`） |
|---|---|---|---|
| **PR 1** | PR #479 | 提案 39・ADR-094 `accepted` 化、ADR-048/052/062/077 部分改訂、仕様文書全文 SHA-256 固定の簡素化（`diagnostic-coverage.json`・`targets/cases.json`） | 8m11s（再編前基準） |
| **PR 2** | PR #480 | 汎用データ駆動監査（`audit.py`・`canonical.py`・`scale_audit.py`）と `fixtures/tests/`・`run_fixture_tests.py` 新設、旧 113 ファイル（106 本の `*_fixtures.py`・`test_conformance_audit.py`・`fake_core` 等）削除、`validate_conformance.py` の `exit 0` 化・`certify_gate_a.py` / `ci.yml` 更新（正味 −60,434 行） | 56s |
| **PR 3** | PR #481 | 全通常 fixture 1,042 件（`read-only` 1,023 件 + `explicit-report` 19 件）の `side-effects.json` を `stateDigest` 形式へ統一（10.29 MB → 156 KB、約 98.5% 削減、正味 −124,601 行） | 40s |
| **PR 4** | PR #482 | `run_benchmarks.py` 回帰比較実装、`validate_benchmarks.py` 構造化エラー化・`comparison/` 検査強化、`fixtures/tests/test_benchmarks.py` 追加、`env_info.py` 共通化、`test_ci_gate_b.py` ハードコード緩和 | 39s |
| **PR 5** | 本 PR | レビュー記録 93 本を `reviews/{single,multi}/` へ・`Step-0-P検証記録.md` を `performance/` へ分離し全リンクを更新、README 3 本・`AGENTS.md`・`agents/fixture-author.md`・`12_Core-1.0実装計画.md`・PEP 723 メタデータ（`>=3.12`）を現行基準へ刷新、最終 Gate A 認定 | —（PR 5 統合時に確認） |

### 定量効果（実測）

- `fixtures/` 配下の Python コード: **140 本 / 68,808 行 → 38 本 / 8,392 行**（PR 2 時点、約 87.8% 削減；PR 4 で `env_info.py` と `test_benchmarks.py` を追加後も 9,000 行未満を維持）。
- 通常 fixture の `side-effects.json` 合計容量: **10.29 MB → 156 KB**（約 98.5% 削減）。
- CI `CI/適合fixtureの監査` 所要時間: **8 分 11 秒 → 約 39〜40 秒**（約 92% 短縮）。
