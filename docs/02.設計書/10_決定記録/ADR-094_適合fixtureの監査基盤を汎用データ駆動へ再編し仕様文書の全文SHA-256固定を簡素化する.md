---
id: ADR-094
title: 適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する
status: proposed
relations:
  related:
    - ADR-048
    - ADR-049
    - ADR-050
    - ADR-051
    - ADR-052
    - ADR-057
    - ADR-058
    - ADR-059
    - ADR-062
    - ADR-076
    - ADR-077
    - ADR-092
    - ADR-093
---

# ADR-094 適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する

## Context

Core 1.0 は 2026-12-07 に Gate C を通過し `v1.0.0` として公開された（[ADR-090](ADR-090_Core-1.0をGitHub-Releaseで配布しMITライセンスとする.md)）。一方で、Core 1.0 の実装前（Step 0B）から積み上げてきた `fixtures/` の監査基盤は、基準コミット `e98cbac9` の実測で Python コード **140 本・68,808 行**（Core 本体 41 本・18,349 行の約 3.75 倍）に達している。

主な肥大化と運用摩擦の原因は次の 4 点である（実測の詳細は[提案39](../../04.提案資料/39_適合fixture・検証基盤の再編設計.md)）。

1. **群別監査 106 本（43,803 行）と単一自己試験（17,050 行）の二重正本化**: コミット済みの適合 fixture 1,070 件と同じ入力・期待値が 106 本の `fixtures/conformance/*_fixtures.py` に Python リテラルとして二重記述され、`fixtures/test_conformance_audit.py`（単一クラス 483 テスト）がその改変拒否試験を直列実行している。監査 1 回に約 10 分かかり、[ADR-077](ADR-077_Gate-Aの2つのチェックアウトの比較から監査の自己試験を外す.md) で Gate A の 2 回目クローンから自己試験を除外する特例まで必要になっている。
2. **仕様文書 17 本の全文 SHA-256 固定による空回り**: `fixtures/conformance/diagnostic-coverage.json` の過去 162 回の変更のうち、`conditionIds` が変わったのは **13 回（8.0%）** のみで、**149 回（92.0%）は診断条件不変**、うち **125 回（77.2%）は純粋なハッシュ張替えのみ** である。診断と無関係な追記でも監査失敗・再レビュー・Gate A 再認定（約 12 分）が発生しており、[ADR-093](ADR-093_評価基盤の条件束縛と原記録照合をSHA-256から構造化条件へ簡素化する.md) で評価基盤から除去した問題と同質である。
3. **監査コマンドと単体試験・終了コードの歪み**: `fixtures/validate_conformance.py` は正常時でも常に `exit 1`（`pending` 1 件常駐）を返すため、CI（`.github/workflows/ci.yml`）に `set +e` とインライン Python ラッパーを要している。また、参照 harness の偽 Core 自己試験（[ADR-052](ADR-052_Gate-Bの実行と認定の構成を確定する.md) `Decision` 5 の `fake_core.py` / `test_fake_core.py`）は Core 1.0 完成後も CI・監査のいずれからも自動実行されておらず空文化している。
4. **保守性の不整合**: 通常 fixture 1,042 件すべてで `side-effects.json` の `before == after` が 100% 重複して 10.29 MB を占めているほか、`fixtures/performance/benchmark-plan.json` の回帰比較（`regression`）が未実装のまま残っている。

## Decision

本 ADR は [ADR-052](ADR-052_Gate-Bの実行と認定の構成を確定する.md)、[ADR-062](ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)、および [ADR-077](ADR-077_Gate-Aの2つのチェックアウトの比較から監査の自己試験を外す.md)（さらに [提案39 §7](../../04.提案資料/39_適合fixture・検証基盤の再編設計.md#7-裁定事項利用者への確認項目) の 4 で案 1 を採択した場合は [ADR-048](ADR-048_適合fixtureの生成入力とGit構造の準備の処理を確定する.md)）の部分改訂（[ADR-033](ADR-033_部分改訂ADRの記録規約.md)）として、それぞれ ADR-052 の `Decision` 5、ADR-062 の `Decision` 3、および ADR-077 の `Decision` 2・3・4・5・6（案 1 採択時は ADR-048 の `Decision` 5）を次のとおり改める。ADR-052 の `Decision` 1〜4、ADR-062 の `Decision` 1・2・4、ADR-077 の `Decision` 1、ADR-048 の `Decision` 1〜4、ならびに ADR-049・050・051・056・057・058・059・069・076・088 の各決定は変更しない。

1. **群別監査 106 本の廃止と汎用データ駆動監査への再編**
   - コミット済みの 1,070 件の適合 fixture データ（`repo/`、`changes/`、`manifest.json`、`expected/*`、`side-effects.json`、`dataset.json`）を唯一の正本とし、106 本の `fixtures/conformance/*_fixtures.py` による Python リテラル二重記述を廃止する。
   - 汎用データ駆動監査（`fixtures/conformance/audit.py`）を新設し、全 1,070 件のスキーマ検証、マニフェスト・期待値・`cli-output.json`・`expected/*.txt` 要約行・`parserChecks` の構造整合、隔離 2 回準備の決定性・副作用整合（並列実行対応）、表記規則 §8.4 の文書照合、および Git インデックスの実行ビット整合を一貫して検証する。
   - 独立オラクルとしての価値を持つ検証は専用モジュールとして維持する。`expected/context.canonical.json` 全 25 件のうち、`digest_reference`（15 件）・`multi_reference`（2 件）が系統 A を持つ代表 17 件は 2 系統独立一致＋バイト一致を検証し、残り 8 件は系統 B（`digest_crosscheck` / `multi_crosscheck`）による入力木構造導出とのバイト一致・`contextDigest` 一致を検証する。あわせて `expected/parser-ir.json`（4 件）、Markdown 参照描画（`SINGLE-104-01`）、実寸上限生成（`multi_generator`＋`scale_audit` 28 件）、target vector 順序非依存性（25 件）、診断レジストリ構造化網羅（133 条件）、`steps.json` と実装計画の整合を維持する。
   - 共通機能（`observe`/`compare_state`）は `harness.py` へ、正規 JSON・SHA-256・`treeDigest` 計算は共通ユーティリティ（`canonical.py`）へ正規配置する。

2. **仕様文書全文 SHA-256 固定の構造化条件照合への簡素化**
   - `fixtures/conformance/diagnostic-coverage.json` における 17 仕様文書の全文バイト列 SHA-256 固定および `fixtures/conformance/targets/cases.json`（および `cases.schema.json`）の `contractSha256` による固定検証を廃止する。
   - `diagnostic-coverage.json` の `sources` は根拠文書パスの配列へ簡素化し、文書の実在性と `group["sources"]` の参照整合のみを検査する（戻り値 `sourceDocuments` は維持）。診断の意味の網羅監査は、`docs/03.詳細設計/00_共通契約/05_診断レジストリ.md` の構造化 9 列表（全 `conditionId`・重大度・状態・継続単位・回帰防止行）と `diagnostic-coverage.json` の 1 対 1 照合、`openIssues == []`、および `reviewStatus == "Passed"` により検証する（`tests/bitz-core/priority_closure.py` が参照する `semantic_coverage` / `openIssues` 契約を維持する）。
   - `targets/cases.json` はスキーマ検証、グラフ参照計算との一致、および入力順序非依存性により検証する。

3. **監査本体と単体試験の責務分離、正常時終了コード 0 化、および Gate A 判定の簡素化（ADR-077 `Decision` 2〜6 の改訂）**
   - 単一ファイル 17,050 行の `fixtures/test_conformance_audit.py` を廃止し、既存の `fixtures/conformance/test_{harness,runner,execution}.py` を含む監査基盤・harness・runner・オラクル・Gate A・実寸検証・性能/比較監査の単体試験を `fixtures/tests/test_*.py` へモジュール分割して統合する。実行は PEP 723 で固定依存を宣言した `fixtures/run_fixture_tests.py` 経由の `unittest discover` に統一する。
   - `fixtures/validate_conformance.py` は純粋なデータ・オラクル・仕様文書監査コマンドとし、全検査がエラー 0 件で通過した場合に **終了コード `0`**（`status: "Passed"`、`pending: []`）を返す。`--skip-self-tests` および `NotRun` の特例は廃止する。
   - `fixtures/certify_gate_a.py` は clean tree の `HEAD` から独立したクローンを 2 つ作り、双方で `validate_conformance.py` が終了コード `0` かつレポート JSON が完全一致すること、および `fixtures/run_fixture_tests.py` が終了コード `0` で通過することを判定して `gateA: "Allowed"` を返す。

4. **偽 Core の廃止と参照 harness 自己試験の一本化（ADR-052 `Decision` 5 の改訂）**
   - Core 1.0 実装前に設けた `fixtures/conformance/fake_core.py` と `fixtures/conformance/test_fake_core.py` を廃止する。
   - 参照 harness の正常通過・出力 1 箇所改変検出・正規化・副作用判定の自己試験は、`fixtures/tests/test_runner.py` へ一本化し、CI と Gate A 認定で毎回自動実行する。

5. **出力文言変更時の手順整合（ADR-062 `Decision` 3 の改訂）**
   - Core の出力文言変更時は、106 本の群別生成器・回帰試験の代わりに「Core の文言、適合 fixture の期待値、影響するオラクル・単体試験、Core の単体試験」を同じ PR で更新し、Core の変更と fixture の変更は引き続き別コミットとする。表記規則 §3.5 準拠・管理者承認・レビュー記録・Gate A 再認定・Gate B 再判定の要件は変更しない。

6. **副作用検証の強度維持と性能回帰比較の完全実装（`side-effects.json` 方式は §7 裁定で確定）**
   - `side-effects.json` の軽量化を行う場合も、実行前後の状態一致検証および `explicit-report` 19 件の新規レポート検証の制約は一切緩めない（ADR-051 `Decision` 4 遵守）。具体的な方式（案 1: 全件 `stateDigest` 統一［ADR-048 `Decision` 5 部分改訂］／案 2: `after` 重複削除のみ／案 3: 現行維持）は[提案39 §7](../../04.提案資料/39_適合fixture・検証基盤の再編設計.md#7-裁定事項利用者への確認項目) の利用者裁定で確定し、`accepted` 化時に採択方式へ一本化する。
   - `fixtures/performance/run_benchmarks.py` に `benchmark-plan.json` の既存 `regression` 規則に基づくベースライン回帰比較を実装し、`validate_benchmarks.py` の構造化エラー化・単体試験追加・`comparison/` 検証補完を行う（`tests/bitz-core/gate_c.py` の出力契約互換および ADR-049 の `tests → fixtures` 依存方向を遵守する）。

## Consequences

- `fixtures/` の Python コード規模が 140 本・68,808 行から約 32 本・7,500〜9,000 行（約 87〜89% 削減）へ縮小し、仕様・文言変更時の二重・四重修正が解消される。
- 監査と Gate A 認定の所要時間が約 12 分から 1〜2 分未満へ大幅に短縮され、2 クローン間の特例（`--skip-self-tests` / `NotRun`）と CI のインライン Python ラッパーが不要になる。
- 診断条件を変えない仕様書の誤字修正や非規範追記で監査・CI が壊れなくなり、真に診断条件・表構造が変わった場合のみ再レビューを求める運用へ整理される。
- 106 本の `*_fixtures.py` に含まれていた個別の Python リテラル検算を自動で再実行する層はなくなる。これは Core 1.0 が全 1,042 件の適合試験と Gate C を通過して確定済みであり、今後の変更は ADR-051 の規範文根拠・レビュー記録・汎用データ駆動監査・独立オラクル・Gate A/B 再認定で担保することで受容する。
- `04_適合fixture仕様.md`、`表記規則.md`、`用語集.md`、`12_Core-1.0実装計画.md`、`AGENTS.md`、`.github/workflows/ci.yml` を同期更新する必要がある。

## Alternatives

1. **106 本の `*_fixtures.py` を残したまま共通ヘルパー抽出と `test_conformance_audit.py` の分割のみ行う**: ADR 改訂を最小限に抑えられるが、約 43,800 行の二重正本（データと Python リテラルの重複）がそのまま残り、文言・仕様改訂時の保守負荷が解消しない。Core 1.0 確定後の長期保守性を重視し採らない。
2. **`fixtures/` を `evals/` 配下へ同時に移動する（提案34 論点8）**: 約 10,000 ファイルの移動と ADR-049・全認定記録の書き換えを伴い、`evals/skills/core/` との名称混同も招く。関心事を分離するため採らない（置き場は `fixtures/` のまま据え置く）。
3. **`diagnostic-coverage.json` の 17 文書全文 SHA-256 固定を維持する**: 過去 162 回中 92% が条件不変の空回りであり、今後の Core 1.1 設計・文書改訂のたびに不要な Gate A 再認定を発生させ続けるため採らない。

## Notes

- 現状の実測データ、106 本の機能分類、ターゲット構成、および 5 PR 移行計画の詳細は[提案39](../../04.提案資料/39_適合fixture・検証基盤の再編設計.md)を参照する。
- 本 ADR が利用者の承認により `accepted` となった時点で、[提案39 §7](../../04.提案資料/39_適合fixture・検証基盤の再編設計.md#7-裁定事項利用者への確認項目) の裁定結果（特に `side-effects.json` の採択方式）へ本文を一本化したうえで、[ADR-033](ADR-033_部分改訂ADRの記録規約.md) に従い [ADR-052](ADR-052_Gate-Bの実行と認定の構成を確定する.md)・[ADR-062](ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)・[ADR-077](ADR-077_Gate-Aの2つのチェックアウトの比較から監査の自己試験を外す.md)（および案 1 採択時は [ADR-048](ADR-048_適合fixtureの生成入力とGit構造の準備の処理を確定する.md)）の `Notes` と `Revision History` へ部分改訂の 3 点記録を反映する。

## Revision History

| Date | Summary | Reference |
|---|---|---|
| 2026-12-09 | 起票（`proposed`） | 提案39 |
