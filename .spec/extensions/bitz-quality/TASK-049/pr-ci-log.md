# TASK-049 PR #564 CI 実行ログ記録（pr-ci-log）

- **PR**: `https://github.com/BitzLabs/BitzSkills/pull/564`（`feat/plan-014-p2-tech-baseline` → `main`）
- **通過 Run**: `51219836863`（attempt 2、`https://github.com/BitzLabs/BitzSkills/actions/runs/51219836863`）
  - 備考: attempt 1 では 18 ジョブ中 17 ジョブが成功し、`bitz-githubの試験と構造の検査` のみ Git 背景自動メンテナンスによる一時的競合（`/tmp/bitz-github-.../work/.git/objects/maintenance.lock` 不在、`TASK-049` 無関係）で失敗。失敗ジョブのみ再実行した attempt 2 で全 18 ジョブ成功を確認した。
- **対象 headSha**: `d1d6ef77dc6b235ec1f444af218a20912bd9b146`
- **PR マージコミット**: `8cee39b2ba550f1c367c40976ea486f61ea92dfc`（基準版 `HEAD^1`: `9cf18ecc8c6a88485b9f63d114e07924d39df911`）
- **結論**: `success`（18 successful / 2 skipped［`仕様文書の軽量整合検査`・`Gate A 認定`］/ 0 failing / 0 cancelled）
- **権限**: `Contents: read`、`Metadata: read`（`Set up job` ログで確認）

## 1. 通過 Run（`51219836863` / attempt 2）のジョブ一覧

| ジョブ名 | Job ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158325799057` | `success` |
| Gate A 認定 | `158325723478` | `skipped` |
| 仕様文書の軽量整合検査 | `158325723971` | `skipped` |
| Coreの単体試験と拡張機能の適合試験 | `158325806639` | `success` |
| Coreの単体試験 | `158325783448` | `success` |
| bitz-githubの試験と構造の検査 | `158325721340` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `158325771994` | `success` |
| bitz-sddの受入れ試験（通常） | `158325790629` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158325775041` | `success` |
| bitz-sddの単体試験と受入れのfixture | `158325805566` | `success` |
| スキル評価契約の監査 | `158325784829` | `success` |
| 適合fixtureの監査 | `158325724479` | `success` |
| 適合・監査基盤の単体試験 | `158325796919` | `success` |
| 適合試験の分割計画 | `158325784303` | `success` |
| 適合試験 1 / 分割 1〜5 | `158325725993` ほか 4 件 | `success` |
| Coreの適合試験 | `158325776315` | `success` |

## 2. `Coreの単体試験と拡張機能の適合試験`（Job `158325806639`）重要ログ抜粋

### `UnitRunner と配線の試験`

```text
2026-12-23T01:40:52.5839459Z Ran 248 tests in 99.548s
2026-12-23T01:40:52.5839700Z OK
```

### `自己適用 3 検査（bitz check / bitz-sdd lint / bitz-sdd doc build --check）`

```text
2026-12-23T01:41:07.6276290Z 起動の種類: pull_request、基準版: HEAD^1（9cf18ecc8c6a88485b9f63d114e07924d39df911）
2026-12-23T01:41:08.4878171Z {"schemaVersion": "1.0", "operation": "check", "status": "passed", "scope": "full", "workspace": {"id": "root", "path": "."}, "revision": {"base": "9cf18ecc8c6a88485b9f63d114e07924d39df911", "commit": "8cee39b2ba550f1c367c40976ea486f61ea92dfc", "dirty": false}, "checkedDocumentCount": 96, "checkedStatementCount": 162, "durationMs": 776, "diagnostics": []}
```

- `bitz-sdd lint --base 9cf18ecc8c6a88485b9f63d114e07924d39df911 --format json`: `status: "passed_with_warnings"`（合計 34 件、`error` 0 件・`EXT-CORE-*` 0 件・用語集系 6 構造診断 0 件・`DOC-CONFIG-UNCLASSIFIED` 0 件・`LINK-BROKEN` 0 件）
  - `PLAN-CHECK-CHANGED`（`warning`）: 1 件（`.spec/plans/PLAN-014.md`: `TASK-049` の範囲の `.spec/extensions/bitz-doc.yaml`・`tests/tools/test_self_glossary_spec.py`・`tests/tools/test_self_tech_baseline_spec.py`）
  - `GLOSSARY-FORBID-TERM`（`warning`）: **計 33 件（すべて利用者承認済みの既知許容分のみ、英語初出括弧 9 件の誤爆 0 件）**
    - 既存既知許容（`PLAN-013` から継続）: **19 件**（`REQ-001` 2 件、`REQ-003` 1 件、`TASK-001` 1 件、`TECH-001` 15 件）
    - 新規移管 27 文書（`TECH-002`〜`TECH-028`、案 3A により `MS-002` 送り）: **14 件・6 語**
      - `.spec/technical/TECH-003.md`: L36 `強い依存`
      - `.spec/technical/TECH-006.md`: L51・L53 `強い依存`
      - `.spec/technical/TECH-011.md`: L160 `関係の型`、L1148・L1151・L1202 `修飾形式`
      - `.spec/technical/TECH-021.md`: L205・L206 `修飾形式`、L209 `Core操作`
      - `.spec/technical/TECH-023.md`: L102 `Git基準版`、L218 `強い依存`、L252 `共通結果`
      - `.spec/technical/TECH-025.md`: L197 `共通結果`
- `bitz-sdd doc build --check --format json`: `status: "passed"`, `checkOnly: true`, `outputDir: "docs"`, `written: []`, `unchanged: 127 files`（5 新設章 `book/core-*.md`・27 個別ページ `specs/TECH-002.md`〜`TECH-028.md`・`glossary.md` 含む、`book/unclassified.md` なし）, `deleted: []`, `diagnostics: []`

### `ArchCheck と BranchCoverageCheck`（最後の手順）

```text
2026-12-23T01:41:14.3688559Z 起動の種類: pull_request、基準版: HEAD^1（9cf18ecc8c6a88485b9f63d114e07924d39df911）
2026-12-23T01:41:14.9933195Z ArchCheck: 違反 0 件、警告 0 件（基準版 9cf18ecc8c6a）
2026-12-23T01:41:17.5355598Z Ran 340 tests in 2.164s
2026-12-23T01:41:17.5356000Z OK
2026-12-23T01:41:18.2261348Z Ran 17 tests in 0.185s
2026-12-23T01:41:18.2261732Z OK
2026-12-23T01:41:18.5117639Z BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません（基準版 9cf18ecc8c6a）
```
