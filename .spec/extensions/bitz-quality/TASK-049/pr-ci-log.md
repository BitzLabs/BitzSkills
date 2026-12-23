# TASK-049 PR #564 CI 実行ログ記録（pr-ci-log）

- **PR**: `https://github.com/BitzLabs/BitzSkills/pull/564`（`feat/plan-014-p2-tech-baseline` → `main`）
- **最新通過 Run（`origin/main` `bcf390c2c` マージ後）**: `51258979518`（attempt 1、`https://github.com/BitzLabs/BitzSkills/actions/runs/51258979518`）
  - 備考: マージ前の Run `51219836863`（`d1d6ef77d`、基準版 `9cf18ecc8`）も attempt 2 で全 18 ジョブ成功。その後 `origin/main` の先行更新（`bcf390c2c`、PR #561・#565）を取り込んで `docs/` 競合を `doc build` で解消（`ba6744944`）・`record verify TASK-049` 再採取（`7c14a9437`）し、本 Run `51258979518`（attempt 1）で全 18 ジョブが初回成功した。
- **対象 headSha**: `7c14a9437a7428896511ab22f9d3a460e4d6771f`
- **PR マージコミット**: `eff07caf0afe918f91462271ee83f634d04b0b01`（基準版 `HEAD^1`: `bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f`）
- **結論**: `success`（18 successful / 2 skipped［`仕様文書の軽量整合検査`・`Gate A 認定`］/ 0 failing / 0 cancelled）
- **権限**: `Contents: read`、`Metadata: read`（`Set up job` ログで確認）

## 1. 通過 Run（`51258979518` / attempt 1）のジョブ一覧

| ジョブ名 | Job ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158336249713` | `success` |
| Gate A 認定 | `158336252601` | `skipped` |
| 仕様文書の軽量整合検査 | `158336360732` | `skipped` |
| Coreの単体試験と拡張機能の適合試験 | `158336357483` | `success` |
| Coreの単体試験 | `158338603151` | `success` |
| bitz-githubの試験と構造の検査 | `158336357665` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `158336357534` | `success` |
| bitz-sddの受入れ試験（通常） | `158336357695` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158336357786` | `success` |
| bitz-sddの単体試験と受入れのfixture | `158337690894` | `success` |
| スキル評価契約の監査 | `158336357607` | `success` |
| 適合fixtureの監査 | `158336357590` | `success` |
| 適合・監査基盤の単体試験 | `158336357626` | `success` |
| 適合試験の分割計画 | `158336357712` | `success` |
| 適合試験 1 / 分割 1〜5 | `158336458663` ほか 4 件 | `success` |
| Coreの適合試験 | `158337045040` | `success` |

## 2. `Coreの単体試験と拡張機能の適合試験`（Job `158336357483`）重要ログ抜粋

### `UnitRunner と配線の試験`

```text
2026-12-23T05:48:40.4162420Z Ran 248 tests in 78.602s
2026-12-23T05:48:40.4162800Z OK
```

### `自己適用 3 検査（bitz check / bitz-sdd lint / bitz-sdd doc build --check）`

```text
2026-12-23T05:48:51.9480032Z 起動の種類: pull_request、基準版: HEAD^1（bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f）
2026-12-23T05:48:52.7195164Z {"schemaVersion": "1.0", "operation": "check", "status": "passed", "scope": "full", "workspace": {"id": "root", "path": "."}, "revision": {"base": "bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f", "commit": "eff07caf0afe918f91462271ee83f634d04b0b01", "dirty": false}, "checkedDocumentCount": 104, "checkedStatementCount": 225, "durationMs": 697, "diagnostics": []}
```

- `bitz-sdd lint --base bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f --format json`: `status: "passed_with_warnings"`（合計 34 件、`error` 0 件・`EXT-CORE-*` 0 件・用語集系 6 構造診断 0 件・`DOC-CONFIG-UNCLASSIFIED` 0 件・`LINK-BROKEN` 0 件）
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
- `bitz-sdd doc build --check --format json`: `status: "passed"`, `checkOnly: true`, `outputDir: "docs"`, `written: []`, `unchanged: 137 files`（5 新設章 `book/core-*.md`・27 個別ページ `specs/TECH-002.md`〜`TECH-028.md`・`glossary.md`・`origin/main` の `PLAN-015` / `REQ-020`〜`REQ-023` 含む、`book/unclassified.md` なし）, `deleted: []`, `diagnostics: []`

### `ArchCheck と BranchCoverageCheck`（最後の手順）

```text
2026-12-23T05:48:57.7310865Z 起動の種類: pull_request、基準版: HEAD^1（bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f）
2026-12-23T05:48:58.2275848Z ArchCheck: 違反 0 件、警告 0 件（基準版 bcf390c2ccf6）
2026-12-23T05:49:00.1804850Z Ran 340 tests in 1.644s
2026-12-23T05:49:00.1805100Z OK
2026-12-23T05:49:00.7324746Z Ran 17 tests in 0.147s
2026-12-23T05:49:00.7325041Z OK
2026-12-23T05:49:00.9621872Z BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません（基準版 bcf390c2ccf6）
```
