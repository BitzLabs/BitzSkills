# TASK-054 PR #583 の CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/583`（`feat/plan-016-p2-adr-baseline` → `main`）
- 実行: `51599523803`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51599523803`）、起動の種類 `pull_request`
- 対象のコミット（`head_sha`）: `76c3cbce2c483194ee17598b15ddbfea25964bed`
- 結論: `success`（19件が成功、2件が省略。失敗と取消しは0件）
- 採った者: 司令塔。`gh` の読み取りだけで、ジョブの一覧と3つのジョブのログを、すべてのジョブが終わった後に取得した

## ジョブの一覧

「必須」は、記録の時に `main` のルールセットが求めていた6つである。

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `159484556705` | `success` |
| TASKの変更範囲との比較 | `159484557226` | `success` |
| Gate A 認定 | `159484559155` | `skipped` |
| 適合fixtureの監査（必須） | `159484649349` | `success` |
| bitz-githubの試験と構造の検査（必須） | `159484649414` | `success` |
| スキル評価契約の監査（必須） | `159484649418` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `159484649432` | `success` |
| Coreの単体試験と拡張機能の適合試験 | `159484649446` | `success` |
| bitz-sddの受入れ試験（通常） | `159484649468` | `success` |
| 適合試験の分割計画 | `159484649495` | `success` |
| 適合・監査基盤の単体試験 | `159484649563` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `159484649669` | `success` |
| 仕様文書の軽量整合検査 | `159484652532` | `skipped` |
| 適合試験 1 / 分割 2（予測 42秒） | `159484732183` | `success` |
| 適合試験 1 / 分割 5（予測 42秒） | `159484732203` | `success` |
| 適合試験 1 / 分割 1（予測 42秒） | `159484732209` | `success` |
| 適合試験 1 / 分割 4（予測 42秒） | `159484732231` | `success` |
| 適合試験 1 / 分割 3（予測 42秒） | `159484732351` | `success` |
| Coreの適合試験（必須） | `159485319262` | `success` |
| bitz-sddの単体試験と受入れのfixture（必須） | `159485939954` | `success` |
| Coreの単体試験（必須） | `159488382658` | `success` |

省略の2件は、`.spec/` と生成した `docs/` だけの変更で動く軽量の検査と、`main` への push などで動く認定である。

## 自己適用の3検査（ジョブ `159484649446`）

```text
2026-12-24T13:57:48.2577944Z HEAD is now at fc545dadf Merge 76c3cbce2c483194ee17598b15ddbfea25964bed into f453372f4fffe2c4cbd263fa8877b6ab625cd1ad
起動の種類: pull_request、基準版: HEAD^1（f453372f4fffe2c4cbd263fa8877b6ab625cd1ad）
```

ログの JSON を読んで数えた結果は次のとおり。

| 検査 | 結果 |
|---|---|
| `bitz check --full` | `passed`、診断0件 |
| `bitz-sdd lint` | `passed_with_warnings`、エラー0件、警告70件（`GLOSSARY-FORBID-TERM` 56、`ADR-SIZE` 12、`PLAN-CHECK-CHANGED` 1、`TASK-SIZE` 1） |
| `bitz-sdd doc build --check` | `passed`、書込み0件、削除0件 |

## 既知許容警告の棚卸し

`path` が `.spec/decisions/` の警告は、`GLOSSARY-FORBID-TERM` 23件と `ADR-SIZE` 12件だけで、REQ-024 AC-04 の件数と一致した。

## ほかの検査

- 適合 fixture の監査（ジョブ `159484649349`）: `"status": "Passed"`
- `ArchCheck: 違反 0 件、警告 0 件（基準版 f453372f4fff）`
- `BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません（基準版 f453372f4fff）`

- 必須でないジョブ `task-scope`（`159484557226`、TASK の変更範囲との比較）: 比べることができ、成功した

## 前の版の CI

| 対象 | 実行 | 結果 |
|---|---|---|
| `ba127f82a` | `51523751041` | `success` |
| `142f0600a` | なし | `main` との競合により動かなかった。`main` を取り込んで解消した |
| `b6230fc70` | `51580481928` | `success` |
| `702708579` | `51581930758` | `success` |
