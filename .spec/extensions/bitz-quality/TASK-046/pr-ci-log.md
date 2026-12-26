# TASK-046 PR #555 の CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/555`（`feat/github-policy` → `main`）
- 実行: `51173718002`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51173718002`）、試行1回目、起動の種類 `pull_request`
- 対象のコミット（`head_sha`）: `2e4f3bec73447930296de69ac3537730ccc4b8dd`
- 結論: `success`（18件が成功、2件が省略。失敗と取消しは0件）
- 読み方: `gh api` の GET だけで、実行、ジョブの一覧、専用のジョブのログを取得した

## ジョブの一覧

「必須」は、`main` のルールセットが求めるチェック（`適合fixtureの監査`、`Coreの単体試験`、`Coreの適合試験`）である。専用のジョブは必須に含まれない。

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158049954071` | `success` |
| Gate A 認定 | `158049957948` | `skipped` |
| Coreの単体試験と拡張機能の適合試験 | `158050074379` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `158050074439` | `success` |
| 適合fixtureの監査（必須） | `158050074647` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158050074655` | `success` |
| スキル評価契約の監査 | `158050074666` | `success` |
| bitz-githubの試験と構造の検査（専用のジョブ） | `158050074689` | `success` |
| bitz-sddの受入れ試験（通常） | `158050074730` | `success` |
| 適合・監査基盤の単体試験 | `158050074804` | `success` |
| 適合試験の分割計画 | `158050075065` | `success` |
| 仕様文書の軽量整合検査 | `158050078383` | `skipped` |
| 適合試験 1 / 分割 1 | `158050181697` | `success` |
| 適合試験 1 / 分割 2 | `158050181659` | `success` |
| 適合試験 1 / 分割 3 | `158050181683` | `success` |
| 適合試験 1 / 分割 4 | `158050181629` | `success` |
| 適合試験 1 / 分割 5 | `158050181715` | `success` |
| Coreの適合試験（必須） | `158050936391` | `success` |
| bitz-sddの単体試験と受入れのfixture | `158051914073` | `success` |
| Coreの単体試験（必須） | `158053802999` | `success` |

省略の2件は、`.spec/` だけの変更で動く軽量の検査と、`main` への push などで動く認定で、この PR では動かない。

## 専用のジョブのログの抜粋

ジョブ `158050074689` のログから、チェックアウトしたコミット、試験の件数、検査の結果の行を抜き出した。

```text
2026-12-22T21:25:07.5327897Z HEAD is now at 85b4d2251 Merge 2e4f3bec73447930296de69ac3537730ccc4b8dd into ae08481878bc6994e9ebe8d310f6da736f2a99ab
2026-12-22T21:25:14.5664807Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-22T21:25:14.5666251Z Ran 84 tests in 0.058s
2026-12-22T21:25:14.5666639Z OK
2026-12-22T21:25:14.5804501Z ##[group]Run uv run --project plugins/bitz-core --with jsonschema==4.23.0 python tests/bitz-core/run_test_files.py tests/bitz-github/test_*.py
2026-12-22T21:25:31.9207879Z Ran 58 tests in 16.883s
2026-12-22T21:25:31.9208080Z OK
2026-12-22T21:25:31.9581190Z 起動の種類: pull_request、基準版: HEAD^1（ae08481878bc6994e9ebe8d310f6da736f2a99ab）
2026-12-22T21:25:31.9581606Z --- ArchCheck
2026-12-22T21:25:32.3953647Z ArchCheck: 違反 0 件、警告 0 件（基準版 ae08481878bc）
2026-12-22T21:25:32.4061888Z --- 分岐カバレッジのデータの採取（bitz-github）
2026-12-22T21:25:32.9971161Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-22T21:25:32.9971773Z Ran 84 tests in 0.080s
2026-12-22T21:25:32.9972005Z OK
2026-12-22T21:25:33.0219504Z --- BranchCoverageCheck
2026-12-22T21:25:33.2363183Z bitz_github.api（plugins/bitz-github/skills/github-setup/scripts/bitz_github/api.py）: 通った 42 / 全体 42
2026-12-22T21:25:33.2363827Z bitz_github.arguments（plugins/bitz-github/skills/github-setup/scripts/bitz_github/arguments.py）: 通った 28 / 全体 28
2026-12-22T21:25:33.2364395Z bitz_github.policy（plugins/bitz-github/skills/github-setup/scripts/bitz_github/policy.py）: 通った 72 / 全体 72
2026-12-22T21:25:33.2364933Z bitz_github.problem（plugins/bitz-github/skills/github-setup/scripts/bitz_github/problem.py）: 通った 2 / 全体 2
2026-12-22T21:25:33.2365464Z bitz_github.render（plugins/bitz-github/skills/github-setup/scripts/bitz_github/render.py）: 通った 10 / 全体 10
2026-12-22T21:25:33.2365986Z bitz_github.target（plugins/bitz-github/skills/github-setup/scripts/bitz_github/target.py）: 通った 18 / 全体 18
2026-12-22T21:25:33.2366464Z BranchCoverageCheck: 変えた行の分岐 通った 172 / 全体 172、割合 100.00%（基準版 ae08481878bc）
```

unit は84件、integration は58件で、手元の再実行の件数と同じである。ArchCheck の違反は0件、分岐は172件のすべてを通った。
