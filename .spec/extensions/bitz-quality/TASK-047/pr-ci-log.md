# TASK-047 PR #557 の CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/557`（`feat/github-setup-check` → `main`）
- 実行: `51197698615`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51197698615`）、試行1回目、起動の種類 `pull_request`
- 対象のコミット（`head_sha`）: `17d8c9a7326960a3f352f413ce7916da35bd6c03`
- 結論: `success`（18件が成功、2件が省略。失敗と取消しは0件）
- 読み方: `gh api` の GET だけで、実行、ジョブの一覧、2つのジョブのログを、ほかの検分の後に取得した

## ジョブの一覧

「必須」は、`main` のルールセットが求めるチェックである。専用のジョブは必須に含まれない。

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158132564806` | `success` |
| Gate A 認定 | `158132567532` | `skipped` |
| 適合・監査基盤の単体試験 | `158132713339` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158132713365` | `success` |
| 適合fixtureの監査（必須） | `158132713416` | `success` |
| Coreの単体試験と拡張機能の適合試験 | `158132713454` | `success` |
| 適合試験の分割計画 | `158132713460` | `success` |
| スキル評価契約の監査 | `158132713470` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `158132713493` | `success` |
| bitz-githubの試験と構造の検査（専用のジョブ） | `158132713521` | `success` |
| bitz-sddの受入れ試験（通常） | `158132713564` | `success` |
| 仕様文書の軽量整合検査 | `158132715945` | `skipped` |
| 適合試験 1 / 分割 4（予測 42秒） | `158132817939` | `success` |
| 適合試験 1 / 分割 5（予測 42秒） | `158132818035` | `success` |
| 適合試験 1 / 分割 2（予測 42秒） | `158132818043` | `success` |
| 適合試験 1 / 分割 3（予測 42秒） | `158132818158` | `success` |
| 適合試験 1 / 分割 1（予測 42秒） | `158132818233` | `success` |
| Coreの適合試験（必須） | `158133501346` | `success` |
| bitz-sddの単体試験と受入れのfixture | `158134682193` | `success` |
| Coreの単体試験（必須） | `158135644915` | `success` |

省略の2件は、`.spec/` と生成した `docs/` だけの変更で動く軽量の検査と、`main` への push などで動く認定で、この PR では動かない。

## 専用のジョブのログの抜粋（`158132713521`）

```text
2026-12-22T23:28:04.8231096Z HEAD is now at db19494b4 Merge 17d8c9a7326960a3f352f413ce7916da35bd6c03 into a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc
2026-12-22T23:28:12.0369833Z Using CPython 3.12.3 interpreter at: /usr/bin/python3.12
2026-12-22T23:28:12.3579536Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-22T23:28:12.3581466Z Ran 158 tests in 0.093s
2026-12-22T23:28:12.3582412Z OK
2026-12-22T23:29:23.1902166Z Ran 104 tests in 70.234s
2026-12-22T23:29:23.1902412Z OK
2026-12-22T23:29:23.2323354Z 起動の種類: pull_request、基準版: HEAD^1（a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc）
2026-12-22T23:29:23.2323897Z --- ArchCheck
2026-12-22T23:29:23.9254657Z ArchCheck: 違反 0 件、警告 0 件（基準版 a8d0b94dea43）
2026-12-22T23:29:23.9424130Z --- 分岐カバレッジのデータの採取（bitz-github）
2026-12-22T23:29:24.7896315Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-22T23:29:24.7897484Z Ran 158 tests in 0.251s
2026-12-22T23:29:24.7897754Z OK
2026-12-22T23:29:24.8208658Z --- BranchCoverageCheck
2026-12-22T23:29:25.1493177Z bitz_github.api（plugins/bitz-github/skills/github-setup/scripts/bitz_github/api.py）: 通った 12 / 全体 12
2026-12-22T23:29:25.1495056Z bitz_github.checkrender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/checkrender.py）: 通った 22 / 全体 22
2026-12-22T23:29:25.1496395Z bitz_github.compare（plugins/bitz-github/skills/github-setup/scripts/bitz_github/compare.py）: 通った 48 / 全体 48
2026-12-22T23:29:25.1497454Z bitz_github.policy（plugins/bitz-github/skills/github-setup/scripts/bitz_github/policy.py）: 通った 8 / 全体 8
2026-12-22T23:29:25.1498798Z bitz_github.protection（plugins/bitz-github/skills/github-setup/scripts/bitz_github/protection.py）: 通った 52 / 全体 52
2026-12-22T23:29:25.1499915Z bitz_github.reading（plugins/bitz-github/skills/github-setup/scripts/bitz_github/reading.py）: 通った 40 / 全体 40
2026-12-22T23:29:25.1501027Z bitz_github.render（plugins/bitz-github/skills/github-setup/scripts/bitz_github/render.py）: 通った 8 / 全体 8
2026-12-22T23:29:25.1502072Z bitz_github.reports（plugins/bitz-github/skills/github-setup/scripts/bitz_github/reports.py）: 通った 8 / 全体 8
2026-12-22T23:29:25.1503109Z bitz_github.settings（plugins/bitz-github/skills/github-setup/scripts/bitz_github/settings.py）: 通った 18 / 全体 18
2026-12-22T23:29:25.1504062Z BranchCoverageCheck: 変えた行の分岐 通った 216 / 全体 216、割合 100.00%（基準版 a8d0b94dea43）
```

## 「スキル評価契約の監査」のジョブのログの抜粋（`158132713470`）

```text
2026-12-22T23:28:05.1998387Z HEAD is now at db19494b4 Merge 17d8c9a7326960a3f352f413ce7916da35bd6c03 into a8d0b94dea43e43fe3fa3f7493e350e5e8f39ccc
2026-12-22T23:28:11.1278738Z   "status": "Passed"
2026-12-22T23:28:11.1719143Z Using CPython 3.12.3 interpreter at: /usr/bin/python3.12
2026-12-22T23:29:36.9295822Z Ran 370 tests in 85.325s
```

unit の158件、integration の104件、スキルの370件は、手元での再実行の件数と同じである。
