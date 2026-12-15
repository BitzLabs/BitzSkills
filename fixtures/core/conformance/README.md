# Core 1.0 適合 fixture・検証基盤

本ディレクトリは、Bitz Core 1.0 の適合試験（全 **1,070 件**：Step 1〜5 対象 **1,042 件**［`single/` 636 件・`multi/` 406 件］＋手動実寸上限 **28 件**［`multi/` 28 件］）の入力・期待値・参照 harness・監査基盤を所有する。Core 本体（`plugins/bitz-core/`）には依存せず、`bitz` をインポートしない（[ADR-049](../../../docs/02.設計書/10_決定記録/ADR-049_Coreのソースの配置と試験の構成を確定する.md)）。

検証環境: **CPython 3.12 以上**と Git（2.30 以上）がある Linux／POSIX（[ADR-053](../../../docs/02.設計書/10_決定記録/ADR-053_CPythonの下限を3.12へ引き上げる.md)・[ADR-055](../../../docs/02.設計書/10_決定記録/ADR-055_Core-1.0の対象OSをPOSIXに限定する.md)）。

---

## 1. 主なコマンド

### 適合 fixture の監査（Core 実行なし）

```sh
uv run fixtures/core/validate_conformance.py
```

公開 JSON 例、スキーマ、EBNF、matrix、診断レジストリの構造化網羅（[diagnostic-coverage.json](diagnostic-coverage.json)）、仕様文書間リンク、表記規則 §8.4 照合、target vector、全 1,070 件の汎用データ駆動監査（隔離 2 回準備・`stateDigest` 照合・独立オラクル）、Git 実行ビット、性能・比較監査、`steps.json` 整合を検査する（[ADR-094](../../../docs/02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md)）。全項目がエラー 0 件で通過した場合に **終了コード `0`**（`status: "Passed"`, `pending: []`）を返す。

開発時の部分確認には `--check <検査名>` や `--jobs <並列数>` を利用できる（`--help` 参照）。

### 監査・harness 基盤の単体試験

```sh
uv run fixtures/core/run_fixture_tests.py
```

`fixtures/core/tests/` 配下の単体試験（汎用監査・`frontmatter.schema.json` 反例・harness・runner・オラクル・Gate A・実寸上限・性能/比較監査）を一括実行する。

### Gate A 認定

```sh
uv run fixtures/core/certify_gate_a.py
```

clean な作業ツリーの `HEAD` から独立したクローンを 2 つ作り、双方で `validate_conformance.py`（終了コード `0`・エラー 0 件・レポート JSON 完全一致）および `run_fixture_tests.py`（終了コード `0`）が通過した場合に `gateA: "Allowed"`（終了コード `0`）を返す。

### 適合試験の実行（Core 実行あり）

```sh
uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step 5
uv run fixtures/core/run_conformance.py --core plugins/bitz-core --fixture SINGLE-001 --fixture SINGLE-042 --progress
uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step 5 --shards 5 --shard 1 \
  --progress --output <result.json> --timings <timings.json>
```

- `--step N` の `full`（既定）と `standard` は Step 1〜N の完了 fixture（1,042 件）を実行し、`manual`（28 件）を含まない。
- 関連 fixture だけを試す場合は `--fixture ID` を反復指定する。
- CI は [ADR-056](../../../docs/02.設計書/10_決定記録/ADR-056_適合試験の分割実行とCIのGate-B集約を確定する.md)・[ADR-069](../../../docs/02.設計書/10_決定記録/ADR-069_適合試験のCIをdigestで固定したコンテナで実行する.md)・[ADR-088](../../../docs/02.設計書/10_決定記録/ADR-088_適合試験のCIの分割の数を5に改める.md) に従い、PR では独立 1 組、`main`・週次・手動では独立 2 組の **5 分割（分割 1〜5）** を digest 固定コンテナで実行し、`tests/bitz-core/ci_gate_b.py collect` で全件網羅と一致を判定する。

### 実寸上限の手動検証（ADR-076）

```sh
uv run fixtures/core/validate_scale.py
uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step 5 --suite scale
```

実寸の上限 fixture（`MULTI-020-*`、`MULTI-021-*`、`MULTI-041-*` の 28 件）は `steps.json` の `manual` に置き、Gate A・Gate B・CI の認定対象外とする。Gate C 最終集約の前に確定コミットで 1 回手動実行し、結果を `tests/bitz-core/Gate-C認定記録.md` へ残す（[適合fixture仕様 §3.4](../../../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md#34-生成入力)）。

---

## 2. ディレクトリ構成

| パス | 役割 |
|---|---|
| `single/`・`multi/` | 適合 fixture データ（`single/` 636 件・`multi/` 434 件、計 1,070 件）。各ケースは `manifest.json`・`side-effects.json`（`stateDigest` 形式）・`repo/`（または `dataset.json`）・`expected/` 等を持つ |
| `audit.py`・`scale_audit.py`・`canonical.py` | 汎用データ駆動監査、生成上限 28 件の縮小監査・実寸照合、正規 JSON・SHA-256 共通計算 |
| `harness.py`・`runner.py`・`package_check.py` | 隔離リポジトリ準備・状態観測（`observe`/`compare_state`）、Core 実行・出力正規化・差分比較、`runner: package` 参照実装 |
| `selection.py`・`reports.py`・`timing.py`・`step_assignment.py` | Step 選択・LPT 5 分割、分割結果集約、計時、`steps.json` と実装計画の整合検証 |
| `digest_reference.py`・`digest_crosscheck.py`・`multi_reference.py`・`multi_crosscheck.py`・`closure_reference.py`・`markdown_reference.py`・`parser_expectations.py`・`multi_generator.py` | Core 非依存の独立オラクルおよび生成器 |
| `diagnostic_coverage.py`・`diagnostic-coverage.json` | 診断レジストリ（`05_診断レジストリ.md`）の構造化 9 列表との 1 対 1 網羅および根拠文書実在性の監査 |
| `targets/`・`target_vectors.py` | target vector（25 ケース）の参照計算・順序非依存性検証（[targets/README.md](targets/README.md)） |
| `reviews/single/`・`reviews/multi/` | 各 fixture 群のレビュー記録（単一 58 本・複合 35 本、計 93 本） |
| [Coreの出力文言のレビュー記録.md](Coreの出力文言のレビュー記録.md) | Core 出力文言の承認済み対応表（[ADR-062](../../../docs/02.設計書/10_決定記録/ADR-062_Coreの出力文言の規範と適合fixtureの期待値の扱いを確定する.md)） |
| [診断の意味の網羅のレビュー.md](診断の意味の網羅のレビュー.md) | 診断の意味の網羅レビュー記録 |
| [適合fixture検証記録.md](適合fixture検証記録.md) | Gate A 認定・適合 fixture 検証の履歴記録 |

---

## 3. matrix・fixture の変更手順

Gate A 認定後に matrix や fixture を変更する場合は、[適合fixture仕様 §1.1](../../../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md#11-matrixとfixtureの変更) および [ADR-051](../../../docs/02.設計書/10_決定記録/ADR-051_適合fixtureの変更手続きを確定する.md) に従う。

1. 期待値の根拠は規範文のみとし、Core の観測出力に合わせない。期待値の訂正・削除・緩和には人間の管理者の明示承認を要する。
2. fixture の変更と Core 実装の変更は別コミットにする。
3. `uv run fixtures/core/validate_conformance.py` と `uv run fixtures/core/run_fixture_tests.py` を通し、`uv run fixtures/core/certify_gate_a.py` で Gate A を再認定する。
4. 診断レジストリの条件や意味が変わる場合は、`diagnostic-coverage.json` を再レビューして更新する。
