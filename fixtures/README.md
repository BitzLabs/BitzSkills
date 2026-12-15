# Core 1.0 検証基盤・fixture（`fixtures/`）

本ディレクトリは、Bitz Core 1.0（CLI `bitz`）に対する **適合 fixture・参照 harness・監査基盤・性能 fixture・比較タスク** を所有する。Core 本体の実装（`plugins/bitz-core/`）には依存せず、`bitz` をインポートしない（[ADR-049](../docs/02.設計書/10_決定記録/ADR-049_Coreのソースの配置と試験の構成を確定する.md)）。

検証環境: **CPython 3.12 以上** と Git（2.30 以上）を備えた Linux／macOS（POSIX。実行スクリプトはすべて PEP 723 メタデータ付き）。

---

## fixture の追加先

何を検証するかで追加先を選ぶ。パスはリポジトリのルートを基準に示す。

| 検証すること | 追加先 | 追加するもの |
|---|---|---|
| Core の CLI が仕様を満たすか | [`fixtures/conformance/`](conformance/README.md) | 適合ケースの入力と期待値。性能測定と比較タスクの置き場は次節を参照 |
| `bitz-sdd` のコマンドが仕様を満たすか | [`tests/bitz-sdd/fixtures/`](../tests/bitz-sdd/fixtures/README.md) | ID ごとに `manifest.json`、`expected.json`、各段のファイル |
| 品質管理スキルが適切に計画・レビューできるか | [`evals/skills/quality/fixtures/`](../evals/skills/quality/fixtures/) | [評価ケース](../evals/skills/quality/README.md)で使う合成ワークスペースと差分の比較元 |

たとえば、`bitz-sdd` が Core を呼び出すケースでも、判定するのが `bitz-sdd` の出力やファイル変更なら SDD の受入れ試験に置く。
[SDD の fixture 仕様](../plugins/bitz-sdd/spec/03_fixtureの形式.md)に従い、パスの検査や Git の操作などは [Core の参照 harness](conformance/harness.py) の関数を共有する。

## 1. ディレクトリ構成

| パス | 役割 | 詳細 |
|---|---|---|
| [`conformance/`](conformance/) | 適合 fixture 全 **1,070 件**（Step 1〜5 対象 1,042 件＋手動実寸上限 28 件）、参照 harness、汎用データ駆動監査、独立オラクル、レビュー記録 | [conformance/README.md](conformance/README.md) |
| [`tests/`](tests/) | 監査基盤・参照 harness・ランナー・オラクル・Gate A・実寸上限・性能/比較監査の単体試験（`test_*.py`） | `uv run fixtures/run_fixture_tests.py` |
| [`performance/`](performance/) | 決定論的な性能データセット、環境定義、測定計画、受入済みベースライン、回帰比較ランナー（`run_benchmarks.py`） | [performance/README.md](performance/README.md) |
| [`comparison/`](comparison/) | 仕様記述・レビュー効果の比較タスク固定資産（[ADR-058](../docs/02.設計書/10_決定記録/ADR-058_Gate-Cから比較タスクの実測を外す.md) により実測は任意の研究扱い） | [comparison/README.md](comparison/README.md) |

---

## 2. トップレベルコマンド一覧

すべてのコマンドはリポジトリのルートから `uv run` で実行する。

| コマンド | 目的 | Core 実行 |
|---|---|---|
| `uv run fixtures/validate_conformance.py` | 仕様文書リンク・スキーマ・EBNF・matrix・診断網羅・全 1,070 件の汎用監査・Git 実行ビット・性能/比較監査・`steps.json` の一括監査（正常時は `exit 0`、`pending: []`）。`--jobs N` や `--check <検査名>` を指定可能 | なし |
| `uv run fixtures/run_fixture_tests.py` | `fixtures/tests/test_*.py` の単体試験を一括実行（`unittest discover`） | なし |
| `uv run fixtures/certify_gate_a.py` | **Gate A 認定**（clean tree の `HEAD` から独立 2 クローンを作り、監査の一致と単体試験通過を検証） | なし |
| `uv run fixtures/run_conformance.py --core plugins/bitz-core --step 5` | Core に対する適合試験の実行（`--fixture ID`、`--shards`/`--shard`、`--suite scale` 等を指定可能） | あり |
| `uv run fixtures/plan_conformance.py` | CI の適合試験 5 分割 matrix と予測時間の生成 | なし |
| `uv run fixtures/validate_benchmarks.py` | `performance/` のデータセット・ベースラインと `comparison/` 固定資産の構造化監査 | なし |
| `uv run fixtures/validate_scale.py` | 実寸上限（生成 fixture 28 件）の手動監査（[ADR-076](../docs/02.設計書/10_決定記録/ADR-076_上限の値を設定で小さくできるようにし、実寸の上限の検証を手動にする.md)） | なし |

---

## 3. Gate A 認定（仕様・fixture 側の品質と再現性）

`uv run fixtures/certify_gate_a.py` は、Core を実行せず（`coreExecution: "Not run"`）、仕様文書・適合 fixture・監査基盤そのものの整合性と再現性を認定する（[ADR-094](../docs/02.設計書/10_決定記録/ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md)）。

1. 作業ツリーが clean（未コミット変更・未追跡ファイル 0 件）であることを確認する。
2. `HEAD` から一時ディレクトリへ独立した Git クローンを **2 つ** 作成する。
3. 各クローンで `validate_conformance.py` と `run_fixture_tests.py` を実行する。
4. 2 クローン双方で監査が `exit 0`・`status: "Passed"`・エラー 0 件・`pending: []` かつ **レポート JSON の SHA-256 が完全一致** し、単体試験も `exit 0` であれば `gateA: "Allowed"` を返す。

### Gate A / B / C の役割分担

- **Gate A**（本ディレクトリ）: 仕様・適合 fixture・監査基盤の整合と決定論的再現性（Core 未実行）。
- **Gate B**（`tests/bitz-core/certify_gate_b.py`）: Core 実装が Step 1〜N の適合 fixture を独立 2 組で全件通過すること。
- **Gate C**（`tests/bitz-core/certify_gate_c.py`）: 基準環境＋下限環境での性能予算・P0/P1 閉包・実寸上限検証を含む最終リリース品質。

---

## 4. 変更時の基本ルール

- fixture の期待値は仕様文書（`docs/`）だけを根拠に決め、Core の実装から逆算しない（[ADR-049](../docs/02.設計書/10_決定記録/ADR-049_Coreのソースの配置と試験の構成を確定する.md)）。
- fixture を変更したら `validate_conformance.py`・`run_fixture_tests.py` を確認し、clean tree で **Gate A を再認定** する（[ADR-051](../docs/02.設計書/10_決定記録/ADR-051_適合fixtureの変更手続きを確定する.md)）。
- fixture の変更と Core 実装の変更は別コミットにする（[AGENTS.md](../AGENTS.md)）。
- 詳細な仕様と再編の経緯は [適合fixture仕様](../docs/03.詳細設計/00_共通契約/04_適合fixture仕様.md) および [提案 39](../docs/04.提案資料/39_適合fixture・検証基盤の再編設計.md) を参照する。
