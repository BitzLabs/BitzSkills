# TASK-054 レビューの依頼（2回目）

```text
種類: 差分の再レビュー
回: 2。担当: 新しい（1回目の担当の文脈が、約30万トークンの目安を超えたため）
作業場所: .worktrees/plan-016-p2-adr-baseline、ブランチ feat/plan-016-p2-adr-baseline、PR 583
対象のコミット: 5c01fb80e681a3fcd370c86d43758cc617baf4f1。基準（前の回の後）: ba127f82a49350d0e7e014060ef9d407d917bdbf
起点: REQ-024、TASK-054、PLAN-016 の P2。品質の帯: Q2
品質計画: .spec/extensions/bitz-quality/TASK-054/plan.json。直しは司令塔が行った
証拠: 必須は plan.json の evidencePlan の7件。
  取得済み: requirements、quality-plan、diff-review（1回目）、
    verify-record（.spec/extensions/bitz-sdd/TASK-054/observations/verify-5c01fb80e681a3fcd370c86d43758cc617baf4f1.json）
  不足: tools-regression と conformance-audit（この回で担当が実行する）、pr-ci-log（直した後の CI を待っている）
変えたもの:
  .spec/decisions/ADR-071.md、ADR-022.md、ADR-053.md、ADR-068.md: 要約タグ（[DECISION] か [RATIONALE] の1行ずつ）
  .spec/decisions/ の superseded 9件（ADR-002、003、004、006、007、008、017、030、032）: 解除したリンク55件に旧パスを残した
  tests/tools/test_self_adr_baseline_spec.py: リンク先の照合、旧112ファイルのハッシュ、旧パスの期待値、ADR-112 以降の許容
  docs/: bitz-sdd doc build の生成物（独立のコミット 5c01fb80e）

評価してほしい解釈:
  - 「旧文書名・旧パス」（REQ-024 AC-02）を、リポジトリのルートからの旧パス（末尾が旧文書名）で満たすと読んだ
  - 「旧 10_決定記録/（112 ファイル）の内容を変更も削除もしない」（AC-01）を、README.md の行の追加も認めないと読み、新しい ADR は .spec/decisions/ に加えるものとした
分かっている限界:
  - AGENTS.md は、今も新しい ADR を旧ディレクトリに加えるよう書いている。TASK の changes の外なので、利用者の判断を待つ
  - 別のブランチ spec/ci-self-spec-tests に、旧ディレクトリに置いた proposed の ADR-112 がある。このまま統合すると、新しい試験が落ちる
  - ADR-112 以降を正本に加えた場合の試験は、その ADR のリンクを外した写しで1回だけ試した
特に疑ってほしい所:
  - 直した要約4件が、別の意味のずれを持ち込んでいないか（Decision の本文の全体と照合する）
  - リンク先の期待値を導く関数が、実物に合わせて書かれ、REQ-024 AC-02 の規則と違っていないか
  - ADR-112 以降の許容で、111件についての検査が弱くなっていないか
  - 旧パスの追記で、本文の意味、表、改行が崩れていないか
選んだ見方: 自分で再現する、壊して確かめる、前の版と比べる
前の回の所見と処置: .spec/extensions/bitz-quality/TASK-054/rounds.md と .spec/extensions/bitz-quality/TASK-054/diff-review.md

実行する検査:
  bitz check --full / bitz-sdd lint / bitz-sdd doc build --check
  実装の直し e9b4bfeda の境界: 使い捨ての置き場に写しを作り、その版で bitz check TASK-054 --base ba127f82a
  tests/tools/test_*.py を1ファイルずつ、同時に6つまで:
    uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py <ファイル>
  uv run fixtures/core/validate_conformance.py --jobs 8
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-task-054-review2/
成果物: .venv/probe-review-task-054/diff-review-2.md（2回目の所見の全文と、実行したコマンドと出力）
  review.json は、CI の後の最終の証拠の回で書く
```
