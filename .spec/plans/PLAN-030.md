---
id: PLAN-030
title: "スキルと CLI を、ほかのプロジェクトに導入して使えるようにする（提案52）"
status: done
relations:
  related:
    - ADR-016
    - ADR-115
    - REQ-036
    - TECH-005
    - PLAN-026
phases:
  - id: P1
    title: "導入の方法を調べる"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - manual: "Claude Code、Codex、Antigravity のそれぞれに、導入できた形か、確かめられない理由があり、1系と名前を分けるかを決める材料がある"
    passed:
      commit: "1a37ed918f755d40f1a0e8b6915dd105f36b8a16"
      at: "2026-12-27"
      by: "Hide"
      manual:
        - condition: "Claude Code、Codex、Antigravity のそれぞれに、導入できた形か、確かめられない理由があり、1系と名前を分けるかを決める材料がある"
          result: "確認した。問題ない"
  - id: P2
    title: "決定と要求"
    exit:
      - spec: {id: ADR-116, status: accepted}
      - spec: {id: ADR-117, status: accepted}
      - spec: {id: REQ-037, status: approved}
      - spec: {id: REQ-038, status: approved}
      - spec: {id: REQ-039, status: approved}
      - check: clean
      - lint: clean
      - manual: "独立の検分で、ADR と要求の草案に `critical` と `major` の指摘が残っていないことを確かめ、利用者が承認した"
      - manual: "この後の段階と、PLAN-026 の P5（正式な評価を始めるかの判断）の、どちらを先にするかを利用者が決めた"
    passed:
      commit: "43646f8680a04bce1872e16062b43b20e596085c"
      at: "2026-12-28"
      by: "Hide"
      manual:
        - condition: "独立の検分で、ADR と要求の草案に `critical` と `major` の指摘が残っていないことを確かめ、利用者が承認した"
          result: "確認した。問題ない"
        - condition: "この後の段階と、PLAN-026 の P5（正式な評価を始めるかの判断）の、どちらを先にするかを利用者が決めた"
          result: "確認した。P3 以降を PLAN-026 の P5 より先に進める"
      notes:
        - "検査の変更（.spec/extensions/bitz-doc.yaml）: 確認した。問題ない"
        - "通過の条件の変更（条件の履歴 4 件）: 確認した。問題ない"
  - id: P3
    title: "導入の道筋を直す"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "見本のプロジェクトに、P1 で導入できると分かった CLI ごとにスキルを導入し、`bitz` と `bitz-sdd` を導入できた。確かめられなかった CLI は、README と TECH-005 に、確かめていないと書いた"
      - manual: "版のタグを付けた後に（利用者がタグを見送ると決めた場合は、手順を直した後に）、README と TECH-005 に書いた手順のままで、もう一度導入できた"
    passed:
      commit: "69c2a475b3fb257dab5662cae9d957004dda3261"
      at: "2026-12-28"
      by: "Hide"
      manual:
        - condition: "見本のプロジェクトに、P1 で導入できると分かった CLI ごとにスキルを導入し、`bitz` と `bitz-sdd` を導入できた。確かめられなかった CLI は、README と TECH-005 に、確かめていないと書いた"
          result: "確認した。問題ない"
        - condition: "版のタグを付けた後に（利用者がタグを見送ると決めた場合は、手順を直した後に）、README と TECH-005 に書いた手順のままで、もう一度導入できた"
          result: "確認した。問題ない"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/requirements/REQ-037.md、.spec/requirements/REQ-039.md、ほか 5 件）: 確認した。問題ない"
  - id: P4
    title: "常に守る決まりを配布し、このリポジトリでも使う"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "見本のプロジェクトで、計画から完了までを1回通し、使う CLI ごとに決まりが読まれたことを確かめた"
      - manual: "替える前の `AGENTS.md` の規則と突き合わせ、行き先のない規則がないことを、独立の担当が確かめた"
    passed:
      commit: "b008ecdcdb479a1db3171ceabf3e1da2272a6aa8"
      at: "2026-12-29"
      by: "Hide"
      manual:
        - condition: "見本のプロジェクトで、計画から完了までを1回通し、使う CLI ごとに決まりが読まれたことを確かめた"
          result: "TASK-110 の証拠（session-runs.md、提案52 §11）と独立レビュー（ready）で確認した（sdd-converge で下見）"
        - condition: "替える前の `AGENTS.md` の規則と突き合わせ、行き先のない規則がないことを、独立の担当が確かめた"
          result: "TASK-111 の規則一覧（rules-inventory.md）と前版突合・独立レビュー（ready）で確認した"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/extensions/bitz-doc.yaml、.spec/requirements/REQ-015.md、ほか 7 件）: P3 通過後の検査・試験ファイル変更10件（test_standing_rules.py・test_agent_rules.py 等）を確認した。問題ない"
  - id: P5
    title: "気付きを仕分ける"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: "P3 から書いた気付きを「直す」「続ける」「見送る」に分け、「直す」に行き先があることを確かめた"
      - manual: "見本のプロジェクトで、スキルに書いた集め方のとおりに、気付きを集められた"
    passed:
      commit: "e4ebc64b19733a13c994d8cb20e910c6d2e580a7"
      at: "2026-12-29"
      by: "Hide"
      manual:
        - condition: "P3 から書いた気付きを「直す」「続ける」「見送る」に分け、「直す」に行き先があることを確かめた"
          result: "TASK-130 で延べ40件を仕分け、直す7項目すべてを GitHub Issue #635〜#641 に起票し提案52 §13.2 に記録したことを確認した（sdd-converge で下見）"
        - condition: "見本のプロジェクトで、スキルに書いた集め方のとおりに、気付きを集められた"
          result: "TASK-130 でリポジトリ外の見本プロジェクトにて Claude Code 2.1.355 で気付き収集・除外6種・未修正弱点分離を確認した（提案52 §13.1、sample-project-run.md）"
      notes:
        - "検査の変更（.spec/requirements/REQ-039.md、tests/skills/test_feedback_guidance.py）: P4 通過後の検査・試験ファイル変更2件（REQ-039.md の AC-03/AC-04 登録、test_feedback_guidance.py の試験追加）を確認した。問題ない"
---

# PLAN-030 スキルと CLI を、ほかのプロジェクトに導入して使えるようにする（提案52）

## 目的

スキル作りの目的は、別のプロジェクトでも活用できることである（2026-12-27、利用者の指示）。
[提案52](../../docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md) の裁定（Q1〜Q7）に従い、導入の道筋、常に守る決まり、気付きの順に整える。調べた障害（F1〜F8）、決めたこと、段階ごとの内容は提案52 にあり、本書には写さない。
段階の番号は、裁定の時の P0〜P4 を、PLAN の形に合わせて P1〜P5 にした。

## 進め方

- 本書は、独立の検分の後、利用者の承認を得て `active` にし、同じ作業で P1 の TASK を作る。P2 で `spec` の条件を加えた時は、`plan pass` で、条件の変更として利用者の確認を受ける。
- **P1**: 公式文書を読み、手元の CLI で確かめる。文書で読んだこと、動かして見たこと、推測を分け、CLI の版と日を付けて、提案52 に加える。
  CLI の起動と、リポジトリの外への書き込み（利用者の設定への登録を含む）は、その前に、回数、場所、戻し方を示して承認を得る。
- **P2**: P1 の結果を根拠に、ADR-016 と ADR-115 の部分改訂、導入と決まりのひな形の要求、気付きの書き方の草案を書く。起票した文書の ID を、本書の P2 の条件（`spec`）に加える。
  改める ADR には、効き始める時（配布の入口は P3、常に守る決まりは P4 の変更の統合）と、それまでは今の `Decision` に従うことを書く。
  導入の定義の名前と置き方も、P1 の結果（提案52 §6.5）を見て利用者が決める。プラグインの名前を変えるなら、ADR-045 と ADR-091 の部分改訂も含める。
- **P3〜P5**: 段階ごとに PR を分ける。TASK は、前の段階を通過した後に作る。P3 の版のタグと公開は、統合の後に、別に承認を得て行う。
  P3 は、統合、タグの承認と作成、定義がそのタグを指すようにする変更の統合、書いた手順での確認の後に通過する。タグを見送る場合は、利用者が決め、README と TECH-005 を、その時に使える手順に直す。見送りは Q7 の裁定（版のタグで固定する）を変えるので、理由と、いつ見直すかを提案52 に書く。ADR-116 と REQ-037 も、利用者の承認を得て改める。
  P4 と P5 も、統合の後に、承認を得て組合せのタグを付け、定義を進めてから通過する。P4 では、同じ変更でルートの README に囲みのことを書く（REQ-038 の AC-09）。
  P4 では、次も行う（提案52 §10）。このリポジトリの固定した複製と、導入した2系の両方がある時に、どちらのスキルが使われるかを確かめる。その結果を示して承認を得てから、利用者の設定に2系を登録する。登録を確かめた後に、承認を得て、1系の控えを消す。
  P4 の TASK を終えた後に、その成果の欠陥が見つかれば（TASK-110 の中で直すと決めたものを除く）、この段階に加えた新しい TASK で直し、進行中の TASK の `requires` に加える。直した後は、固定先を進め直し、影響する確認をやり直し、古くなった証拠を採り直す。TASK-110 の中で直した時も、確認と証拠は同じに採り直す。
  この段階の変更で、通過した段階の verify と品質の証拠が古くなれば、P4 の通過の前に採り直す。前のタグの後に版を上げたプラグインは、次のタグまで、もう一度上げなくてよい。
- **P5**: 気付きは P3 から、決めた書式で書く。
- 承認済みの TECH-005 と REQ-036 の意味は、それを満たす変更と同じ段階で、利用者の承認を得てから改める。
- 見本のプロジェクトは、このリポジトリの外に作る。

## 非目標

- ADR の全件の書き直し
- 新しいスキルの追加、7つのスキルの `description` の変更（要ると分かれば P2 で示す）
- 気付きを集計する CLI
- スキルの正式な評価（PLAN-026、提案31）
- 1系を使い続けられるようにすること。1系の利用者は本人だけなので、P3 で、分けた設定で2系の導入を確かめた後、定義を `main` に統合する前に、消えるものを示し、承認を得て外す（2026-12-27、利用者の判断。順序は提案52 §6.5）
