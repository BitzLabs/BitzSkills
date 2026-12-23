# TASK-051 PR #566 の CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/566`（`feat/github-merge-check` → `main`）
- 実行: `51256747978`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51256747978`）、試行1回目、起動の種類 `pull_request`
- 対象のコミット（`head_sha`）: `e1e6b6f4a5fc8329785cf7873cf522bd64ee5683`
- 結論: `success`（18件が成功、2件が省略。失敗と取消しは0件）
- 読み方: `gh api` の GET だけで、実行、ジョブの一覧、専用のジョブのログを、ほかの検分の後に取得した

## ジョブの一覧

「必須」は、検分のときに `main` のルールセットが求めていた6つのチェックである。

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158328951468` | `success` |
| Gate A 認定 | `158328953913` | `skipped` |
| 適合・監査基盤の単体試験 | `158329053994` | `success` |
| 適合fixtureの監査（必須） | `158329054041` | `success` |
| Coreの単体試験と拡張機能の適合試験 | `158329054062` | `success` |
| スキル評価契約の監査（必須） | `158329054086` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `158329054107` | `success` |
| bitz-sddの受入れ試験（通常） | `158329054108` | `success` |
| bitz-githubの試験と構造の検査（必須） | `158329054121` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158329054135` | `success` |
| 適合試験の分割計画 | `158329054339` | `success` |
| 仕様文書の軽量整合検査 | `158329056651` | `skipped` |
| 適合試験 1 / 分割 5（予測 42秒） | `158329145082` | `success` |
| 適合試験 1 / 分割 2（予測 42秒） | `158329145090` | `success` |
| 適合試験 1 / 分割 1（予測 42秒） | `158329145117` | `success` |
| 適合試験 1 / 分割 3（予測 42秒） | `158329145133` | `success` |
| 適合試験 1 / 分割 4（予測 42秒） | `158329145199` | `success` |
| Coreの適合試験（必須） | `158329752998` | `success` |
| bitz-sddの単体試験と受入れのfixture（必須） | `158330623900` | `success` |
| Coreの単体試験（必須） | `158331535412` | `success` |

省略の2件は、`.spec/` と生成した `docs/` だけの変更で動く軽量の検査と、`main` への push などで動く認定で、この PR では動かない。

## 専用のジョブのログの抜粋（`158329054121`）

```text
2026-12-23T05:30:28.9349305Z HEAD is now at cd03ac835 Merge e1e6b6f4a5fc8329785cf7873cf522bd64ee5683 into bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f
2026-12-23T05:30:36.0312099Z Using CPython 3.12.3 interpreter at: /usr/bin/python3.12
2026-12-23T05:30:37.3938259Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T05:30:37.3938946Z Ran 297 tests in 1.012s
2026-12-23T05:30:37.3939144Z OK
2026-12-23T05:32:16.5926673Z Ran 183 tests in 98.616s
2026-12-23T05:32:16.5926957Z OK
2026-12-23T05:32:16.6552214Z 起動の種類: pull_request、基準版: HEAD^1（bcf390c2ccf6bf259457ec89d50bdcaa77f1b29f）
2026-12-23T05:32:16.6552643Z --- ArchCheck
2026-12-23T05:32:17.2173365Z ArchCheck: 違反 0 件、警告 0 件（基準版 bcf390c2ccf6）
2026-12-23T05:32:17.2442055Z --- 分岐カバレッジのデータの採取（bitz-github）
2026-12-23T05:32:20.3767151Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T05:32:20.3767827Z Ran 297 tests in 2.489s
2026-12-23T05:32:20.3768033Z OK
2026-12-23T05:32:20.4179500Z --- BranchCoverageCheck
2026-12-23T05:32:20.7765950Z bitz_github.arguments（plugins/bitz-github/skills/github-setup/scripts/bitz_github/arguments.py）: 通った 10 / 全体 10
2026-12-23T05:32:20.7767132Z bitz_github.closing（plugins/bitz-github/skills/github-setup/scripts/bitz_github/closing.py）: 通った 26 / 全体 26
2026-12-23T05:32:20.7768169Z bitz_github.mergechecks（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergechecks.py）: 通った 26 / 全体 26
2026-12-23T05:32:20.7769250Z bitz_github.mergerender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerender.py）: 通った 8 / 全体 8
2026-12-23T05:32:20.7770304Z bitz_github.mergereviews（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergereviews.py）: 通った 24 / 全体 24
2026-12-23T05:32:20.7771591Z bitz_github.mergerules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerules.py）: 通った 78 / 全体 78
2026-12-23T05:32:20.7772617Z bitz_github.protection（plugins/bitz-github/skills/github-setup/scripts/bitz_github/protection.py）: 通った 4 / 全体 4
2026-12-23T05:32:20.7773568Z bitz_github.pulls（plugins/bitz-github/skills/github-setup/scripts/bitz_github/pulls.py）: 通った 24 / 全体 24
2026-12-23T05:32:20.7774428Z BranchCoverageCheck: 変えた行の分岐 通った 200 / 全体 200、割合 100.00%（基準版 bcf390c2ccf6）
```

unit の297件、integration の183件は、手元での再実行の件数と同じである。前のコミットで失敗したと伝えられた、分岐の計測ありの unit も成功した。
