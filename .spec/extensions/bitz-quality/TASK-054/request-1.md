# TASK-054 レビューの依頼（1回目）

```text
種類: 実装
回: 1。担当: 新しい
作業場所: .worktrees/plan-016-p2-adr-baseline、ブランチ feat/plan-016-p2-adr-baseline、PR なし（依頼の直後に作る）
対象のコミット: 7f0102e0a7297dc7ceaf694d3fb210a14f885f85。基準: 687d839b4aadec4bec2c8db22d181e4580769a33
起点: REQ-024、TASK-054、PLAN-016 の P2。品質の帯: Q2（TASK の x-risk と品質計画）
品質計画: .spec/extensions/bitz-quality/TASK-054/plan.json。実装の担当の実行 ID: 不明（別の会話で実装され、記録がない）。
  受け取り、試験の計数の直し、accepted への変更、コミットは、この依頼を書いた司令塔が行った
証拠: 必須は plan.json の evidencePlan の7件。
  取得済み: requirements（context-TASK-054.json）、quality-plan（plan.json）、
    verify-record（.spec/extensions/bitz-sdd/TASK-054/observations/verify-a63bde751e4f4b42bae6675058e2b754600223c7.json）
  不足: tools-regression と conformance-audit（司令塔が手元で実行したが、出力を記録のファイルにしていない。担当が実行する）、
    diff-review（この依頼の成果物）、pr-ci-log（PR の CI の後に採る。最終の証拠の回で見る）
変えたもの:
  .spec/decisions/ADR-001.md〜ADR-111.md: 旧 docs/02.設計書/10_決定記録/ からの移管。要約タグ2行の追記、リンクの変換と解除、箇条書きの記号6行、ADR-107 の H1
  .spec/extensions/bitz-doc.yaml: REQ-024 と decisions 章（100件）
  .spec/glossary/10-flow.yaml: 5語の definedBy を ADR-108 にした
  .spec/requirements/REQ-024.md: tests の登録
  tests/tools/test_self_adr_baseline_spec.py: 新しい試験
  tests/tools/test_self_tech_baseline_spec.py: 用語集の昇格数の期待値（193語から、ADR-108 の5語を加えた198語へ）
  .spec/plans/PLAN-016.md: P1 の通過の記録（TASK の着手の前のコミット）
  .spec/journal/TASK-054.md、.spec/extensions/bitz-quality/TASK-054/、.spec/extensions/bitz-sdd/TASK-054/: 記録
  docs/: bitz-sdd doc build の生成物（独立のコミット a63bde751）
  1d2be5301: origin/main の取り込み（競合なし）

評価してほしい解釈:
  - 旧 ADR の既存の切れリンク「55件」を、重複を除いた URL の数（37）でなく、本文での延べ数と読んだ
  - superseded の ADR の要約タグは、後の改訂を反映せず、その ADR の決定の時点の内容を書くものと読んだ。部分改訂された accepted の ADR も同じとした
分かっている限界:
  - 要約タグ222行のうち、司令塔が Decision の本文と照合したのは14件の ADR だけである。残り97件は、要約を読んだだけである
  - GLOSSARY-FORBID-TERM 23件と ADR-SIZE 12件は、PLAN-016 の決めたこと5により直さない
  - .spec/ の既存の文書に残る旧 10_決定記録/ への95リンクは、構成5で切り替える
  - 利用者による accepted への変更の承認は会話で得た。担当からは JOURNAL の記録しか見えない
特に疑ってほしい所:
  - 要約タグが、決定の意味を変えている、範囲を広げている、理由を作っている。111件すべてを Decision の本文と照合してほしい
  - 試験の正規化（normalize_links_for_adr_parity など）が、本文の改変やリンク先の誤りを見逃す
  - リンクの行き先が、実在はするが、元と違う文書か節を指す（アンカーを含む）
  - 既存の試験 test_self_tech_baseline_spec.py の検出力が、期待値の変更で落ちた
  - 旧 docs/ の手書きの資産への変更
選んだ見方: 自分で再現する、壊して確かめる、前の版と比べる、記録を事実と突き合わせる
前の回の所見と処置: なし

実行する検査:
  bitz check --full / bitz check TASK-054 --base origin/main / bitz-sdd lint / bitz-sdd doc build --check
  tests/tools/test_*.py を1ファイルずつ、同時に6つまで:
    uv run --project plugins/bitz-core --with ruff==0.17.8 --with coverage==7.18.0 python tests/bitz-core/run_test_files.py <ファイル>
  uv run fixtures/core/validate_conformance.py --jobs 8
  python3 plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-054/plan.json
使ってよい外の読み取り: なし
使い捨ての置き場: .venv/probe-task-054-review/
成果物: .venv/probe-review-task-054/diff-review.md（所見の全文と、実行したコマンドと出力）
  review.json は、PR の CI の後の最終の証拠の回で書く
```
