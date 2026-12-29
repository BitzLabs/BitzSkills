# TASK-111 替える前の規則一覧と行き先

対象コミット: `aacc404e7`（`spec/plan-030-p4-tasks`、`origin/main` `2cb447510` 取り込み・文書再生成後）
目的: `AGENTS.md`（27,603 bytes）へ 3 つの囲み（`bitz-sdd` 0.22.2、`bitz-quality` 0.1.10、`bitz-github` 0.1.2）を入れ、外に固有の決まりと名前付き例外だけを残すにあたり、既存の規則に抜け・無断の緩和・新規の例外がないことを照合する。

## 1. `AGENTS.md` の節ごとの行き先

| 元の節（`aacc404e7`） | 行き先 | 扱い・備考 |
|---|---|---|
| 冒頭（唯一の正・CLI別の読み込み・仕様優先） | `AGENTS.md` 囲みの外（冒頭） | 維持 |
| リポジトリの役割 | `AGENTS.md` 囲みの外 | 維持（簡潔化は可、計画・ADR・用語・1系凍結の参照と1系持込み禁止を維持） |
| 構成 | `AGENTS.md` 囲みの外 | 維持（主要構成を保持しつつ簡潔化可） |
| ガードレール / 禁止（実行しない） | `bitz-github` 囲み（行わない Git の操作）＋ `AGENTS.md` 囲みの外（固有の禁止） | Git 共通禁止は囲みに集約。`rm -rf`・`git reset --hard`・`git clean -f`・`sudo`・認証情報読取り出力・リモートのタグの削除・`gh pr merge --delete-branch` 不使用は固有の禁止として囲みの外に残す |
| ガードレール / 事前確認が必要 | `bitz-sdd` 囲み（仕様の承認）＋ `AGENTS.md` 囲みの外（固有の事前確認） | 承認済み REQ/TECH の `draft`/`outdated` 戻しと再承認前コミット（TECH-004・ADR-072）、リポジトリ外書込み、ADR 承認、版のタグ/Release（ADR-090/116）、手動ワークフロー、`worktree remove --force`・未統合ブランチ削除は囲みの外に残す |
| ガードレール / Git操作の承認 | `AGENTS.md` 囲みの外（名前付き例外＋許可一覧） | 既存の許可（作業ブランチ作成・add/commit/merge・未pushのrebase・fetch/pull・同名の作業ブランチへのpush・`.worktrees/`への worktree add/clean remove・統合済みローカルブランチ削除）を `bitz-github`「書き込みの承認」の名前付き例外として明記。新しく緩めない |
| ガードレール / 検証義務 | `bitz-sdd` 囲み（委譲と受け取り）＋ `bitz-quality` 囲み（レビューの独立）＋ `AGENTS.md` 囲みの外 | 自己申告を信用せず検証コマンドを再実行すること、Step/Gate/解消済みの独立検分を維持 |
| 検証コマンド | `AGENTS.md` 囲みの外 | 維持（`agents/verification.md` 参照、CI通過だけでローカル検証を省かない） |
| 使い捨ての検証 | `AGENTS.md` 囲みの外 | 維持（`.venv/probe-<名前>/`、リポジトリ外・`/tmp` に書かない） |
| 文書の作法 | `AGENTS.md` 囲みの外 | 維持（表記・用語・提案資料一覧・ADR-112・ADR-033・事実と推測の区別） |
| 利用者への報告 | `AGENTS.md` 囲みの外 | 維持（`2cb447510` で追加された `agents/user-reports.md` 参照と節目） |
| サブエージェントへの委譲 | `bitz-sdd` 囲み（委譲と受け取り・仕様の解釈）＋ `AGENTS.md` 囲みの外 | 役割表4行、司令塔が仕様文言を書くこと、fixture-author の Core ソース禁止（ADR-049）、順序（仕様→fixture→Gate A→実装→Gate B）、1ファイル軽微作業、delegation.md 参照、構造メモ（ADR-108）、同時編集禁止、検収は司令塔、仕様解釈は利用者へ、最大6体、探索委譲を維持 |
| サブエージェントへの委譲 / レビューの実施 | `bitz-quality` 囲み（独立のレビュー・レビューの独立・再レビュー）＋ `AGENTS.md` 囲みの外 | 囲みに集約しつつ、Core/PLAN外適用、`reviewer` 名指し、`agents/review-process.md` 参照を囲みの外に残す |
| スキルの利用（試行中） / 置き場と版 | `AGENTS.md` 囲みの外 | 維持（`.agents/skills/` 直接編集禁止、`agents/skills.md` 参照） |
| スキルの利用（試行中） / 使う範囲 | `AGENTS.md` 囲みの外 | 維持（対象外4項目、優先順 `AGENTS.md`→`agents/`→資料＋囲みの中と外は ADR-117 Decision 4、`fixture-author`/`implementer` スキル不使用、対象外作業の入口表、`plan pass --by` 禁止、配布するスキルを変える PLAN の通過条件「このリポジトリの外で確かめた」を追加） |
| スキルの利用（試行中） / 呼ぶ時点 | `bitz-sdd`・`bitz-quality` 囲み ＋ `AGENTS.md` 囲みの外 | 7スキルの呼ぶ者表・JOURNAL記載・要約後再読を維持 |
| スキルの利用（試行中） / `github-pr`・`github-setup`・`github-issue` | `bitz-github` 囲み ＋ `AGENTS.md` 囲みの外 | 3スキルの正本読取り、対象外（タグ/公開/Gate/手動WF）、厳しい方優先、`merge-check`/`cleanup-check` 承認優先、サブエージェント禁止を維持 |
| スキルの利用（試行中） / 実行体 | `AGENTS.md` 囲みの外 | 維持（`bitz-sdd` 導入コミットを新固定先 `b44cc93e9`・版 `0.22.2` へ更新。`bitz 1.1.0` 維持） |
| 並行開発と worktree 運用 | `AGENTS.md` 囲みの外 | 維持（`.worktrees/<短い作業名>/`、1 worktree = 1 PR、`ids next`/`ids check` 時点、他 worktree 不可触、`git add -A` 禁止、`git diff --cached --name-only`、片付け手順） |
| コミット・PR 規約 | `AGENTS.md` 囲みの外 | 維持（タイトル規約、fixture/Core 別コミット、rebase merge / マージコミット条件、`bitz-sdd scope` 実行と範囲外記載、フォーク PR 扱い） |

## 2. `agents/` の変更対象と行き先

| ファイル | 変更内容（TASK-111 Objective） |
|---|---|
| `agents/review-process.md` | 守りの設定にひな形の正本（3つの `standing-rules.md` と `standing-rules-setup.md`）・`AGENTS.md` の囲み・囲みの外の例外を追加（REQ-036 AC-05）。囲みの決まりを緩める例外は `AGENTS.md` の囲みの外へ名前付き例外で明記（提案52 §7.4）。「後に回さない」は厳しい規則として維持。急ぐ直しの書き先を ADR-117 Decision 5 に合わせる |
| `agents/reviewer.md` | 直していない安全の弱点を記録に書かない決まりを、ファイル名（`diff-review.md`・`review.json`）によらない形へ改める（TASK-103 R3-1） |
| `agents/fixture-author.md` | 利用者決定（2026-12-29）に基づき、`fixture-author` のモデルと思考レベルの水準（`reviewer` と同様: 親と同等以上・高い思考水準、既定は親を継承）を明記（TASK-103 R1-10） |
| `agents/release.md` | 公開前に版をそろえる手順に、ひな形の目印（`standing-rules.md` の `begin <版>`）を加える |
| `agents/skills.md` | 変更不要（既存の版更新ルールと整合。リンク切れがないことを試験で確認） |
| その他（`implementer.md`, `document-ids.md`, `worker.md`, `verification.md`, `user-reports.md`） | 変更なし（リンクと参照先の整合を確認） |
