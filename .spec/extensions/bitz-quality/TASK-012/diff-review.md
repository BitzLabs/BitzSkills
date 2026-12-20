# TASK-012 の diff-review（独立の検分）

- 対象コミット: `0447eb0c52a2927ec8b49bb297fecb774b6ab61a`（ブランチ `claude/sharp-cerf-h2tcht`。開始時に `git status --porcelain` が空で、`git rev-parse HEAD` がこの値であることを確かめた）
- 検分の実行: `reviewer-task012-2026-12-20`（作業者と別の新しい文脈。作業者の非公開の経過・結論は受け取っていない）
- 手順: `plugins/bitz-quality/skills/quality-review/SKILL.md` と `references/independence-and-evidence.md`
- 判定（受入れの助言）: `ready_with_conditions`。重大な指摘はない。人の最終判断は別に要る

## 1. 対象の差分

`git log --oneline e46438b5..0447eb0c` の6件のうち、TASK-012 のコミットは次の3件で、残りの3件（`e995c25a`、`26567990`、`ae9be213`）は TASK-011 の記録と状態の変更である。

| コミット | 変更したパス |
|---|---|
| `e46438b5`（範囲の起点。品質計画） | `.spec/extensions/bitz-quality/TASK-012/context-TASK-012.json`、`plan.json` |
| `75d4807b` | `AGENTS.md`、`CLAUDE.md`、`.codex/instructions.md`、`docs/04.提案資料/48_スキルのこのリポジトリへの反映.md` |
| `6e8e221c` | `docs/04.提案資料/48_スキルのこのリポジトリへの反映.md` |
| `0447eb0c` | `.spec/extensions/bitz-sdd/TASK-012/observations/verify-ae9be21311cef6d5fa14916d679e4f4157084145.json` |

すべて TASK-012 の `changes` の中にある。`tests/skills/test_repo_skills.py` は `changes` にあるが、TASK-012 では変えていない（AC-04 の試験は TASK-011 で加えた）。

## 2. 直接確かめた内容

### 2.1 AGENTS.md「スキルの利用（試行中）」と提案48 の一致

| 提案48 | AGENTS.md | 結果 |
|---|---|---|
| §4 範囲の外の4つ | 195〜199 行目 | 一致（同じ4つ、同じ順） |
| §4 AGENTS.md が優先 | 200 行目 | 一致。記録先は §4 の「P3 の観察」に対し「提案48に記録する」。PLAN-003 の P3 の manual の条件（競合と範囲の外の発火の記録）と矛盾しない |
| §4 fixture-author と implementer はスキルを使わない、sdd-implement の使い方 | 201〜202 行目 | 一致。ただし「上の順序」の指す先が曖昧（指摘4） |
| §4 REQ の承認、TASK の done、plan pass は利用者 | 203 行目 | 一致。`--by` の規約は `plugins/bitz-sdd/spec/10_plan_pass.md` 13 行目と同じ |
| §4 sdd-plan は草案と検分の手順、独立の検分は reviewer、quality-review に別の実行と書く、機械では制限できない | なし | 欠落（指摘4。TASK-012 の Completion Criteria は求めていない） |
| §4 実行体の導入をエージェントがしない | 207 行目 | 一致 |
| §6 暫定の規則と例外 | 220〜224 行目 | 規則と例外は一致。終わりの条件の書き方に穴（指摘1） |
| §7 直接編集しない、正本を直す、別の TASK、記録を改めて試験 | 189〜191 行目 | 一致。導入のコマンドを同じ版へ改めることと、更新したコミットを提案48 に記録することは書いていない（指摘4。前者は 208 行目と AC-04 の試験で一部を補う） |
| §8 認定に数えない | 183 行目 | 一致 |

### 2.2 既存の規則との関係

- ガードレール: 導入をリポジトリの外への書き込みとしてエージェントに禁じ（207 行目）、評価の作業場所もリポジトリの外では利用者の承認を要るとした（223 行目）。既存の禁止・事前確認を緩める記述はない。
- 委譲の順序と fixture と実装の分離（165〜166 行目、ADR-049）: 201〜202 行目は分離を保つ方向で、矛盾しない。
- 検証義務: 変えていない。
- 使い捨ての検証: 例外の置き場 `.venv/probe-*` は既存の置き場と同じ。例外の範囲の注意は指摘6。
- 共通役割定義（`agents/*.md`）と Antigravity の役割定義（`.agents/plugins/bitz-subagents/agents/*.md`）は、本文の最初に AGENTS.md を読ませるので、201 行目は3つの CLI の担当に届く。

### 2.3 導入の2行と版の確かめ方

- 211 行目は `@v1.1.0#subdirectory=plugins/bitz-core`、212 行目は `@de3b4b35a6766a5f2680ee70bf2bd2fa309df85b#subdirectory=plugins/bitz-sdd`。`.agents/skills-pin.json` の `commit`（`de3b4b35a6766a5f2680ee70bf2bd2fa309df85b`）と `core.version`（`1.1.0`）、`core.tag`（`v1.1.0`）と一致する。
- `git rev-parse v1.1.0^{commit}` は `2fc12ceb…`、`git show v1.1.0:plugins/bitz-core/pyproject.toml` の版は `1.1.0`、`git show de3b4b35:plugins/bitz-sdd/pyproject.toml` の版は `0.12.0`。
- `plugins/bitz-core/.venv/bin/bitz --version` は `bitz 1.1.0`（終了コード0）、`plugins/bitz-sdd/.venv/bin/bitz-sdd --version` は `bitz-sdd 0.12.0`（終了コード0）。`git diff --stat v1.1.0 HEAD -- plugins/bitz-core/src plugins/bitz-core/pyproject.toml` と `git diff --stat de3b4b35 HEAD -- plugins/bitz-sdd/src plugins/bitz-core/src` は空なので、手元の実行体は固定した版と同じソースである。GitHub からの `uv tool install` そのものは実行していない（§4）。
- 216 行目: `bitz` のない `PATH` で `bitz-sdd lint --format json` は `EXT-CORE-UNAVAILABLE`、終了コード3。`bitz-sdd --version` は終了コード0 で止まらない（指摘5）。
- 217 行目: 浅いクローンで `plan pass` が `EXT-GIT-UNAVAILABLE` になることは、`de3b4b35` の `plugins/bitz-sdd/spec/10_plan_pass.md` 44 行目と `plan_pass.py` 84 行目で読んで確かめた（実行していない）。試験の失敗は `test_repo_skills.py` 51〜71 行目の `commit_missing_reason` で読んで確かめた。

### 2.4 CLAUDE.md と `.codex/instructions.md`

- どちらも、リンクであること、AGENTS.md へ委ねること、担当への委譲の指示の書き方だけで、AGENTS.md の規則を言い換えて変えていない。
- `.codex/instructions.md` 21 行目は、Codex のリンクのたどり方と2重の見え方を「まだ確かめていない」と書き、推測と事実を分けている。
- CLAUDE.md 18〜19 行目は、2026-12-20 のクラウドのセッションでの観察として日付と場所を付けている。私はこの観察を再現できない（サブエージェントの文脈にスキルの一覧がない）。現在形の「現れる」は1回の観察より広い（指摘7）。
- CLAUDE.md 21〜22 行目は Claude Code の `deny` に固有のことだが、節が「スキル」で、書き方の注意が足りない（指摘2）。

### 2.5 試験と Core の再実行

- `tests/skills` で `uv run --project ../../plugins/bitz-core python -m unittest test_repo_skills.py -v`: 7件 OK、終了コード0。
- `bitz verify TASK-012 --format json`: `passed`、終了コード0、`REQ-006:AC-04`、コマンド `skills` が終了コード0。`contextDigest` は `sha256:2dfa64ad…da34d` で、verify の記録（`ae9be213` で採ったもの）と同じ。
- `bitz check TASK-012 --format json`: `passed`、終了コード0、診断0件。
- `bitz context TASK-012 --purpose interpret --format json`: `passed`、終了コード0、`resolution.complete` は true、診断0件。
- 境界: 使い捨ての worktree（`.worktrees/probe-review-task012`、detached）で、TASK-012 の4つのコミット（`e46438b5`、`75d4807b`、`6e8e221c`、`0447eb0c`）のそれぞれを取り出し、`bitz check TASK-012 --base <コミット>^ --format json` を実行した。4件とも `passed`、終了コード0、診断0件。参考に本体で `--base 75d4807b^` とすると終了コード1 で、`SPEC-TASK-BOUNDARY-001` が4件出る。対象は TASK-011 の3件のコミットのパス（`.spec/extensions/bitz-quality/TASK-011/` の2件、`.spec/extensions/bitz-sdd/TASK-011/` の1件、`.spec/tasks/TASK-011.md`）で、TASK-012 の差分ではない。
- verify の記録: `08_plan_status.md` §3.1 の条件（`operation`、`exitCode` 0、`subjectCommit` とファイル名、`argv` に `TASK-012`、`rawResult.revision` が commit と dirty だけ）を読んで確かめた。`role` は `current_gate`、`dirty` は false。`ae9be213` からの変更は `.spec/extensions/` の下だけで、§2.3 で除かれるので古くない。`bitz-sdd plan status PLAN-003 --format json` の P2 の `verify` は `passed`。

### 2.6 AC-04 の試験が誤りを検出するか

同じ worktree で AGENTS.md だけを書き換え、`test_install_commands_point_to_pinned_versions` を実行した。毎回 `git checkout -- AGENTS.md` で戻し、最後に `git status --porcelain` が空であることを確かめてから `git worktree remove` で解除した。

| 変異 | 結果 |
|---|---|
| M1 bitz-sdd のコミットを40桁の0に | 検出（FAILED） |
| M2 Core を `@v1.0.0` に | 検出 |
| M3 Core を `@main` に | 検出 |
| M6 `@main` の Core の行を1行足す | 検出 |
| M4 bitz-sdd の行を別のリポジトリ（`github.com/someone/fork@main`）に | 見落とし（OK） |
| M5 導入の2行を消す | 合格（[WHEN] のとおり。計画どおり行の有無は本書で確かめた） |
| M7 `@main` にし、コミットを行末の注釈に置く | 見落とし |
| M8 Core の行を `\` で2行に分け、`@v1.0.0` に | 見落とし |

今の AGENTS.md の2行は正しい。見落としは、将来の書き換えで AC-04 の違反に気付けない恐れである（指摘3）。

## 3. 指摘

重大（critical、major）な指摘はない。

1. 軽微（minor） AGENTS.md:222-224 暫定の規則は「確かめるまで」行わないと書き、終わりを確認の出来事に結んでいる。確認の結果が「読む」でも、本節を改める前に字句の上では禁止が切れる。提案48 §6 の「読む場合は外に限る規則を書く」と、PLAN-003 の P2 の manual の条件（読み込む場合は規則で防ぐことを確かめた）で補われるが、AGENTS.md だけを読むセッションには見えない。案: 「P2 の結果を受けて本節を改めるまで」とする。
2. 軽微（minor） CLAUDE.md:21-22 `deny` の `Bash(git add .:*)` を避けるために「`.` で始まらないパスを先に並べる」とだけ書く。この並べ方は `git add AGENTS.md .` のような広い指定も通し、規則の目的（作業ツリー全体の追加を止める）を読み手が外す恐れがある。AGENTS.md の「`git add -A` と広いパス指定を使わない」に従い、個別のファイルを並べる場合に限ることを書き、節を「Git 操作の許可設定」へ移すのが適切。設定は変えておらず、ガードレールを緩めてはいない。
3. 軽微（minor） tests/skills/test_repo_skills.py:127-138 `install_line_violations` は、`uv tool install` と `bitzskills` を同じ行に含む行だけを見て、コミットは行のどこかにあれば合格とする。§2.6 の M4・M7・M8 を見落とす。計画の `checksCondition` が述べた範囲の内側で、今の行は正しい。提案48 §7 の次の更新の TASK で、取得元の URL と `@<ref>#subdirectory=` の形も確かめるかを決めるのがよい。
4. 軽微（minor） AGENTS.md:189-191・200-204 提案48 §4 のうち、`sdd-plan` は草案と検分の手順として使うこと、独立の検分は `reviewer` が行い `quality-review` に別の実行と書くこと、行動の原則で機械では制限できないことを書いていない。§7 のうち、導入のコマンドを同じ版へ改めることと、更新したコミットを提案48 に記録することも書いていない。202 行目の「上の順序」は、直前の4つの並びとも読める。TASK-012 の Completion Criteria の項目は満たしており、どれも提案48 を参照すれば分かる。
5. 情報（info） AGENTS.md:216-218 `bitz` がないと `bitz-sdd` が止まるのは、Core を呼ぶコマンドである（`--version` は終了コード0）。浅いクローンで試験が失敗するのは、固定したコミットが深さの外にある場合である。どちらも利用者の行動を誤らせない。
6. 情報（info） AGENTS.md:224 例外は本節の規則からの例外で、ガードレールからの例外ではない。CLI の起動は、ホームディレクトリへのセッションの記録や資格情報の利用を伴いうる（読んで推測した内容。確かめていない）。PLAN-003 は「3つの CLI での認識は、利用者の手元で確かめる」としているので、その旨を添えると誤読を防げる。
7. 情報（info） CLAUDE.md:18-19 クラウドのセッションでの1回の観察を、現在形で書いている。手元の Claude Code の CLI では確かめていない。P2 の manual の条件で確かめる項目である。

## 4. 実行しなかったこと

- `uv tool install` による GitHub からの導入（リポジトリの外への書き込みとネットワークを伴う。利用者の作業）。
- Claude Code、Codex、Antigravity でのスキルの認識の確認（P2 の manual の条件。利用者の手元で行う）。
- `ae9be213` での `bitz-sdd record verify --plan PLAN-003` の再実行（記録の `sha256` は当時の標準出力で、`durationMs` が変わるため同じ値を作れない）。代わりに `0447eb0c` で `bitz verify TASK-012` を再実行し、同じ `contextDigest` と結果を確かめた。
- 浅いクローンでの実行。

## 5. 実行したコマンドと終了コード

| コマンド | 終了コード |
|---|---|
| `git status --porcelain`（空）、`git rev-parse HEAD` | 0 |
| `uv run --project ../../plugins/bitz-core python -m unittest test_repo_skills.py -v`（cwd `tests/skills`） | 0（7件 OK） |
| `bitz verify TASK-012 --format json` | 0（`passed`） |
| `bitz check TASK-012 --format json` | 0（`passed`、診断0件） |
| `bitz context TASK-012 --purpose interpret --format json` | 0（`passed`） |
| `bitz check TASK-012 --base e46438b5^ --format json`（本体） | 1（TASK-011 のパスで `SPEC-TASK-BOUNDARY-001` 4件） |
| `bitz check TASK-012 --base ae9be213 --format json`（本体） | 0 |
| worktree で4つのコミットごとに `bitz check TASK-012 --base <c>^ --format json` | 4件とも 0 |
| worktree で AGENTS.md の変異 M1〜M8 と AC-04 の試験 | M1・M2・M3・M6 は 1、M4・M5・M7・M8 は 0 |
| `plugins/bitz-core/.venv/bin/bitz --version` | 0（`bitz 1.1.0`） |
| `plugins/bitz-sdd/.venv/bin/bitz-sdd --version`（`bitz` のない PATH でも） | 0（`bitz-sdd 0.12.0`） |
| `bitz-sdd lint --format json`（`bitz` のない PATH） | 3（`EXT-CORE-UNAVAILABLE`） |
| `bitz-sdd plan status PLAN-003 --format json` | 0（P2 の verify は `passed`、quality は review.json がなく `unknown`） |
