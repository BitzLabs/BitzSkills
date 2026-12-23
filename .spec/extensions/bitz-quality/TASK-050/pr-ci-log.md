# TASK-050 PR #565 の CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/565`（`feat/github-start-check` → `main`）
- 実行: `51232135253`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51232135253`）、試行1回目、起動の種類 `pull_request`
- 対象のコミット（`head_sha`）: `d1e60fa070ba3f1028466f7b6b98005fd1a2c3c2`
- 結論: `success`（18件が成功、2件が省略。失敗と取消しは0件）
- 読み方: `gh api` の GET だけで、実行、ジョブの一覧、専用のジョブのログを、ほかの検分の後に取得した

## ジョブの一覧

「必須」は、検分のときに `main` のルールセットが求めていた6つのチェックである。専用のジョブ「bitz-githubの試験と構造の検査」も含まれる。

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158247862982` | `success` |
| Gate A 認定 | `158247865659` | `skipped` |
| bitz-sddの単体試験とfixtureの監査 | `158247962630` | `success` |
| スキル評価契約の監査（必須） | `158247962637` | `success` |
| 適合fixtureの監査（必須） | `158247962668` | `success` |
| 適合・監査基盤の単体試験 | `158247962682` | `success` |
| Coreの単体試験と拡張機能の適合試験 | `158247962730` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158247962742` | `success` |
| bitz-githubの試験と構造の検査（必須） | `158247962851` | `success` |
| bitz-sddの受入れ試験（通常） | `158247962859` | `success` |
| 適合試験の分割計画 | `158247962868` | `success` |
| 仕様文書の軽量整合検査 | `158247965591` | `skipped` |
| 適合試験 1 / 分割 4（予測 42秒） | `158248066760` | `success` |
| 適合試験 1 / 分割 2（予測 42秒） | `158248066785` | `success` |
| 適合試験 1 / 分割 1（予測 42秒） | `158248066789` | `success` |
| 適合試験 1 / 分割 5（予測 42秒） | `158248066792` | `success` |
| 適合試験 1 / 分割 3（予測 42秒） | `158248066919` | `success` |
| Coreの適合試験（必須） | `158248666243` | `success` |
| bitz-sddの単体試験と受入れのfixture（必須） | `158249072862` | `success` |
| Coreの単体試験（必須） | `158250736257` | `success` |

省略の2件は、`.spec/` と生成した `docs/` だけの変更で動く軽量の検査と、`main` への push などで動く認定で、この PR では動かない。

## 専用のジョブのログの抜粋（`158247962851`）

```text
2026-12-23T02:52:20.6341987Z HEAD is now at 0afe02cb5 Merge d1e60fa070ba3f1028466f7b6b98005fd1a2c3c2 into 6cb108fdb1506b9d9e6393a42b41718f8e11adef
2026-12-23T02:52:27.4669042Z Using CPython 3.12.3 interpreter at: /usr/bin/python3.12
2026-12-23T02:52:27.8169739Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T02:52:27.8170985Z Ran 211 tests in 0.120s
2026-12-23T02:52:27.8171327Z OK
2026-12-23T02:54:17.3291678Z Ran 151 tests in 108.931s
2026-12-23T02:54:17.3292036Z OK
2026-12-23T02:54:17.3761225Z 起動の種類: pull_request、基準版: HEAD^1（6cb108fdb1506b9d9e6393a42b41718f8e11adef）
2026-12-23T02:54:17.3761826Z --- ArchCheck
2026-12-23T02:54:17.9905853Z ArchCheck: 違反 0 件、警告 0 件（基準版 6cb108fdb150）
2026-12-23T02:54:18.0059919Z --- 分岐カバレッジのデータの採取（bitz-github）
2026-12-23T02:54:19.1333352Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T02:54:19.1335104Z Ran 211 tests in 0.355s
2026-12-23T02:54:19.1335526Z OK
2026-12-23T02:54:19.1710082Z --- BranchCoverageCheck
2026-12-23T02:54:19.5031294Z bitz_github.arguments（plugins/bitz-github/skills/github-setup/scripts/bitz_github/arguments.py）: 通った 8 / 全体 8
2026-12-23T02:54:19.5032847Z bitz_github.gitoutput（plugins/bitz-github/skills/github-setup/scripts/bitz_github/gitoutput.py）: 通った 12 / 全体 12
2026-12-23T02:54:19.5034237Z bitz_github.naming（plugins/bitz-github/skills/github-setup/scripts/bitz_github/naming.py）: 通った 22 / 全体 22
2026-12-23T02:54:19.5035609Z bitz_github.startrender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/startrender.py）: 通った 14 / 全体 14
2026-12-23T02:54:19.5037337Z bitz_github.startrules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/startrules.py）: 通った 40 / 全体 40
2026-12-23T02:54:19.5038776Z bitz_github.target（plugins/bitz-github/skills/github-setup/scripts/bitz_github/target.py）: 通った 2 / 全体 2
2026-12-23T02:54:19.5039927Z BranchCoverageCheck: 変えた行の分岐 通った 98 / 全体 98、割合 100.00%（基準版 6cb108fdb150）
```

unit の211件、integration の151件は、手元での再実行の件数と同じである。
