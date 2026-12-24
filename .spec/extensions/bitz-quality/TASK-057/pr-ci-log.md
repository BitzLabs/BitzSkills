# PR #587 の CI の記録（pr-ci-log）

- PR: `https://github.com/BitzLabs/BitzSkills/pull/587`（`feat/task-057-scope` → `main`）
- 実行: `51564911063`（`https://github.com/BitzLabs/BitzSkills/actions/runs/51564911063`）、試行1回目、起動の種類 `pull_request`
- 対象のコミット（`head_sha`）: `7355bce9e038dcd68cf9642b7ca3a4f245cf8435`
- 結論: `success`。18件が成功、2件が省略。必須のチェック6件はすべて成功した
- 読んだ者: 司令塔。すべてのジョブが終わった後に、`gh` の読み取りだけで取得した

| ジョブ | ジョブの ID | 結果 |
|---|---|---|
| 変更範囲の判定 | `159368970003` | `success` |
| Gate A 認定 | `159368972606` | `skipped` |
| 適合・監査基盤の単体試験 | `159369131580` | `success` |
| Coreの単体試験と拡張機能の適合試験 | `159369131610` | `success` |
| 適合fixtureの監査（必須） | `159369131652` | `success` |
| bitz-sddの単体試験とfixtureの監査 | `159369131693` | `success` |
| スキル評価契約の監査（必須） | `159369131719` | `success` |
| bitz-sddの受入れ試験（PYTHONHASHSEED=12345） | `159369131729` | `success` |
| bitz-githubの試験と構造の検査（必須） | `159369131740` | `success` |
| 適合試験の分割計画 | `159369131799` | `success` |
| bitz-sddの受入れ試験（通常） | `159369131801` | `success` |
| 仕様文書の軽量整合検査 | `159369135128` | `skipped` |
| 適合試験 1 / 分割 5（予測 42秒） | `159369214450` | `success` |
| 適合試験 1 / 分割 4（予測 42秒） | `159369214468` | `success` |
| 適合試験 1 / 分割 1（予測 42秒） | `159369214495` | `success` |
| 適合試験 1 / 分割 2（予測 42秒） | `159369214503` | `success` |
| 適合試験 1 / 分割 3（予測 42秒） | `159369214580` | `success` |
| Coreの適合試験（必須） | `159369859788` | `success` |
| bitz-sddの単体試験と受入れのfixture（必須） | `159370638369` | `success` |
| Coreの単体試験（必須） | `159372501355` | `success` |

## ログで確かめたこと

- `bitz-sdd` の受入れ試験（通常、`PYTHONHASHSEED=12345`）: どちらも、1090件中1090件が一致した。Git 2.56.1
- `bitz-sdd` の単体試験430件と unit の層50件、fixture の監査（問題0件）: 成功

## 前の実行

1回目の実行 `51561870292`（`f2b97e79e`）は、SCOPE-TASK-UNREADABLE-008 と 012 の準備の失敗により `failure` だった。原因と直しは、TASK-057 の `fixture-audit.md` にある。
