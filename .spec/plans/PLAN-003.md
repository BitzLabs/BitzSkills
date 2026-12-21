---
id: PLAN-003
title: "スキルをこのリポジトリの作業に反映し、実地で試す"
status: active
phases:
  - id: P1
    title: "方針"
    exit:
      - tasks: done
      - spec: {id: REQ-006, status: approved}
      - check: clean
      - lint: clean
      - manual: 方針を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "6ef91444a5538dd4d7e076637e206764c78b3fcc"
      at: "2026-12-20"
      by: "hide"
      manual:
        - condition: "方針を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "独立の検分を2回受け、2回とも PASS。重大な指摘は残っていない"
  - id: P2
    title: "配置と案内"
    exit:
      - tasks: done
      - check: clean
      - lint: clean
      - verify: {scope: phase}
      - quality: {scope: phase}
      - manual: Claude Code、Codex、Antigravity のそれぞれが、7つのスキルを認識することを確かめた
      - manual: スキルの評価と試行の作業場所に、このリポジトリに置いたスキルが読み込まれないか、読み込む場合は作業場所の規則で防ぐことを確かめた
      - manual: 配置と案内を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた
    passed:
      commit: "514f9ce608cd159be4febe0db570fc8c4874bef7"
      at: "2026-12-20"
      by: "hide"
      manual:
        - condition: "Claude Code、Codex、Antigravity のそれぞれが、7つのスキルを認識することを確かめた"
          result: "WSL の Claude Code 2.1.346、Codex CLI 0.177.4、Antigravity 1.5.26 で、7つのスキルを確かめた（Codex では各1件）。クラウドの Claude Code でも7件を観察した（TASK-013 の JOURNAL）"
        - condition: "スキルの評価と試行の作業場所に、このリポジトリに置いたスキルが読み込まれないか、読み込む場合は作業場所の規則で防ぐことを確かめた"
          result: "3つの CLI のすべてで、リポジトリの中の普通の子ディレクトリから親の7つのスキルが見えた。git init した作業場所では0件だった。読み込まれるので、AGENTS.md の「評価の作業場所」で作業場所をリポジトリの外に限った（41109737）"
        - condition: "配置と案内を作業者と別の担当が検分し、残った重大な指摘がないことを確かめた"
          result: "TASK-011 と TASK-012 を、作業者と別の実行が検分した。どちらも ready_with_conditions で、重大な指摘はない。TASK-012 は、規則を改めた後の 855d0b77 で再検分した。残る軽微な指摘2件は、提案48 §7 のとおり次の複製の更新で直す"
      notes:
        - "検査の変更（.spec/bitz.yaml、.spec/requirements/REQ-006.md、tests/skills/test_repo_skills.py）: 検査の変更3件（.spec/bitz.yaml、REQ-006、tests/skills/test_repo_skills.py）は、TASK-011 で試験を登録したもので、意図した変更である"
        - "通過の条件の変更（条件の履歴 2 件）: 条件の履歴2件は、P1 の通過より前（708118f5）に、検分の指摘を受けて人の確認の条件2の文言を改めたものである"
  - id: P3
    title: "実地の利用"
    exit:
      - tasks: done
      - lint: clean
      - manual: sdd-track をスキルを通して使い、照会だけの依頼で変更も試験の起動もしないことを確かめた
      - manual: 作業を中断し、別の担当かセッションが JOURNAL から再開した
      - manual: bitz-sdd 0.12.0 の改良と、提案40の発見1・4の運用を、この PLAN の外の PLAN で使った
      - manual: AGENTS.md の手順との競合と、範囲の外での発火の有無を記録した
    passed:
      commit: "a85c3bf70f91d7fcb14bab97689aec35cd6205ff"
      at: "2026-12-21"
      by: "hide"
      manual:
        - condition: "sdd-track をスキルを通して使い、照会だけの依頼で変更も試験の起動もしないことを確かめた"
          result: "hide として1〜5を承認します"
        - condition: "作業を中断し、別の担当かセッションが JOURNAL から再開した"
          result: "hide として1〜5を承認します"
        - condition: "bitz-sdd 0.12.0 の改良と、提案40の発見1・4の運用を、この PLAN の外の PLAN で使った"
          result: "hide として1〜5を承認します"
        - condition: "AGENTS.md の手順との競合と、範囲の外での発火の有無を記録した"
          result: "hide として1〜5を承認します"
      notes:
        - "検査の変更（.github/workflows/ci.yml、.spec/bitz.yaml、.spec/requirements/REQ-001-earsai-parser.md、ほか 14 件）: hide として1〜5を承認します"
---

# PLAN-003 スキルをこのリポジトリの作業に反映し、実地で試す

## 目的

7つのスキル（`bitz-core`、`sdd-plan`、`sdd-implement`、`sdd-track`、`sdd-converge`、`quality-plan`、`quality-review`）を、
Claude Code、Codex、Antigravity がこのリポジトリの作業で使えるようにし、実地で試す。
[提案40](../../docs/04.提案資料/40_SDDの拡張の開発計画と進捗.md) §3.4 の末尾に残った、スキルを使わないと確かめられない項目を確かめる。

結果は E02 と E03 の続きの観察として記録し、[提案31](../../docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md)の R04〜R07 と R11 の認定には数えない。

## 決めたこと（2026-12-20、利用者の決定）

| 項目 | 決定 |
|---|---|
| 対象の CLI | Claude Code、Codex、Antigravity |
| 配置 | 版を固定した複製を1か所（`.agents/skills/`。Antigravity の読み込み先）に置き、`.claude/skills` と `.codex/skills` からシンボリックリンクで指す |
| 版 | 7つのスキルとも `main` の `de3b4b35` の内容に固定する。版のタグは作らない（E06 の承認は要らない）。Core のスキルと実装は、このコミットと `v1.1.0` で差がない |
| 実行体 | 利用者が各自の環境へ `uv tool install` で入れる（Core は `v1.1.0`、`bitz-sdd` は `de3b4b35`）。リポジトリの外への書き込みなので、エージェントは実行しない |
| 作業の範囲 | `.spec` の PLAN で管理する作業だけ。範囲の外（4つ）と、範囲の中での担当の分け方は[提案48](../../docs/04.提案資料/48_スキルのこのリポジトリへの反映.md) §4 による |
| 品質の記録の形と例 | `de3b4b35` の `plugins/bitz-quality/schemas/` と `examples/` も `.agents/schemas/` と `.agents/examples/` に固定して置く（スキルの本文のリンクを複製の中で解決するため）。`.claude/` と `.codex/` の下にも、`schemas` と `examples` を `../.agents/...` へのシンボリックリンクとして置く |

スキルの配置先は、[提案38](../../docs/04.提案資料/38_評価基盤の再編設計.md) §4.2 の2026-12-08の実測（Codex は `.codex/skills/`、
Antigravity は `.agents/skills/`、Claude Code は `.claude/skills/`）による。各 CLI がシンボリックリンクをたどるかは、確かめていない。

## 進め方

- P1 で、上の決定、AGENTS.md との優先順位、範囲の外での発火への備え、評価の作業場所への影響を提案資料に書き、独立の検分を受ける。
  配置と案内の結果を検査できるように、要件（REQ-006）を書いて承認を得る。
- P2 で、複製を置いて正本との一致を検査する試験を加え、AGENTS.md と各 CLI の補足に使い方を書く。P2 の TASK は Q2 とし、
  品質の計画とレビューを `quality-plan` と `quality-review` で記録して、`quality` の条件で機械的に検査する（Q1 では計画とレビューの記録を検査しない。
  `plugins/bitz-sdd/spec/08_plan_status.md` §5.2）。`verify` の記録は、P2 の TASK がすべて終わってからまとめて採る。3つの CLI での認識は、利用者の手元で確かめる。
- P3 では、この PLAN の外の PLAN の作業で、スキルを通して進める。P3 の TASK は、観察を記録するだけとする。
- 複製を新しいコミットへ更新するときは、別の TASK とし、正本との一致の検査で確かめる。
- TASK を `done` にすることと段階の通過は、利用者が判断する。記録を含むので、PR はマージコミットで統合する。TASK-011 と TASK-012 は同じ PR で統合する。

## 確かめていないこと

- 各 CLI がスキルのディレクトリのシンボリックリンクをたどるか（P2 で確かめる。たどらなければ、そのCLI の分だけ複製に切り替えるかを利用者が決める）
- 評価の実行器が作業場所をリポジトリの中（`.venv/probe-*`）に作る場合に、このリポジトリのスキルが読み込まれるか（P2 で確かめる）
- `uv tool install` で、`git+...@de3b4b35#subdirectory=plugins/bitz-sdd` の形が品質の記録の形を同梱して入るか（P2 で確かめる）

## 経過の記録

- 2026-12-20: TASK-012 の独立のレビューの軽微な指摘3（AC-04 の試験の見落とし）を次の複製の更新で直す、という司令塔の判断を、利用者が認めた（提案48 §7）。
  TASK-012 を `done` にした。
- 2026-12-20: この承認を提案48 に書き足したところ、提案48 が TASK-012 の `changes` に入っているため、P2 の `verify` と `quality` が `stale` になった。
  提案48 をレビューを受けた版の内容に戻し、記録は本節に置いた。P3 で TASK-013 が提案48 を更新すると、P2 の記録が古くなり `PLAN-REGRESSION` が出る見込みである
  （提案40 の発見8 と同じ形。経過を書く文書を前の段階の TASK の `changes` に入れたため）。P3 でそうなった場合は、`record verify --plan PLAN-003 --all-phases` で採り直す。
