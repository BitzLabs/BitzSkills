# AGENTS.md — BitzSkills 共通ルール

このファイルが全エージェント（Claude Code / Codex / Antigravity）共通ルールの唯一の正。
Claude Code は `CLAUDE.md` のインポート経由で、Codex と Antigravity は本ファイルを直接読む。Codex は作業開始前に `.codex/instructions.md` も読む。
SPEC の状態遷移や SDD フローなどの規範は該当する仕様書・ADR を正とし、本ファイルは上書きしない。齟齬を見つけた場合は仕様書に従い、差異を報告する。

## リポジトリの役割と構成

BitzSkills 2 系の開発リポジトリ。Core 1.0（CLI `bitz`: doctor / context / check / verify、要件記述言語 EARS-AI）を 2026-12-07 に `v1.0.0` で GitHub Release 公開した（ADR-090。PyPI 未登録）。あわせて Core を使うスキル（SDD、品質管理、Git/GitHub 支援）の試作・評価を進めている。

- Core 計画: `docs/04.提案資料/12_Core-1.0実装計画.md` / 変更記録: `plugins/bitz-core/CHANGELOG.md` / 導入: `README.md` / 公開: `agents/release.md`
- スキル計画と進捗: `docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md` / 1.0・1.1 整理: `docs/04.提案資料/34_Coreと評価処理の現状整理と今後の方向性.md`
- 決定記録: `.spec/decisions/ADR-*.md`（閲覧用: `docs/book/decisions.md`、`docs/specs/ADR-*.md`、`docs/archive/ADR-*.md`）
- 用語: `.spec/glossary/*.yaml`（閲覧用: `docs/glossary.md`）、`.spec/technical/TECH-001.md`、`docs/表記規則.md`
- 1 系は `archive/v1`・tag `v1-final` に凍結（読み取りのみ。1 系のルール・スクリプトを持ち込まない。`v1-final` は Core の版タグ `v1.0.0` 等と別）
- 主な構成: `README.md`（導入手順・ADR-116）、`.claude-plugin/`（導入定義）、`docs/`（生成仕様書・提案資料）、`schemas/core/`（契約 JSON Schema 4 件・ADR-113）、`fixtures/`（core / bitz-sdd / quality・ADR-049・099）、`plugins/`（`bitz-core`・`bitz-sdd`・`bitz-quality`・`bitz-github`）、`tests/`（`bitz-core`・`bitz-sdd`・`bitz-github`・`unit`・`tools`・`skills`）、`evals/skills/`、`.spec/`、`.agents/skills/`（固定した複製）、`.venv/probe-*/`（使い捨て検証）、`.worktrees/`（並行作業用 worktree）

## ガードレール

### 禁止（実行しない）

- `rm -rf` / `git reset --hard` / `git clean -f` / `sudo`
- 認証情報・トークン類（`~/.claude/.credentials.json`・`.env` 等）の読み取り・出力
- リモートのタグの削除。統合済みのリモートブランチでもエージェント自身で削除しない（`gh pr merge --delete-branch` も使わない）

### 事前確認が必要（ユーザーの明示承認なしに実行しない）

- リポジトリ外への書き込み・上書き・削除
- 承認済み（`approved`）のREQまたはTECHの意味の変更。ユーザーの明示承認を得てから、`.spec/technical/TECH-004.md`（閲覧用: `docs/specs/TECH-004.md`）に従い、変更と同じ作業で先に`draft`または`outdated`へ戻す。戻した状態は、再承認の前にコミットする（ADR-072）
- ADR の`proposed`から`accepted`への変更。起票は`proposed`で行い、利用者の承認を得てから変える
- 版のタグの作成と push、GitHub Release の作成と変更。Core の版のタグ（`v<版>`）は Gate C を採り直したコミットに付け、公開物はそのコミットから作る（ADR-090）。組合せのタグ（`skills-v<版>`）には Gate C を求めない（ADR-116）。手順は[公開の手順](agents/release.md)による
- `gate-c-minimum.yml`などの手動で起動するワークフローの起動
- 未コミット変更が残っている worktree の強制解除（`git worktree remove --force`）や、未統合コミットがあるローカルブランチの削除

### Git操作の承認

- 上の「禁止」に当たらない次の手元操作と作業ブランチの push は、利用者が許可済みで都度の確認を不要とする。
  - 作業ブランチの作成、add / commit / merge、まだpushしていないコミットのrebase、fetch / pull
  - 作業ブランチを同じ名前のリモートへ送るpush（`git push`、`git push origin HEAD`、`git push -u origin HEAD`）
  - `.worktrees/` 配下への `git worktree add`、および自分が作成した clean な worktree の `git worktree remove`
  - `origin/main` に統合済みと確認できたローカルブランチの削除

`main` の保護は GitHub のブランチ保護で強制する。

### 検証義務

- 他エージェントの「成功しました」という自己申告を信用せず、下記の検証コマンドを自分で再実行する。Step の完了判定・Gate 判定・是正後の「解消済み」判定は、作業者と独立したコンテキストで検分する
- 作業の前に[検証コマンドと CI](agents/verification.md)を読み、対象に応じた試験・監査と記録の条件を確認する。CI の通過だけでローカル検証を省かない

## 使い捨ての検証

- 使い捨ての検証・一時ファイルにはリポジトリ内の `.venv/probe-<名前>/` を使う。リポジトリの外に作らない。OS の一時ディレクトリ（`/tmp` など）にも書かない。手順は[使い捨ての検証の手順](agents/verification.md#使い捨ての検証)による

## 文書の作法
- 表記は `docs/表記規則.md`、用語は `.spec/glossary/*.yaml` と `.spec/technical/TECH-001.md` に従う
- 提案資料を加えたら `docs/04.提案資料/README.md` へ行を足す。ADR（ADR-112 以降）は `.spec/decisions/ADR-<番号>.md` へ置き、`## Decision` 配下に `- [DECISION]` と `- [RATIONALE]`（`comparison`/`architecture` NOTE 参照時は `- [REJECTED]` も）を添える。承認した ADR は `.spec/extensions/bitz-doc.yaml` の `decisions` 章へ加え、ADR 追加・更新時は `bitz-sdd doc build` で生成文書を更新する
- 既存の決定を変えるときは新しい ADR で部分改訂する（ADR-033）。裁定済みの提案資料と ADR の本文は書き換えない。実行して確かめた事実と推測を区別して書く

## 利用者への報告

司令塔は、次の節目で、作業の途中でも、利用者に概要を日本語で伝える。結果を最初に、普通の言葉で書く。書き方と例は[利用者への報告の書き方](agents/user-reports.md)による。

- TASK か段階を始めた時と、終えた時（TASK のない作業では、頼まれた作業を終えた時）
- レビューの結果が届いた時と、その指摘を直した時
- PR を作った時と、統合した時
- 利用者の判断が要る時、作業が止まった時と再開した時、待っていると伝えた結果が出た時

報告は、承認を求めることの代わりにならない。報告のためだけに作業を止めず、判断が要る時だけ返事を待つ。会話が要約された後は、最初の報告や承認依頼を出す前に[利用者への報告の書き方](agents/user-reports.md)を読み直す。

## サブエージェントへの委譲

司令塔（ユーザーが起動したモデル）は計画・タスク分解・仕様の解釈・検収・最終判断に徹し、実作業はサブエージェントへ委譲する。委譲先は役割で選ぶ。モデルやツールの設定は各 CLI の専用定義に置く。
サブエージェントは委譲された作業を実行し、司令塔から指示された場合だけ再委譲する。

| 役割 | 委譲先 | 共通役割定義 |
|---|---|---|
| 仕様から適合 fixture を作る、期待値を改める | `fixture-author` | `agents/fixture-author.md` |
| fixture を通す Core の実装と修正、Core の単体試験 | `implementer` | `agents/implementer.md` |
| 試験の実行と結果の整理、索引の更新、機械的な置換などの定型作業 | `worker` | `agents/worker.md` |
| Step 完了・Gate 判定・「解消済み」主張の独立検分 | `reviewer` | `agents/reviewer.md` |

- ADR、仕様、提案資料の文言は司令塔が書く。仕様の解釈を含むためである
- fixture と Core の実装は別のサブエージェントへ別の指示で委譲する。`fixture-author` には Core のソースを読ませない（ADR-049）
- 順序は、仕様の改訂（司令塔）→ fixture（`fixture-author`）→ fixture の検収と Gate A → 実装（`implementer`）→ 検収と Gate B とする。`implementer` へは確定した fixture を渡す
- 1 ファイルの軽微な作業は委譲せず司令塔が行う
- 指示・行動・報告・受け取り方は[作業の委譲と受け取り](.agents/skills/sdd-implement/references/delegation.md)による（使い捨ては `.venv/probe-<名前>/`、`worker` と `fixture-author` は共通役割定義による）。構造メモと証拠の基準の正本は `quality-plan` の `references/structure-and-tests.md`（ADR-108）
- 各サブエージェントは開始前に本ファイルと対応する共通役割定義を読む。同じファイルを複数エージェントに同時編集させない
- 検収は司令塔が行う。サブエージェントの報告を信用せず、probe・`PYTHONHASHSEED` 変更・実 Git repository で確かめる
- 仕様解釈が必要な点はサブエージェントに決めさせず、司令塔がユーザーへ上げる
- サブエージェントの同時起動は最大6体（環境上限が低ければそちらに従う）。広範な探索は各 CLI 専用の探索エージェントへ委譲する

### レビューの実施

Core の作業と PLAN で管理しない作業も含め、統合する変更とレビュー後に変えた箇所はすべて独立のレビューを受ける。担当は `reviewer` を名指しして会話を継がせずに起動する。このリポジトリの差分、後に回さない守りの設定、深さ、依頼文、記録は[レビューの進め方](agents/review-process.md)による。

## スキルの利用（試行中）

7 つのスキル（`bitz-core`、`sdd-plan`、`sdd-implement`、`sdd-track`、`sdd-converge`、`quality-plan`、`quality-review`）をこのリポジトリで試している（PLAN-003、方針は `docs/04.提案資料/48_スキルのこのリポジトリへの反映.md`）。試行結果は評価の認定に数えない。

### 置き場と版

- スキルは `.agents/skills/` に `.agents/skills-pin.json` のコミット内容で固定している。**`.agents/` の下の複製を直接編集しない**。直すのは正本の `plugins/*/` である
- 置き場、更新手順、実行体の補足、評価の作業場所は[スキルの置き場、版、評価の作業場所](agents/skills.md)による。評価と実操作の試行の作業場所はリポジトリの外に置く

### 使う範囲

- 使うのは `.spec` の PLAN で管理する作業だけとする。次の4つは範囲の外で、スキルが選ばれてもその手順に従わない
  1. Core の fixture と実装
  2. Gate の認定
  3. 版のタグと公開
  4. スキルの評価と実操作の試行の実行
- 食い違えば、本ファイル、`agents/`、固定した複製の資料とスキルの本文の順に従う。食い違いと範囲外で選ばれた場面は提案 48 に記録する
- 配布するスキルを変える PLAN の通過の条件には、このリポジトリの外で確かめたことを加える（提案 52 の Q2）
- 範囲の中でも本ファイルの役割分担は変えない。`fixture-author` と `implementer` は対象を問わずスキルを使わない。範囲内の fixture と実装でも、`sdd-implement` は司令塔が委譲前後の確認（`plan next`、`context`、TASK 境界検査）にだけ使い、実装と試験は委譲する
- レビュー、委譲、文書の番号の確認は、範囲の外の作業、PLAN で管理しない作業、`fixture-author` と `implementer` の作業でも、同じ基準に従う。次の `agents/` の文書か本ファイルが示す固定した複製の資料と、そこから示す参照資料だけを読み、`SKILL.md` へはたどらない。これは、スキルを使うことに当たらない

  | 作業 | 入口 |
  |---|---|
  | レビューを頼む | [`agents/review-process.md`](agents/review-process.md) |
  | レビューの担当として検分する | [`agents/reviewer.md`](agents/reviewer.md) |
  | 作業を委譲し、受け取る | 「サブエージェントへの委譲」と[作業の委譲と受け取り](.agents/skills/sdd-implement/references/delegation.md) |
  | 委譲された実装をする | [`agents/implementer.md`](agents/implementer.md) |
  | 文書の番号を確かめる | [`agents/document-ids.md`](agents/document-ids.md) |

- REQ の承認、TASK を `done` にすること、段階の通過（`plan pass`）は利用者が決める。エージェントは `plan pass` の `--by` を利用者の判断なしに付けない

### 呼ぶ時点

範囲の中の作業では次で呼ぶ（Skill ツールか `SKILL.md` と参照文書を読んで従う。表は書込みや試験の許可を与えない。同じ会話で読んだ後は要約まで読み直さない。コマンド単独実行は呼んだことにしない）。

| 時点 | スキル | 呼ぶ者 |
|---|---|---|
| Core 操作（context 取得等）や既存結果の説明の単独依頼 | `bitz-core` | 司令塔 |
| 既存 PLAN の進捗・着手可否照会、JOURNAL 追記・検証記録の単独依頼 | `sdd-track`（照会は読み取りのみ） | 司令塔 |
| REQ・PLAN・TASK の草案を書く前 | `sdd-plan` | 司令塔 |
| TASK の着手の時と、委譲した作業を受け取った時 | `sdd-implement`（確認だけ） | 司令塔 |
| Q2 以上の TASK の品質計画を作る時 | `quality-plan` | 司令塔 |
| TASK の独立のレビュー | `quality-review` | `reviewer`（本文を読む） |
| TASK を `done` にする前と、段階の通過の下見の時 | `sdd-converge` | 司令塔 |

- JOURNAL の `行ったこと` に使ったスキルを書く（使わなければ理由。草案の時は最初の TASK の最初の記録に、段階の下見の時は `plan pass` の結果の文かコミットの本文に書く）。会話が要約された後は次の作業前にこの表を読み直す

### `github-pr`、`github-setup`、`github-issue`

`plugins/bitz-github/skills/` の 3 つは `.agents/skills/` に複製を置かず正本の `SKILL.md` を読んで試す（PLAN-015、PLAN-017、ADR-110、ADR-111）。

- `github-pr`（ブランチ開始〜片付け・PLAN 外可）、`github-setup`（設定と方針チェック・設定変更なし）、`github-issue`（Issue 作業・PLAN 外可・書き込みは全文提示し承認を得る・ひな形は `.github/ISSUE_TEMPLATE/` にあり、スキルのひな形と一緒に直す）
- Issue は必須にしない。Issue クローズと TASK 完了は互いの根拠にしない。版のタグと公開、Gate 認定、手動ワークフローには使わない
- 本ファイルとこれらのスキルの手順が食い違えば、厳しい方に従う。`merge-check` と `cleanup-check` が人の承認か確認を求めれば、「Git操作の承認」で都度の確認を不要とした操作でも確認を得る。片付けでは `git cherry` の結果を `git branch -D` の根拠にしない
- サブエージェントには、この3つのスキルを使わせない。プッシュ、PR、Issue への書き込み、統合、片付けは司令塔が行う

### 実行体

導入はリポジトリの外への書き込みなので、エージェントは実行せず、利用者が各自の環境で行う。版は固定の記録に合わせる。

```
uv tool install "git+https://github.com/BitzLabs/BitzSkills@v1.1.0#subdirectory=plugins/bitz-core"
uv tool install "git+https://github.com/BitzLabs/BitzSkills@74228961063e3993f53c4bb5c29981c69ff533d8#subdirectory=plugins/bitz-sdd"
```

- 導入の後、`bitz --version`が`bitz 1.1.0`を、`bitz-sdd --version`が`bitz-sdd 0.22.3`を示すことを確かめる（補足: [実行体の補足](agents/skills.md#実行体の補足)）

## 並行開発と worktree 運用

- **置き場と作成**: worktree はリポジトリ内の `.worktrees/<短い作業名>/` とする（`.claude/worktrees/` は許容、`.venv/` やリポジトリ外には作らない）。1 worktree = 1 関心事（1 PR）。作業ブランチは最新の `origin/main` と一致する確認済みコミットから作る（読み取り専用は `git worktree add --detach`）

### 文書の番号

仕様文書（REQ、TECH、ADR、TASK、PLAN、MS、NOTE）を加える作業では[文書の番号の手順](agents/document-ids.md)に従い、番号を決める時は `ids next`、文書を作った直後、その文書のコミットを push する前、草案をレビューに出す直前、PR を作る前、統合の承認を求める前は `ids check` で確かめる（ADR-114）。

### 作業中と片付け

- 他のセッション・エージェントが使っている worktree には触らない。`git add -A` と広いパス指定を使わない。コミット直前に `git diff --cached --name-only` を確認する。成果物の事実（件数・hash 等）は確定した ref か clean な状態で測る。終了後は[github-pr の片付け手順](plugins/bitz-github/skills/github-pr/SKILL.md)に従う

## コミット・PR 規約

- **コミットタイトル**: `<type>: <説明>`（`feat` / `fix` / `spec` / `test` / `docs` / `chore`、日本語の文）。**fixture の変更と Core の実装は別コミットにする**。**1 PR = 1 関心事**（PR 本文には目的・変更点・検証結果（上記コマンドの実出力）を含める）
- **PR の統合は rebase merge**。squash merge は上の規則を崩すため使わない。ただし、push 済みの履歴を書き換えずに rebase できない長いブランチ、**push した後に `main` を取り込んだ PR**（取り込みは `git merge origin/main` で行い rebase しない。取り込み後は検証コマンドを再実行）、**コミットの ID を成果物へ記録する PR**（性能ベースライン・固定先コミット等）はマージコミットで統合する
- **範囲の外の変更を示す**。PR を作る前と、統合の承認を求める前に、このリポジトリの実行体で `bitz-sdd scope` を実行する（TASK のない PR でも実行。読み方は[変更範囲の確認](.agents/skills/sdd-implement/references/extension-cli.md#変更範囲の確認)）。範囲外のファイル・並行 TASK に偶然入った変更は PR 本文に理由とあわせて記載する（TASK なし PR は「TASK なし」と理由 1 文）。比較結果が出なければ範囲の外がないとは扱わず、理由を直してから、もう一度実行する（直せない場合は `git diff --name-only --no-renames <基準版>` を PR 本文に書き承認時に示す）。フォークの PR では、手元で実行せず、CI の要約と PR の差分を照らす
