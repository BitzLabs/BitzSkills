# TASK-052 PR #568 の CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/568`（`feat/github-cleanup-check` → `main`）
- 実行: `51308890253`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51308890253`）、試行1回目、起動の種類 `pull_request`
- 対象のコミット（`head_sha`）: `ca7590b373499054202a8e9296cb1daa9e626241`
- 結論: `success`（18件が成功、2件が省略。失敗と取消しは0件）
- レビューの実行 ID: `review-052-3`
- 読み方: `gh` の読み取りだけで、実行、ジョブの一覧、専用のジョブのログを、すべてのジョブが終わった後に取得した

## ジョブの一覧

「必須」は、検分のときに `main` のルールセットが求めていた6つのチェックである。

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158502589991` | `success` |
| Gate A 認定 | `158502592820` | `skipped` |
| bitz-sddの単体試験とfixtureの監査 | `158502713313` | `success` |
| 適合fixtureの監査（必須） | `158502713357` | `success` |
| Coreの単体試験と拡張機能の適合試験 | `158502713405` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158502713435` | `success` |
| スキル評価契約の監査（必須） | `158502713461` | `success` |
| bitz-sddの受入れ試験（通常） | `158502713528` | `success` |
| 適合試験の分割計画 | `158502713566` | `success` |
| 適合・監査基盤の単体試験 | `158502713605` | `success` |
| bitz-githubの試験と構造の検査（必須） | `158502713715` | `success` |
| 仕様文書の軽量整合検査 | `158502715889` | `skipped` |
| 適合試験 1 / 分割 3（予測 42秒） | `158502821159` | `success` |
| 適合試験 1 / 分割 1（予測 42秒） | `158502821252` | `success` |
| 適合試験 1 / 分割 2（予測 42秒） | `158502821260` | `success` |
| 適合試験 1 / 分割 5（予測 42秒） | `158502821278` | `success` |
| 適合試験 1 / 分割 4（予測 42秒） | `158502822068` | `success` |
| Coreの適合試験（必須） | `158503550054` | `success` |
| bitz-sddの単体試験と受入れのfixture（必須） | `158504766848` | `success` |
| Coreの単体試験（必須） | `158505680197` | `success` |

省略の2件は、`.spec/` と生成した `docs/` だけの変更で動く軽量の検査と、`main` への push などで動く認定で、この PR では動かない。

## 専用のジョブのログの抜粋（`158502713715`）

```text
2026-12-23T10:25:15.5830811Z git version 2.56.1
2026-12-23T10:25:20.8799416Z HEAD is now at ef9fe4a69 Merge ca7590b373499054202a8e9296cb1daa9e626241 into 9108c2c606f1196bc08fa1bbfd3bee2343f0eda6
2026-12-23T10:25:27.8688095Z Using CPython 3.12.3 interpreter at: /usr/bin/python3.12
2026-12-23T10:25:29.1663696Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T10:25:29.1664612Z Ran 340 tests in 1.037s
2026-12-23T10:25:29.1664894Z OK
2026-12-23T10:27:41.2494430Z Ran 240 tests in 131.592s
2026-12-23T10:27:41.2494737Z OK
2026-12-23T10:27:41.3125242Z 起動の種類: pull_request、基準版: HEAD^1（9108c2c606f1196bc08fa1bbfd3bee2343f0eda6）
2026-12-23T10:27:41.3125772Z --- ArchCheck
2026-12-23T10:27:41.8863031Z ArchCheck: 違反 0 件、警告 0 件（基準版 9108c2c606f1）
2026-12-23T10:27:41.9174876Z --- 分岐カバレッジのデータの採取（bitz-github）
2026-12-23T10:27:45.1081183Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T10:27:45.1081871Z Ran 340 tests in 2.540s
2026-12-23T10:27:45.1082099Z OK
2026-12-23T10:27:45.1479693Z --- BranchCoverageCheck
2026-12-23T10:27:45.4205653Z bitz_github.cleanuprender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/cleanuprender.py）: 通った 6 / 全体 6
2026-12-23T10:27:45.4206890Z bitz_github.cleanuprules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/cleanuprules.py）: 通った 56 / 全体 56
2026-12-23T10:27:45.4207840Z bitz_github.evidence（plugins/bitz-github/skills/github-setup/scripts/bitz_github/evidence.py）: 通った 12 / 全体 12
2026-12-23T10:27:45.4208492Z bitz_github.gitoutput（plugins/bitz-github/skills/github-setup/scripts/bitz_github/gitoutput.py）: 通った 24 / 全体 24
2026-12-23T10:27:45.4209429Z bitz_github.pulls（plugins/bitz-github/skills/github-setup/scripts/bitz_github/pulls.py）: 通った 6 / 全体 6
2026-12-23T10:27:45.4210097Z bitz_github.worktreeuse（plugins/bitz-github/skills/github-setup/scripts/bitz_github/worktreeuse.py）: 通った 6 / 全体 6
2026-12-23T10:27:45.4210701Z BranchCoverageCheck: 変えた行の分岐 通った 110 / 全体 110、割合 100.00%（基準版 9108c2c606f1）
2026-12-23T10:27:45.7312773Z git version 2.56.1
```

- unit の340件、integration の240件は、手元での再実行の件数と同じである。手元の Git は 2.43.0、CI の Git は 2.56.1 で、どちらでも成功した
- 2回目の対象の CI（実行 `51300967642`）で失敗した `test_place_of_a_submodule_that_is_not_a_directory` を含む試験が、同じ Git 2.56.1 で成功した
