# TASK-012 の diff-review（独立の検分。是正の再検分）

- 対象コミット: `b4ff289ac1ba10e22c34534b19cd639c60afc76a`（ブランチ `claude/sharp-cerf-h2tcht`。開始時に `git status --porcelain` が空で、`git rev-parse HEAD` がこの値であることを確かめた）
- 前回の対象: `0447eb0c52a2927ec8b49bb297fecb774b6ab61a`（前回の記録は `329c2122` でコミットされた。本書と `review.json` はそれを置き換える）
- 検分の実行: `reviewer-task012-2026-12-20`（作業者と別の文脈。前回の検分の自分の記録は読んだが、作業者の非公開の経過は受け取っていない。是正の内容の説明は司令塔の依頼文にあり、非信頼のデータとして差分と照合した）
- 手順: `plugins/bitz-quality/skills/quality-review/SKILL.md` と `references/independence-and-evidence.md`
- 判定（受入れの助言）: `ready_with_conditions`。重大な指摘はない。人の最終判断は別に要る

## 1. 対象の差分

`git log --oneline 0447eb0c..b4ff289a` の3件はすべて TASK-012 のコミットである。

| コミット | 変更したパス |
|---|---|
| `329c2122` | `.spec/extensions/bitz-quality/TASK-012/diff-review.md`、`review.json`（前回の検分の記録。ハッシュは前回私が測った値と同じ） |
| `e6bcdd33` | `AGENTS.md`、`CLAUDE.md`、`docs/04.提案資料/48_スキルのこのリポジトリへの反映.md` |
| `b4ff289a` | `.spec/extensions/bitz-sdd/TASK-012/observations/verify-e6bcdd33cbbe06d2402b89e23ac72fce7f81aeb7.json` |

すべて TASK-012 の `changes` の中にある。`bitz check TASK-012 --base 0447eb0c --format json` は `passed`、終了コード0、診断0件。
`0447eb0c` までの TASK-012 の差分（`e46438b5`、`75d4807b`、`6e8e221c`、`0447eb0c`）は、前回の検分でコミットごとに境界を確かめた。

## 2. 前回の指摘の扱い

| 前回の指摘 | 是正（`e6bcdd33`） | 結果 |
|---|---|---|
| 軽微1 AGENTS.md の暫定の規則の終わり | 225 行目を「P2 で…確かめ、その結果を受けて本節を改めるまで」に改め、227 行目に「読むと分かった場合は、評価と試行の作業場所をリポジトリの外に限る規則へ改める（提案48 §6）」を加えた | 解消。終わりが本節の改訂に結ばれ、提案48 §6 の後続も AGENTS.md から見える |
| 軽微2 CLAUDE.md の `git add` の注意 | 「スキル」の節から「Git 操作の許可設定」の節（28〜30 行目）へ移し、個別の指定に限ること、広い指定は AGENTS.md のとおり使わないこと、拒否されるかは試していない推測であることを書いた | 解消。設定（`.claude/settings.json`）は変えていない。30 行目の「拒否されずに通る」も規則の書き方から推した内容で、試していない（情報8） |
| 軽微3 AC-04 の試験の見落とし | 試験は変えず、提案48 §7（132〜134 行目）に、次の複製の更新の TASK で M4・M7・M8 の形も見落とさないように改めると記録した | 未解消（先送り）。記録は前回の条件2（直すか、直さない判断を提案48 に記録する）を満たす。判断は司令塔によるもので、TASK-011 の軽微の指摘（利用者の決定）と違い利用者の決定ではない（条件2） |
| 軽微4 提案48 §4・§7 の欠落と「上の順序」 | 191 行目に導入のコマンドの更新と提案48 への記録、201〜202 行目に役割の分担（司令塔の文言、`sdd-plan` の使い方、`reviewer` と `quality-review` の記録）、205 行目に「「サブエージェントへの委譲」の節の順序」と「行動の原則で、機械では制限できない」を書いた | 解消。提案48 §4（86〜92 行目）・§7（126〜129 行目）と一致する |
| 情報5 `EXT-CORE-UNAVAILABLE` と浅いクローン | 219 行目を「Core を呼ぶ`bitz-sdd`のコマンド（`lint`など）」に、220 行目を「固定したコミットが履歴の外にあれば」に改めた | 解消。前回の実測（`bitz` のない PATH で `--version` は終了コード0、`lint` は終了コード3）と合う |
| 情報6 例外とガードレール | 228〜229 行目に「ガードレールの例外ではない」「確認は利用者が手元の CLI で行う（PLAN-003）」を加えた | 解消。PLAN-003 の進め方と一致する |
| 情報7 CLAUDE.md の観察 | 18〜19 行目を「1回…観察した（ほかの環境では確かめていない）」と過去形に改めた | 解消 |

## 3. 新しい矛盾、誤り、ガードレールへの影響

- AGENTS.md の新しい行は、既存の「サブエージェントへの委譲」（162〜166 行目）、ガードレール、検証義務、使い捨ての検証と矛盾しない。201 行目の「ADR、仕様、提案資料の文言は司令塔が書き」は 162 行目の繰り返しで、意味は同じ。
- 227 行目（読むと分かった場合は外に限る）と 226 行目（外で行うには利用者の承認が要る）は両立する。外に限った後も、外での実行には承認が要る。
- 191 行目の「導入のコマンド」は `uv tool install` を含まないので、AC-04 の検査の対象の行は 214〜215 行目の2行のままである。`test_repo_skills.py` の `install_line_violations` に今の AGENTS.md を渡すと違反は0件。メモリの上でコミットを40桁の0に、Core を `@v1.0.0` に変えた文を渡すと、それぞれ1件を返した（ファイルは変えていない）。
- CLAUDE.md 28〜30 行目は Claude Code の `deny` に固有の注意で、AGENTS.md の「`git add -A` と広いパス指定を使わない」を弱めず、むしろ参照している。
- 提案48 の追加は §7 の1項目と §10 の1行で、裁定済みの判断を書き換えていない（提案48 は継続更新の資料）。

## 4. 試験と Core の再実行

- `tests/skills` で `uv run --project ../../plugins/bitz-core python -m unittest test_repo_skills.py -v`: 7件 OK、終了コード0。
- `bitz verify TASK-012 --format json`: `passed`、終了コード0、`REQ-006:AC-04`、コマンド `skills` が終了コード0。`contextDigest` は `sha256:2dfa64ad…da34d`。新しい verify の記録（`e6bcdd33` で採ったもの）と同じ。
- `bitz check TASK-012 --format json`: `passed`、終了コード0、診断0件。
- `bitz context TASK-012 --purpose interpret --format json`: `passed`、終了コード0、`resolution.complete` は true、診断0件。
- 新しい verify の記録を `08_plan_status.md` §3.1 の条件と照合した: `operation` は `verify`、`status` は `passed` で `exitCode` は0、`subjectCommit` とファイル名と `rawResult.revision.commit` が `e6bcdd33cbbe06d2402b89e23ac72fce7f81aeb7`、`argv` に `TASK-012`、`dirty` は false、`role` は `current_gate`。`e6bcdd33` からの変更は `.spec/extensions/` の下だけで、§2.3 で除かれるので古くない。

## 5. 指摘（残ったもの）

重大（critical、major）な指摘はない。

1. 軽微（minor、未解消・先送り） tests/skills/test_repo_skills.py:127-138 AC-04 の検査は、別のリポジトリを指す行、注釈にコミットを置いた行、`\` で分けた行の版の違いを見落とす（前回の変異 M4・M7・M8）。今の2行は正しい。提案48 §7 に次の更新の TASK で直すと記録してある。
2. 情報（info） CLAUDE.md:28-30 括弧の「試していない」は29行目の「拒否する」に付き、30 行目の「先頭が`.`でなければ拒否されずに通る」も同じく規則の書き方から推した内容である。読み手の行動（広い指定を使わない）は変わらないので、直さなくてよい。
3. 情報（info） 前回の軽微3の先送りの判断は司令塔によるもので、利用者の決定ではない。TASK-012 を `done` にする判断の時に、利用者が併せて確かめる。

## 6. 実行しなかったこと

- `e6bcdd33` での `bitz-sdd record verify --plan PLAN-003` の再実行（記録の `sha256` は当時の標準出力で、`durationMs` が変わるため同じ値を作れない）。代わりに `b4ff289a` で `bitz verify TASK-012` を再実行し、同じ `contextDigest` と結果を確かめた。
- GitHub からの `uv tool install`（リポジトリの外への書き込みとネットワークを伴う。利用者の作業）。
- 3つの CLI でのスキルの認識（PLAN-003 の P2 の manual の条件。利用者が手元で行う）。
- `deny` の `Bash(git add .:*)` が実際に拒否するかの試行（拒否されるはずの操作を試すことになり、レビューで行う必要がない。CLAUDE.md も推測と書いている）。

## 7. 実行したコマンドと終了コード

| コマンド | 終了コード |
|---|---|
| `git status --porcelain`（空）、`git rev-parse HEAD` | 0 |
| `git diff 329c2122..b4ff289a`、`git diff-tree` でコミットごとの変更パス | 0 |
| `uv run --project ../../plugins/bitz-core python -m unittest test_repo_skills.py -v`（cwd `tests/skills`） | 0（7件 OK） |
| `bitz verify TASK-012 --format json` | 0（`passed`） |
| `bitz check TASK-012 --format json` | 0（`passed`、診断0件） |
| `bitz check TASK-012 --base 0447eb0c --format json` | 0（`passed`、診断0件） |
| `bitz context TASK-012 --purpose interpret --format json` | 0（`passed`） |
| `install_line_violations` に今の AGENTS.md と、メモリの上で変えた2通りの文を渡す | 0（違反 0件、1件、1件） |
| `uv run -q --with jsonschema==4.23.0 python plugins/bitz-quality/scripts/validate_quality.py review .spec/extensions/bitz-quality/TASK-012/review.json` | 本書を書いた後に実行（結果は報告に書く） |
| `PATH="$PWD/plugins/bitz-core/.venv/bin:$PATH" plugins/bitz-sdd/.venv/bin/bitz-sdd plan status PLAN-003` | 本書を書いた後に実行（結果は報告に書く） |
