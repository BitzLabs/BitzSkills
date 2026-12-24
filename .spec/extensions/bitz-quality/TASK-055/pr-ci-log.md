# TASK-055 PR #575 の CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/575`（`feat/task-055-github-issue-skill` → `main`）
- 実行: `51362926115`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51362926115`）、試行1回目、起動の種類 `pull_request`
- 対象のコミット（`head_sha`）: `19293fdcfa4f4de6cc094f60306c8980817dfd49`
- 結論: `success`（18件が成功、2件が省略。失敗と取消しは0件）
- レビューの実行 ID: `review-055-5`
- 読み方: `gh` の読み取りだけで、実行、ジョブの一覧、必須のチェックの一覧、3つのジョブのログを、すべてのジョブが終わった後に取得した

## ジョブの一覧

「必須」は、検分のときに `main` のルールセットが求めていた6つのチェックである。6件とも成功した。

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `158687668639` | `success` |
| Gate A 認定 | `158687671564` | `skipped` |
| 適合・監査基盤の単体試験 | `158687802221` | `success` |
| スキル評価契約の監査（必須） | `158687802304` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `158687802353` | `success` |
| bitz-sddの受入れ試験（通常） | `158687802372` | `success` |
| 適合fixtureの監査（必須） | `158687802470` | `success` |
| 適合試験の分割計画 | `158687802543` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `158687802631` | `success` |
| bitz-githubの試験と構造の検査（必須） | `158687802745` | `success` |
| 仕様文書の軽量整合検査 | `158687806947` | `skipped` |
| Coreの単体試験と拡張機能の適合試験 | `158687808844` | `success` |
| 適合試験 1 / 分割 2（予測 42秒） | `158687931139` | `success` |
| 適合試験 1 / 分割 1（予測 42秒） | `158687931242` | `success` |
| 適合試験 1 / 分割 3（予測 42秒） | `158687931269` | `success` |
| 適合試験 1 / 分割 4（予測 42秒） | `158687931291` | `success` |
| 適合試験 1 / 分割 5（予測 42秒） | `158687931367` | `success` |
| Coreの適合試験（必須） | `158688731904` | `success` |
| bitz-sddの単体試験と受入れのfixture（必須） | `158689502316` | `success` |
| Coreの単体試験（必須） | `158691868758` | `success` |

省略の2件は、`.spec/` と生成した `docs/` だけの変更で動く軽量の検査と、`main` への push などで動く認定で、この PR では動かない。

## 専用のジョブのログの抜粋（`158687802745`）

```text
2026-12-23T15:00:45.5212212Z git version 2.56.1
2026-12-23T15:00:49.8739140Z HEAD is now at 88a2f26b8 Merge 19293fdcfa4f4de6cc094f60306c8980817dfd49 into e38fec733e702a27230144f3ca18ddec205c1a4f
2026-12-23T15:00:55.0383951Z Using CPython 3.12.3 interpreter at: /usr/bin/python3.12
2026-12-23T15:00:56.0480623Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T15:00:56.0481471Z Ran 340 tests in 0.764s
2026-12-23T15:00:56.0481722Z OK
2026-12-23T15:02:56.5632117Z Ran 309 tests in 119.883s
2026-12-23T15:02:56.5632287Z OK
2026-12-23T15:02:56.6229232Z 起動の種類: pull_request、基準版: HEAD^1（e38fec733e702a27230144f3ca18ddec205c1a4f）
2026-12-23T15:02:57.0692787Z ArchCheck: 違反 0 件、警告 0 件（基準版 e38fec733e70）
2026-12-23T15:02:59.4970556Z 遮断に当たった試験: 0件、試験ファイル: 0件
2026-12-23T15:02:59.4971294Z Ran 340 tests in 1.831s
2026-12-23T15:02:59.4971550Z OK
2026-12-23T15:02:59.7036481Z BranchCoverageCheck: 純粋核のモジュールの変えた行に分岐がありません（基準版 e38fec733e70）
2026-12-23T15:02:59.9791371Z git version 2.56.1
```

- CI は、対象のコミットを基準版 `e38fec733e70` に統合したコミットで実行した。
- unit の340件と integration の309件は、手元での再実行の件数と同じである。加えたスキルの試験（69件）は、この309件に含まれる。
- 道具のコードを変えていないので、BranchCoverageCheck の対象の分岐はない。

## ほかの検査

- 自己適用の3検査（`bitz check --full`、`bitz-sdd lint`、`bitz-sdd doc build --check`）は、ジョブ `158687808844` の手順で実行され、ジョブは成功した。
- スキルの単体試験は、ジョブ `158687802304` で370件が OK（省略1件）。

## 手元での再実行（対象のコミット、変更のない作業ツリー。どれも終了コード0）

| 検査 | 結果 |
|---|---|
| unit（UnitRunner） | 340件 OK |
| integration（スキル69、cleanup 55、start と merge 80、残り105） | 合計309件 OK |
| ArchCheck（`--base origin/main`） | 違反0件、警告0件 |
| `bitz check --full` | passed、diagnostics=0 |
| `bitz-sdd lint` | error 0件、warning 34件 |
| `bitz-sdd doc build --check` | passed、更新0件 |
| `bitz verify TASK-055` | passed |
| 評価契約の監査（`evals/skills/validate.py audit`） | Passed |
| `tests/skills/test_evaluated_plugins.py` | 3件 OK |
