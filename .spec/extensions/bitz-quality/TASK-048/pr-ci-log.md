# TASK-048 PR #556 CI 実行ログ記録（pr-ci-log）

- **PR**: `https://github.com/BitzLabs/BitzSkills/pull/556`（`feat/plan-013-p2-glossary-impl` → `main`）
- **通過 Run**: `51175222817`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51175222817`）
- **対象 headSha**: `7de35ec1950fc98ac5c80e7293fbe1ff06971c5d`
- **PR マージコミット**: `e1689896b9b2c602a536605096eb7f87d0980a05`（基準版 `HEAD^1`: `ae08481878bc6994e9ebe8d310f6da736f2a99ab`）
- **結論**: `success`（17 successful / 2 skipped［`仕様文書の軽量整合検査`・`Gate A 認定`］/ 0 failing / 0 cancelled）
- **権限**: `Contents: read`、`Metadata: read`（`Set up job` ログで確認）

## 1. 通過 Run（`51175222817`）のジョブ一覧

| ジョブ名 | Job ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158055137390` | `success` |
| Gate A 認定 | `158055140800` | `skipped` |
| Coreの単体試験と拡張機能の適合試験 | `158055248667` | `success` |
| スキル評価契約の監査 | `158055248798` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `158055248885` | `success` |
| 適合fixtureの監査 | `158055248889` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158055248911` | `success` |
| 適合・監査基盤の単体試験 | `158055248964` | `success` |
| bitz-sddの受入れ試験（通常） | `158055248972` | `success` |
| 適合試験の分割計画 | `158055249086` | `success` |
| 仕様文書の軽量整合検査 | `158055251769` | `skipped` |
| 適合試験 1 / 分割 1〜5 | `158055416193` ほか 4 件 | `success` |
| Coreの適合試験 | `158056167789` | `success` |
| bitz-sddの単体試験と受入れのfixture | `158057268349` | `success` |
| Coreの単体試験 | `158058118306` | `success` |

## 2. `Coreの単体試験と拡張機能の適合試験`（Job `158055248667`）重要ログ抜粋

### `UnitRunner と配線の試験`

```text
2026-12-22T21:35:50.9754974Z Ran 236 tests in 56.165s
2026-12-22T21:35:50.9755374Z OK
```

### `自己適用 3 検査（bitz check / bitz-sdd lint / bitz-sdd doc build --check）`

```text
2026-12-22T21:36:02.5142286Z 起動の種類: pull_request、基準版: HEAD^1（ae08481878bc6994e9ebe8d310f6da736f2a99ab）
2026-12-22T21:36:02.9323262Z {"schemaVersion": "1.0", "operation": "check", "status": "passed", "scope": "full", "workspace": {"id": "root", "path": "."}, "revision": {"base": "ae08481878bc6994e9ebe8d310f6da736f2a99ab", "commit": "e1689896b9b2c602a536605096eb7f87d0980a05", "dirty": false}, "checkedDocumentCount": 67, "checkedStatementCount": 157, "durationMs": 347, "diagnostics": []}
```

- `bitz-sdd lint --base ae08481878bc6994e9ebe8d310f6da736f2a99ab --format json`: `status: "passed_with_warnings"`（合計 20 件、`error` 0 件・`EXT-CORE-*` 0 件・`GLOSSARY-SCHEMA` / `GLOSSARY-ID-DUPLICATE` / `GLOSSARY-DEFINED-BY-*` / `GLOSSARY-RELATED-MISSING` / `GLOSSARY-FILE-UNKNOWN` 0 件・`DOC-CONFIG-UNCLASSIFIED` 0 件・`LINK-BROKEN` 0 件）
  - `PLAN-CHECK-CHANGED`（`warning`）: 1 件（`.spec/plans/PLAN-013.md`: `TASK-048` の範囲の `.spec/extensions/bitz-doc.yaml`・`tests/tools/test_self_glossary_spec.py`）
  - `GLOSSARY-FORBID-TERM`（`warning`）: **計 19 件（すべて利用者承認済みの既知許容 4 ファイルのみ、想定外の誤爆 0 件）**
    - `.spec/requirements/REQ-001-earsai-parser.md`: 2 件（L27・L30 `規範行` → `規範文`、`MS-002` で対応予定）
    - `.spec/requirements/REQ-003-report-safety.md`: 1 件（L12 `明示report` → `レポート`、`MS-002` で対応予定）
    - `.spec/tasks/TASK-001-report-safety.md`: 1 件（L14 `明示report` → `レポート`、完了済み TASK のため非目標）
    - `.spec/technical/TECH-001.md`: 15 件（L126 `binding`、L162 `選択ワークスペース`、L163 `Scanner`、L165 `binding`、L166 `鮮度切れ`、L167 `フィクスチャ`、L168 `ゴールデン`、L170 `Small Flow`、L171 `ケイパビリティ`、L174 `コンテキストバンドル`、L175 `マトリクス`、L176 `normalizer`、L177 `要求レベル`、L180 `Diagnostic台帳`、L185 `binding`。案 1A により歴史記録として許容）
- `bitz-sdd doc build --check --format json`: `status: "passed"`, `checkOnly: true`, `outputDir: "docs"`, `written: []`, `unchanged: 93 files`, `deleted: []`, `diagnostics: []`

### `ArchCheck と BranchCoverageCheck`（最後の手順）

```text
2026-12-22T21:36:06.1616070Z 起動の種類: pull_request、基準版: HEAD^1（ae08481878bc6994e9ebe8d310f6da736f2a99ab）
2026-12-22T21:36:06.6538999Z ArchCheck: 違反 0 件、警告 0 件（基準版 ae08481878bc）
2026-12-22T21:36:08.6020202Z Ran 340 tests in 1.640s
2026-12-22T21:36:08.6020517Z OK
2026-12-22T21:36:09.1587267Z Ran 17 tests in 0.149s
2026-12-22T21:36:09.1587573Z OK
2026-12-22T21:36:09.3802679Z BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません（基準版 ae08481878bc）
```
