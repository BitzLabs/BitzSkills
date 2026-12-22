# TASK-045 PR #548 CI 実行ログ記録（pr-ci-log）

- **PR**: `https://github.com/BitzLabs/BitzSkills/pull/548`（`feat/plan-011-p2-doc-ci` → `main`）
- **通過 Run**: `51088286570`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51088286570`）
- **対象 headSha**: `b1d5aad4db3abb2777df9ba7a7a29022e6f385d5`
- **結論**: `success`（17 successful / 2 skipped［`仕様文書の軽量整合検査`・`Gate A 認定`］/ 0 failing / 0 cancelled）
- **権限**: `Contents: read`、`Metadata: read`（`Set up job` ログで確認）

## 1. 先行 Run（`51085833126`）での鮮度劣化検知の動作実証

- **Run**: `51085833126`（`headSha: bc07488a8245701544786d24b0f6f399de48d621`）
- `origin/main` 側に先行統合された `PLAN-010` / `REQ-014` / `TASK-042`〜`044` に対し、`core-unit` の新規手順 `自己適用 3 検査` が PR マージコミット上で `bitz check=0, bitz-sdd lint=0, bitz-sdd doc build --check=1`（`DOC-BUILD-STALE` および `DOC-CONFIG-UNCLASSIFIED: REQ-014`）を正確に検知してジョブを失敗させた。
- `origin/main`（`285a7e0c5`）を取り込み、`.spec/extensions/bitz-doc.yaml` の `skills` 章に `REQ-014` を追加（`9f90db6f6`）のうえ独立コミットで `bitz-sdd doc build` を再生成（`52b62474d`）し、`record verify`（`b1d5aad4d`）を push した結果、以下の Run `51088286570` で全チェックが通過した。

## 2. 通過 Run（`51088286570`）のジョブ一覧

| ジョブ名 | Job ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `157751229170` | `success` |
| Gate A 認定 | `157751233272` | `skipped` |
| Coreの単体試験と拡張機能の適合試験 | `157751373469` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `157751373510` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `157751373518` | `success` |
| スキル評価契約の監査 | `157751373567` | `success` |
| 適合fixtureの監査 | `157751373569` | `success` |
| bitz-sddの受入れ試験（通常） | `157751373576` | `success` |
| 適合試験の分割計画 | `157751373620` | `success` |
| 適合・監査基盤の単体試験 | `157751373654` | `success` |
| 仕様文書の軽量整合検査 | `157751376443` | `skipped` |
| 適合試験 1 / 分割 1〜5 | `157751466316` ほか 4 件 | `success` |
| Coreの適合試験 | `157752911091` | `success` |
| bitz-sddの単体試験と受入れのfixture | `157753942611` | `success` |
| Coreの単体試験 | `157754263531` | `success` |

## 3. `Coreの単体試験と拡張機能の適合試験`（Job `157751373469`）重要ログ抜粋

### `UnitRunner と配線の試験`

```text
2026-12-22T14:58:12.4969739Z Ran 231 tests in 40.557s
OK
```

### `自己適用 3 検査（bitz check / bitz-sdd lint / bitz-sdd doc build --check）`

```text
2026-12-22T14:58:23.7097956Z 起動の種類: pull_request、基準版: HEAD^1（345a06be387d02abfcd4fe75e89059a2cc743f9b）
2026-12-22T14:58:24.3205832Z {"schemaVersion": "1.0", "operation": "check", "status": "passed", "scope": "full", "workspace": {"id": "root", "path": "."}, "revision": {"base": "345a06be387d02abfcd4fe75e89059a2cc743f9b", "commit": "49eec2b7afd66d0e452999a537c4f3c9358a85bc", "dirty": false}, "checkedDocumentCount": 60, "checkedStatementCount": 120, "durationMs": 545, "diagnostics": []}
```

- `bitz-sdd lint --base 345a06be387d02abfcd4fe75e89059a2cc743f9b --format json`: `status: "passed_with_warnings"`（`PLAN-CHECK-CHANGED` warning のみ、`EXT-CORE-*` / `DOC-CONFIG-*` 診断 0 件）
- `bitz-sdd doc build --check --format json`: `status: "passed"`, `checkOnly: true`, `outputDir: "docs"`, `written: []`, `unchanged: 81 files`, `deleted: []`, `diagnostics: []`

### `ArchCheck と BranchCoverageCheck`（最後の手順）

```text
2026-12-22T14:58:27.7984401Z 起動の種類: pull_request、基準版: HEAD^1（345a06be387d02abfcd4fe75e89059a2cc743f9b）
2026-12-22T14:58:28.3081262Z ArchCheck: 違反 0 件、警告 0 件（基準版 345a06be387d）
2026-12-22T14:58:30.2497463Z Ran 340 tests in 1.641s
2026-12-22T14:58:30.2497714Z OK
2026-12-22T14:58:30.8087364Z Ran 17 tests in 0.149s
2026-12-22T14:58:30.8087713Z OK
2026-12-22T14:58:31.0382586Z BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません（基準版 345a06be387d）
```
