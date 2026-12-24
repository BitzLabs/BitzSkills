# 受入れの fixture と単体試験の結果（TASK-058）

- 日付: 2026-12-24。対象のコミット: `49d7b28ec6159091c7a1317947138524776cd462`（作業ツリーの変更なし）
- 実行した者: 司令塔（実装の担当の報告とは別に、自分で実行した）
- 環境: Linux（WSL2）、Git 2.43.0、導入済みの `bitz` 1.1.0、このブランチの `bitz-sdd` 0.16.0
- fixture の全件は、直前のコミット `2eee28043` で実行した。その後の変更は、REQ-027 への試験の登録だけである

| 検査 | 結果 |
|---|---|
| `uv run fixtures/bitz-sdd/run_fixtures.py --jobs 8` | 終了コード0。1090件すべて一致 |
| 同 `--hash-seed 7` | 終了コード0。1090件すべて一致 |
| `uv run fixtures/bitz-sdd/validate_fixtures.py` | 終了コード0。問題0件 |
| `tests/bitz-sdd` の19ファイル（ファイルごとに並行で実行） | すべて終了コード0。429件 OK |
| `tests/unit/bitz-sdd`（UnitRunner、分岐を記録する coverage の下） | 終了コード0 |
| `tests/tools` | 終了コード0。248件 OK |
| `tests/skills` | 終了コード0。371件 OK |
| スキルの評価契約の監査 | `Passed` |

`scope` の実装の後に fixture の期待値を変えたことはない。実装と期待値の食い違いは、最初の実行から0件だった（実装の担当の報告と、上の自分の実行による）。

TASK-057 の `fixture-audit.md` の「確かめていないこと」の各項目は、`tests/bitz-sdd/test_scope.py` と `tests/unit/bitz-sdd/test_scope_rules.py` にある。
権限に関する試験は、root で実行すると飛ばされる。macOS では実行していない。

## PR の CI の後の再実行

fixture 2件の作り直しと `main` の取り込みの後の `e679454f2` で、司令塔がもう一度実行した。製品のコードは変わっていない。

| 検査 | 結果 |
|---|---|
| fixture の全件 | 終了コード0。1090件すべて一致 |
| 同 `--hash-seed 12345` | 終了コード0。1090件すべて一致 |
| 監査、道具の単体試験 | 終了コード0。問題0件、52件 OK |
