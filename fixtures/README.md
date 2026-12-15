# 検証基盤・fixture 一覧（`fixtures/`）

本ディレクトリは、リポジトリ全体の **fixture データと監査・実行基盤** を系統別に集約して所有する（[ADR-049](../docs/02.設計書/10_決定記録/ADR-049_Coreのソースの配置と試験の構成を確定する.md)・[ADR-098](../docs/02.設計書/10_決定記録/ADR-098_全fixtureと確認コマンドをfixtures配下へ統合する.md)）。
いずれの系統も実装パッケージ（`bitz` / `bitz_sdd`）をインポートせず、仕様と契約スキーマだけを根拠とする。

検証環境: **CPython 3.12 以上** と Git（2.30 以上）を備えた Linux／macOS（POSIX。実行スクリプトはすべて PEP 723 メタデータ付き）。

---

## 1. ディレクトリ構成と追加先

何を検証するかで追加先を選ぶ。

| 系統 | パス | 役割 | 詳細 |
|---|---|---|---|
| **Core 1.0** | [`core/`](core/README.md) | Core CLI（`bitz`）の適合 fixture（1,070 件）、性能データセット、比較タスク、参照 harness、Gate A 認定 | [core/README.md](core/README.md) |
| **`bitz-sdd`** | [`bitz-sdd/`](bitz-sdd/cases/README.md) | `bitz-sdd` の受入れ fixture（`cases/`）、監査・実行・独立計算・道具試験 | [bitz-sdd/cases/README.md](bitz-sdd/cases/README.md) |
| **品質管理スキル** | [`quality/`](quality/) | 品質管理スキル評価（`evals/skills/quality/`）で使う合成ワークスペースと差分の比較元、静的監査 | [evals/skills/quality/README.md](../evals/skills/quality/README.md) |

---

## 2. 共通確認コマンド（トップレベル入口）

リポジトリのルートから `uv run` で全系統の監査・道具試験を一括実行できる。

| コマンド | 目的 | 実装実行 |
|---|---|---|
| `uv run fixtures/validate_all.py` | `core`・`bitz-sdd`・`quality` 全系統の読取り専用静的監査を一括実行（`--target {all,core,bitz-sdd,quality}`、`--jobs N` 対応） | なし |
| `uv run fixtures/run_fixture_tests.py` | `core/tests/` と `bitz-sdd/tests/` の道具単体試験を一括実行（`--target {all,core,bitz-sdd}`、`-v` 対応） | なし |

---

## 3. 系統別の主な確認コマンド

| 系統 | コマンド | 目的 |
|---|---|---|
| Core | `uv run fixtures/core/validate_conformance.py` | Core 適合 fixture・仕様文書・診断網羅・性能/比較の監査 |
| Core | `uv run fixtures/core/run_fixture_tests.py` | Core 検証基盤の単体試験（Gate A 対象） |
| Core | `uv run fixtures/core/certify_gate_a.py` | Gate A 認定（clean tree 必須） |
| Core | `uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step 5` | Core 適合試験の実行 |
| Core | `uv run fixtures/core/validate_benchmarks.py` | 性能ベースライン・比較タスクの構造化監査 |
| Core | `uv run fixtures/core/validate_scale.py` | 実寸上限（生成 fixture 28 件）の手動監査 |
| `bitz-sdd` | `uv run fixtures/bitz-sdd/validate_fixtures.py` | `bitz-sdd` fixture の形・網羅・独立計算の監査 |
| `bitz-sdd` | `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6` | `bitz-sdd` CLI による受入れ fixture の実行 |
| `bitz-sdd` | `uv run fixtures/bitz-sdd/plan_reference.py` | PLAN 評価の独立計算照合 |
| 品質管理スキル | `uv run fixtures/quality/validate_fixtures.py` | 合成ワークスペースの静的整合性監査 |
