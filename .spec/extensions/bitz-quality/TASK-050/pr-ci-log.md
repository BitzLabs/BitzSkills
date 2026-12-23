# TASK-050 CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/571`（`chore/plan-015-p2-evidence` → `main`）
- 対象のコミット: `cd62cf916025ac71e919d10c5aeb624d2991f013`
- レビューの実行 ID: `review-050-4`
- 読み方: `gh api` の GET だけで、実行、ジョブの一覧、専用のジョブのログを、すべてのジョブが終わった後に取得した

PR #571 は `.spec/` だけを変えるので、その CI では、専用のジョブと、必須のチェックの5件が省略される。省略は、試験が成功した証拠にならない。
そこで、道具と試験が同じ `main` のコミットの実行を、試験の証拠とする。

| 実行 | 種類 | コミット | 使い方 |
|---|---|---|---|
| `51311771721` | `push`（`main`） | `19566b196f395b2f296c5b5ced0d80535d9b5278` | 専用のジョブと、必須のチェックの証拠 |
| `51312554391` | `pull_request`（PR #571） | `cd62cf916025ac71e919d10c5aeb624d2991f013` | 対象のコミットの、文書の整合の証拠 |

## 対象と、道具と試験が同じであることの確かめ方

```text
git diff --name-only 19566b196f395b2f296c5b5ced0d80535d9b5278 cd62cf916025ac71e919d10c5aeb624d2991f013
```

出力は次の4件で、どれも証拠と記録だけである。

```text
.spec/extensions/bitz-quality/TASK-050/live-check.md
.spec/extensions/bitz-quality/TASK-051/live-check.md
.spec/extensions/bitz-sdd/TASK-050/observations/verify-19566b196f395b2f296c5b5ced0d80535d9b5278.json
.spec/extensions/bitz-sdd/TASK-051/observations/verify-19566b196f395b2f296c5b5ced0d80535d9b5278.json
```

`git diff --quiet 19566b196f395b2f296c5b5ced0d80535d9b5278 cd62cf916025ac71e919d10c5aeb624d2991f013 -- plugins tests .github fixtures docs .spec/requirements .spec/tasks .spec/plans` は、終了コード0（違いなし）だった。

## 実行 `51311771721` のジョブ（`main` への push）

- `https://github.com/BitzLabs/BitzSkills/actions/runs/51311771721`、試行1回目、結論は `success`（24件が成功、1件が省略。失敗と取消しは0件）
- 「必須」は、検分のときに `main` のルールセットが求めていた6つのチェックである。6件とも成功した。省略は、`.spec/` と生成した `docs/` だけの変更で動く軽量の検査で、この実行では動かない

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158512529752` | `success` |
| Gate A 認定 | `158512530466` | `success` |
| 適合・監査基盤の単体試験 | `158512647452` | `success` |
| 適合fixtureの監査（必須） | `158512647482` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158512647517` | `success` |
| 適合試験の分割計画 | `158512647520` | `success` |
| スキル評価契約の監査（必須） | `158512647522` | `success` |
| bitz-sddの受入れ試験（通常） | `158512647532` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `158512647560` | `success` |
| Coreの単体試験と拡張機能の適合試験 | `158512647575` | `success` |
| bitz-githubの試験と構造の検査（必須） | `158512647675` | `success` |
| 仕様文書の軽量整合検査 | `158512649797` | `skipped` |
| 適合試験 1 / 分割 2（予測 42秒） | `158512771026` | `success` |
| 適合試験 2 / 分割 2（予測 42秒） | `158512771053` | `success` |
| 適合試験 2 / 分割 4（予測 42秒） | `158512771077` | `success` |
| 適合試験 2 / 分割 1（予測 42秒） | `158512771090` | `success` |
| 適合試験 1 / 分割 1（予測 42秒） | `158512771102` | `success` |
| 適合試験 1 / 分割 4（予測 42秒） | `158512771124` | `success` |
| 適合試験 2 / 分割 3（予測 42秒） | `158512771132` | `success` |
| 適合試験 1 / 分割 3（予測 42秒） | `158512771164` | `success` |
| 適合試験 1 / 分割 5（予測 42秒） | `158512771202` | `success` |
| 適合試験 2 / 分割 5（予測 42秒） | `158512771218` | `success` |
| Coreの適合試験（必須） | `158514160499` | `success` |
| bitz-sddの単体試験と受入れのfixture（必須） | `158514473378` | `success` |
| Coreの単体試験（必須） | `158516258233` | `success` |

## 実行 `51312554391` のジョブ（PR #571）

- `https://github.com/BitzLabs/BitzSkills/actions/runs/51312554391`、試行1回目、結論は `success`（3件が成功、13件が省略。失敗と取消しは0件）
- 必須のチェックのうち、成功は「Coreの単体試験」の1件（軽量の検査の結果をまとめたもの）、省略は5件である

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158515210959` | `success` |
| Gate A 認定 | `158515213307` | `skipped` |
| 仕様文書の軽量整合検査 | `158515355184` | `success` |
| bitz-githubの試験と構造の検査（必須） | `158515357795` | `skipped` |
| 適合fixtureの監査（必須） | `158515358472` | `skipped` |
| bitz-sddの単体試験とfixtureの監査 | `158515358689` | `skipped` |
| 適合・監査基盤の単体試験 | `158515358695` | `skipped` |
| スキル評価契約の監査（必須） | `158515358917` | `skipped` |
| bitz-sddの受入れ試験（通常） | `158515358951` | `skipped` |
| Coreの単体試験と拡張機能の適合試験 | `158515359081` | `skipped` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158515359131` | `skipped` |
| 適合試験の分割計画 | `158515359165` | `skipped` |
| 適合試験 ${{ matrix.replica }} / 分割 ${{ matrix.shard }}（予測 ${{ matrix.predicted }}） | `158515359639` | `skipped` |
| bitz-sddの単体試験と受入れのfixture（必須） | `158515360867` | `skipped` |
| Coreの適合試験（必須） | `158515362839` | `skipped` |
| Coreの単体試験（必須） | `158515672814` | `success` |

## 専用のジョブのログの抜粋（`158512647675`、実行 `51311771721`）

```text
2026-12-23T10:40:25.7104589Z Using CPython 3.12.3 interpreter at: /usr/bin/python3.12
2026-12-23T10:40:27.2513796Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T10:40:27.2515003Z Ran 340 tests in 1.219s
2026-12-23T10:40:27.2515303Z OK
2026-12-23T10:42:56.7322997Z Ran 240 tests in 148.844s
2026-12-23T10:42:56.7323312Z OK
2026-12-23T10:42:56.7951500Z 起動の種類: push、基準版: 9108c2c606f1196bc08fa1bbfd3bee2343f0eda6（9108c2c606f1196bc08fa1bbfd3bee2343f0eda6）
2026-12-23T10:42:56.7952443Z --- ArchCheck
2026-12-23T10:42:57.4002015Z ArchCheck: 違反 0 件、警告 0 件（基準版 9108c2c606f1）
2026-12-23T10:42:57.4366732Z --- 分岐カバレッジのデータの採取（bitz-github）
2026-12-23T10:43:00.8449901Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T10:43:00.8450750Z Ran 340 tests in 2.744s
2026-12-23T10:43:00.8450987Z OK
2026-12-23T10:43:00.8873970Z --- BranchCoverageCheck
2026-12-23T10:43:01.2048052Z bitz_github.cleanuprender（plugins/bitz-github/skills/github-setup/scripts/bitz_github/cleanuprender.py）: 通った 6 / 全体 6
2026-12-23T10:43:01.2049029Z bitz_github.cleanuprules（plugins/bitz-github/skills/github-setup/scripts/bitz_github/cleanuprules.py）: 通った 56 / 全体 56
2026-12-23T10:43:01.2049847Z bitz_github.evidence（plugins/bitz-github/skills/github-setup/scripts/bitz_github/evidence.py）: 通った 12 / 全体 12
2026-12-23T10:43:01.2050679Z bitz_github.gitoutput（plugins/bitz-github/skills/github-setup/scripts/bitz_github/gitoutput.py）: 通った 24 / 全体 24
2026-12-23T10:43:01.2051431Z bitz_github.pulls（plugins/bitz-github/skills/github-setup/scripts/bitz_github/pulls.py）: 通った 6 / 全体 6
2026-12-23T10:43:01.2052189Z bitz_github.worktreeuse（plugins/bitz-github/skills/github-setup/scripts/bitz_github/worktreeuse.py）: 通った 6 / 全体 6
2026-12-23T10:43:01.2053190Z BranchCoverageCheck: 変えた行の分岐 通った 110 / 全体 110、割合 100.00%（基準版 9108c2c606f1）
```

- unit の340件、integration の240件は、手元での再実行の件数と同じである
- この実行の基準版は push の前のコミットなので、分岐の件数（110件）は TASK-052 の分である。この TASK の作業の前からの分は、`branch-coverage.md` で確かめた
