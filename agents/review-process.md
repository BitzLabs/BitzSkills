# レビューの進め方

`reviewer`にレビューを頼む時に読む。Core の作業と、PLAN で管理しない作業にも当てはまる。

- 要否と例外、後に回せる条件、種類、深さ、担当の選び方、依頼文、結果の扱い、再レビュー、記録は、[独立のレビューの頼み方](../.agents/skills/quality-review/references/requesting-reviews.md)（以下「資料」）に従う。
- 担当の起動と、担当に求める水準は、[担当の起動と定義](../.agents/skills/quality-review/references/agent-definitions.md)に従う。
- 担当の行動は、[`agents/reviewer.md`](reviewer.md)による。

本書には、このリポジトリだけの追加と違いだけを書く。資料と食い違えば、本書に従う。理由と経緯は[提案50](../docs/04.提案資料/50_GitHub支援の開発の振り返りとスキル・レビューの改善案.md)と ADR-115 にある。

## 資料の言葉の読み替え

| 資料の言葉 | このリポジトリでは |
|---|---|
| 作業、作業の計画に載る作業 | `.spec`の TASK。帯は`x-risk`と`plan.json`にある |
| 道具が生成した生成物 | `bitz-sdd doc build`の生成物 |
| 記録 | JOURNAL、verify の記録、品質の記録、試行の記録 |
| 進捗だけの文書と、状態だけの変更 | TASK と PLAN の`done`、段階の通過の記録、レビューを受けた REQ・TECH・ADR・提案資料に、利用者の判断を写すもの |
| 規則の文書だけの変更 | 提案資料だけの変更も含む |
| 統合の単位 | PR |
| 使い捨ての置き場 | `.venv/probe-review-<名前>/`。消し方は[使い捨ての検証](verification.md#使い捨ての検証) |
| 担当の文脈が長くなった | 目安は約30万トークン |

## 後に回さない守りの設定

資料が、後に回す選択肢を示さないとする3つは、利用者から求められても後に回さない。そのうち守りの設定は、このリポジトリでは次を指す。

- `AGENTS.md`のガードレール、「レビューの実施」、本書、`agents/reviewer.md`
- 資料とひな形の正本: `plugins/bitz-quality/skills/quality-review/references/`の`requesting-reviews.md`、`reviewer-conduct.md`、`agent-definitions.md`、`standing-rules.md`、`standing-rules-setup.md`、`plugins/bitz-sdd/skills/sdd-implement/references/`の`delegation.md`、`extension-cli.md`、`standing-rules.md`、`standing-rules-setup.md`、`plugins/bitz-github/skills/github-pr/references/`の`standing-rules.md`、`standing-rules-setup.md`
- 固定した複製とその記録: `.agents/skills/`、`.agents/skills-pin.json`
- `.claude/`と`.codex/`の権限と hook、方針ファイル（`.github/bitz-github.toml`）、CI の権限、検査を外すか弱める変更

## 種類と深さの違い

- 使う範囲（`AGENTS.md`）の中の TASK のレビューは、`quality-review`で行う。範囲の外と、TASK のない変更では、担当は`agents/reviewer.md`と、そこから示す資料だけを使う。
- Gate と Step の判定は、それぞれの手順による。
- `plan.json`と`review.json`は、Q2 以上の TASK だけで作る。草案と、TASK のない変更では、帯によらず回の記録だけとし、品質計画を求めない。
- 使う範囲の外の Q2 以上の TASK（Core など）でも、この2つを作る。段階の通過に要るためである。スキルの手順には従わず、`.agents/schemas/`の形で、`plugins/bitz-sdd/spec/08_plan_status.md` §5.2 が見る項目を、事実のとおりに書く。
- `plan.json`は司令塔が、`review.json`は担当が書く。担当の案の文を新しい担当にも見せた時は、続きの担当が、その結果も読んで`review.json`を書く。
- Q3 で、2つの担当と最終の証拠のどれを`review.json`に置くかは、最初の Q3 の TASK の前に決める。
- 最終の証拠のレビューは、Q2 以上の TASK だけで、PR の CI が終わった後に受ける。
- 外のサービスに出る変更のうち、Issue のひな形は作業ブランチの版で確かめられる。ラベルとリポジトリの設定は確かめられない。

## 担当と見方の違い

- 担当は、`reviewer`の定義を名指しして起動する。CLI ごとの設定の値と指定は、`CLAUDE.md`と`.codex/instructions.md`による。
- `AGENTS.md`、`CLAUDE.md`、`.codex/instructions.md`、`agents/`の規則を変えた時は、事情を知らない担当に使わせる代わりに、実際に起きる場面を依頼文にいくつか示し、答えが1つに決まるかを担当に確かめてもらう。配布するスキルの手順は、資料のとおり、事情を知らない担当に使わせる。

## 依頼文の違い

- 「読む資料」には、`agents/reviewer.md`を書く。
- 担当に`github-pr`、`github-issue`、`github-setup`を使わせない。`quality-review`を使わないとは書かない。
- 使う範囲の外の TASK で`review.json`を求める時は、作り方の場所に、`SKILL.md`でなく`.agents/schemas/`と`plugins/bitz-sdd/spec/08_plan_status.md` §5.2 を書く。担当は、`SKILL.md`を読まないことを理由に、作るのをやめない。

## 記録の置き場

- **Q2 以上の TASK**: `.spec/extensions/bitz-quality/<TASK-ID>/`に置き、TASK の`changes`に入れておく。回の記録は`rounds.md`に書き足し、所見の全文は回ごとの不変ファイル`round-<回>.md`に置く（既存の`diff-review.md`を持つ過去の TASK はそのままとする）。依頼文は`request-<回>.md`とする。
  `rounds.md`と依頼文は、`review.json`の証拠に数えない。最終の証拠の回は、所見を`round-<回>.md`に書き、実質変更がなければ元の`subjectCommit`を保ったまま記録・ハッシュ・CI の結果を照合して`review.json`を更新する。
- **ほかのレビュー**（Q0 と Q1 の TASK、草案、TASK のない変更）: 回の記録を PR の本文に、依頼文と所見の全文を PR のコメントに書く。公開の書き込みなので、`github-pr`の承認の範囲で行う。
  PR がまだなければ`.venv/probe-review-<名前>/`に置き、PR に書くまで消さない。コメントは、統合の承認を求める前に、全部の回をまとめて書いてよい。
- `.spec/`に置く記録も公開される。直していない安全の弱点は、`review.json`の`findings`を含めて、資料の「公開する記録に書かないもの」に従う。この扱いは、`quality-review`の本文の、所見の書き方より優先する。
- 「読んだ資料」には、`quality-review`の`SKILL.md`の blob の ID も書く。使わなければ理由を書く。
- 記録のコミットは、直しのコミットと同じプッシュにまとめる。

## 急ぐ直し

規則を急いで直す時は、ここか、関わる`agents/`の文書に、日付を付けて書く。書いた時から効く。次に固定先を進める時までに、一般の規則は正本（`plugins/`）に移し、ここから消す（ADR-115）。
ただし、例外を足すか守りを緩めるものは、独立のレビューを受けて統合するまで使わない。

- 2026-12-30（次の固定先更新時にここから消す。正本 `plugins/bitz-quality/skills/quality-review/references/requesting-reviews.md` へ反映済み）:
  - 担当の案の文を採った時の新しい担当の確認はその文と周辺の整合に絞り、文脈超過で担当を替えた差分の再レビューでは未変更の必須証拠をハッシュ一致と差分影響なしの確認（`revalidated` を含む）で確かめる。
  - 同一 PR・同一コミット・同一 CI に含まれる複数の Q2 TASK の最終の証拠は、いずれの TASK も作っていない1つの独立した担当（会話を継がせずに起動）で束ねて検分し各 TASK の `review.json` を更新する（Q3 は資料の表による）。
  - `critical` と `major` が 0 件になった後の `info` や影響の小さい `minor` は直さない理由の記録または後続送りとし（直した場合は再レビューを受ける）、確定回の記録がまだない間の `not_ready` / `unknown` 途中回では `review.json` を作らず確定回と最終の証拠の回で作る（すでに確定回の記録がある後に `not_ready` / `unknown` になった場合と最終の証拠の回では判定によらず更新する）。
