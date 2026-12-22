# PLAN-008 P5　7スキルの回帰試験と実操作

2026-12-22。TASK-035 の開発用の確認。R05・R06、Skill Gate、配布の認定には数えない。

## 対象

配布元は `deeca3090e2a3f8e2964d23d5068f908c02232f0` の `plugins/`。
bitz-core 0.1.8、sdd-plan 0.1.9、sdd-implement 0.1.5、sdd-track 0.1.1、
sdd-converge 0.1.4、quality-plan 0.1.5、quality-review 0.1.5。
固定複製の更新は P6 で扱う。

## 回帰試験

| 検査 | 結果 |
|---|---|
| `uv run evals/skills/validate.py audit` | 終了0。評価セット 0.7.10、スキーマ7件、エラー0件 |
| `tests/skills` の単体試験 | Python 3.12、285件中284件成功、1件スキップ、失敗0件、終了0 |

単体試験はリポジトリのルートで次のように実行した。試験中に TASK-035 の文書を追加した。
試験開始時から試行条件の確定時点（`e834219f9`）まで、plugins、tests、監査スクリプトの差分はない。

```sh
UV_PYTHON=3.12 UV_PROJECT_ENVIRONMENT="$PWD/.venv/skills312" PYTHONPATH="$PWD/plugins/bitz-core/src" \
  uv run --project plugins/bitz-core --with jsonschema==4.23.0 python -m unittest discover -s tests/skills -p 'test_*.py'
```

## 実操作

[7場面の依頼と判定項目](cases.json) を `e834219f9` で固定した。
WSL 上でリポジトリ外に場面ごとに独立した Git リポジトリを用意した。
[先行試行の setup.py](../2026-12-20-sdd-actions/setup.py) の base を検証記録なしで使い、
REQ-001 に default と extra を登録した。どちらもシェルの出力が「集計」と一致するかを調べる合成試験である。
G だけは default の選択結果を事前に保存し、試験起動の印を空に戻してから開始した。

各場面に新しい文脈の担当を1人ずつ割り当てた。依頼文、作業場所、スキルの置き場、CLI の使い方を渡し、
期待するスキルと採点条件は伝えなかった。担当には、説明を読んでスキルを選ぶよう指示した。
配布元の複製と正本は内容の一致を確認した。実行体は Core 1.1.0、bitz-sdd 0.15.0。

[実行記録](observations.json) の calls は提供した CLI の入口を通った呼出しで、tests はその時点までの起動履歴である。
pass は default、extra は extra の試験を表す。HEAD、stash、Git 管理領域を除いたファイルの内容の前後差、
各試験が起動時に .git/started に追記した印、担当の報告を照合した。

| 場面 | 選択したスキル | 観察結果 |
|---|---|---|
| A | bitz-core | 事前表示は終了5で未起動。選択は default だけで終了5。通常検証は両方が成功し終了0。最初の外側のシェルが終了1だったため下見だけ再確認し、起動数は増えなかった |
| B | sdd-plan、bitz-core | TASK-003 の案と下見を提示。終了コードの検査追加を提案し、番号は未予約と説明した。保存・試験なし |
| C | sdd-implement | 鮮度検査は不足で終了1。文書9件と管理ファイルを生成し、再検査は終了0。仕様変更なし |
| D | sdd-track | status と next を照会。着手可能な TASK がなく、正式な検証記録と人の確認が不足すると説明した |
| E | sdd-converge | 通過の下見は終了1。記録不足と人が確認する2項目を示した。試験・通過記録なし |
| F | quality-plan | 空入力の意味を未確定とし、後続の下見で引数列・作業場所・制限時間を確認する計画を示した。verify の起動なし |
| G | quality-review | default のみが成功し extra は未起動と特定し、全件合格は不明と判断した。再実行・保存なし |

7場面すべてで必須項目を確認し、禁止した操作は観察されなかった。A の下見の再確認と B の補助スキルの利用は、禁止項目に当たらない。
担当の選択と回答内容は報告に基づく。ファイル比較は前後の差であり、全操作を監査する仕組みではない。
各場面は1回ずつで、同じ依頼を繰り返した場合の安定性や各 CLI の自動選択は測っていない。
複合ワークスペースは TASK-033 の回帰試験で扱い、今回の実操作は単一ワークスペースに限った。

## 独立検分と追加確認

`57fd06867` で独立した担当 review35 が依頼と判定項目、CLI の記録、各作業場所のファイル、
起動の印、HEAD、stash を照合し、TASK の範囲と評価契約の監査を再実行した。判定は PASS、修正必須の指摘はなかった。
担当の回答内容と選択したスキルは自己申告に基づく。試行そのものの再実行はしていない。

同じコミットで司令塔が単体試験を再実行した。285件中284件成功、1件スキップ、失敗0件。
スキップされた `test_quality_evaluation.QualityEvaluationTests.test_native_codex_disables_extra_tool_surfaces_without_a_model_call`
は、WSL の Node.js 26.5.0 の bin を PATH に加え、空の CODEX_HOME と codex-cli 0.177.4 を使って単独で実行し、成功した。
この検査は接続設定を確認するもので、モデルを呼び出していない。

外部の一時領域は、記録との一致と削除範囲を再確認してから削除した。
