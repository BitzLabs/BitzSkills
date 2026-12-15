---
id: ADR-099
title: 全fixtureと確認コマンドをfixtures配下へ統合する
status: accepted
relations:
  requires:
    - ADR-033
    - ADR-049
    - ADR-091
    - ADR-094
---

# ADR-099 全fixtureと確認コマンドをfixtures配下へ統合する

## Context

これまでリポジトリ内の fixture とその確認スクリプトは、次の 3 箇所に分かれて配置されていた。

1. `fixtures/`: Core 1.0 の適合・性能・比較 fixture と監査・実行・Gate A 認定コマンド（[ADR-049](ADR-049_Coreのソースの配置と試験の構成を確定する.md)・[ADR-094](ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md)）
2. `tests/bitz-sdd/`: `bitz-sdd` の受入れ fixture（`fixtures/`）および監査・実行・独立計算・道具の試験（[ADR-091](ADR-091_SDDの拡張をbitz-sddで始め最初にnoteの検査を実装する.md) Decision 4）
3. `evals/skills/quality/fixtures/`: 品質管理スキル評価で使う合成ワークスペースと比較元ファイル

この分散により、fixture の置き場や監査・道具試験の入口を横断して把握しづらく、Core 以外の系統で共通の確認コマンドから一括検証できなかった。

## Decision

[ADR-049](ADR-049_Coreのソースの配置と試験の構成を確定する.md)（Decision 5・6）、[ADR-091](ADR-091_SDDの拡張をbitz-sddで始め最初にnoteの検査を実装する.md)（Decision 4）、[ADR-094](ADR-094_適合fixtureの監査基盤を汎用データ駆動へ再編し仕様文書の全文SHA-256固定を簡素化する.md) の配置と入口を、次のとおり部分改訂する。

1. **系統別ディレクトリ構成**: すべての fixture とその監査・実行道具を `fixtures/` 配下へ統合する。

   ```text
   fixtures/
   ├── README.md                    # 全体案内・コマンド一覧
   ├── validate_all.py              # 全系統の読取り専用静的監査を一括実行する統一入口
   ├── run_fixture_tests.py         # 全系統の道具単体試験を一括実行する統一入口
   ├── core/                        # Core 1.0（旧 fixtures/ 直下）
   │   ├── conformance/
   │   ├── environment/
   │   ├── performance/
   │   ├── comparison/
   │   ├── tests/
   │   ├── validate_conformance.py
   │   ├── certify_gate_a.py
   │   ├── run_conformance.py
   │   ├── plan_conformance.py
   │   ├── run_fixture_tests.py
   │   ├── validate_benchmarks.py
   │   └── validate_scale.py
   ├── bitz-sdd/                    # bitz-sdd（旧 tests/bitz-sdd/ の fixture 群）
   │   ├── cases/                   # 旧 tests/bitz-sdd/fixtures/
   │   ├── tests/
   │   │   └── test_fixture_tools.py
   │   ├── validate_fixtures.py
   │   ├── run_fixtures.py
   │   └── plan_reference.py
   └── quality/                     # 品質管理スキル評価（旧 evals/skills/quality/fixtures/）
       ├── validate_fixtures.py     # 読取り専用静的監査
       └── <各ワークスペース・bases/>
   ```

2. **共通の確認入口**:
   - `uv run fixtures/validate_all.py`: `core`・`bitz-sdd`・`quality` の各静的監査を一括実行する（`--target` で個別実行可）。いずれも実装（`bitz` / `bitz-sdd` / モデル）を起動しない。
   - `uv run fixtures/run_fixture_tests.py`: `fixtures/core/tests/` と `fixtures/bitz-sdd/tests/` の単体試験を一括実行する（`--target` で個別実行可）。
   - Gate A 認定は `uv run fixtures/core/certify_gate_a.py` とし、独立 2 クローンで `fixtures/core/validate_conformance.py` と `fixtures/core/run_fixture_tests.py` を検証する（Core の認定範囲は維持）。

3. **参照の向きと非依存原則（ADR-049 Decision 6 の補足）**:
   - `fixtures/` 配下のコードは引き続き実装パッケージ（`bitz` / `bitz_sdd`）をインポートせず、`tests/` を参照しない。
   - `fixtures/bitz-sdd/` は契約スキーマ正本として `plugins/bitz-sdd/schemas/` と `plugins/bitz-quality/schemas/` を読み取り専用で参照し、CLI 実行時は引数で対象コマンドを受け取る。
   - `fixtures/quality/validate_fixtures.py` は `evals/skills/quality/` のケース・プロトコル JSON を読み取り専用で参照し、参照先の実在と安全制約（シンボリックリンク・`.git` 不在）を検査する。
   - `evals/skills/quality/preflight.py` はプロトコル JSON 内の `"fixtures/..."` 表記を `fixtures/quality/` へ解決することで、過去の承認済み `*-protocol.json` / `*-approval.json` の `protocolSha256` を変更せずに維持する。

## Consequences

- すべての fixture データと監査・道具試験が `fixtures/` に集約され、`validate_all.py` と `run_fixture_tests.py` で一括確認できる。
- `tests/bitz-sdd/` は `bitz-sdd` の実装単体試験のみを持つ構成へ整理される。
- Core 側のスクリプトパスが変わるため、CI（`.github/workflows/ci.yml`）、Gate B/C 認定スクリプト、`AGENTS.md`、関連 README を同時に更新し、Gate A を再認定する。

## Revision History

| Date | Summary | Reference |
|---|---|---|
| 2026-12-15 | 起票（`proposed`） | ADR-049・091・094 |
| 2026-12-16 | 利用者の承認により`accepted`へ変更 | — |
