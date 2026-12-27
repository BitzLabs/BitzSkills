# 移す前の規則の一覧

元のコミット: c0d2b39071ba22ce6b235b9f98751820470a275e。箇条書き、番号付きの項目、表の行、地の文の段落を、1つ1行で並べた（見出し、表の区切り、コードブロックの中は除く）。
「残す」は、P3 の後も同じ文書に置くもの。「分ける」は、一般の部分を資料に移し、このリポジトリだけの部分を残すもの。P3 の突き合わせの結果は、P3 の TASK の記録に書く。

件数: 分ける 188件、残す 171件、移す 2件、合計 361件。

## `AGENTS.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 3 | （始め） | このファイルが全エージェント（Claude Code / Codex / Antigravity）共通ルールの唯一の正。Claude Cod… | 残す |  |
| 2 | 11 | リポジトリの役割 | BitzSkills 2 系の開発リポジトリ。Core 1.0（CLI `bitz`: doctor / context / check /… | 残す |  |
| 3 | 16 | リポジトリの役割 | Core の計画: `docs/04.提案資料/12_Core-1.0実装計画.md` | 残す |  |
| 4 | 17 | リポジトリの役割 | Core の変更の記録と公開の手順: `plugins/bitz-core/CHANGELOG.md`、`plugins/bitz-core… | 残す |  |
| 5 | 18 | リポジトリの役割 | スキルの計画と進捗: `docs/04.提案資料/31_スキル統合残件の開発計画と進捗.md` | 残す |  |
| 6 | 19 | リポジトリの役割 | 現在の論点と、1.0 と 1.1 の振り分け: `docs/04.提案資料/34_Coreと評価処理の現状整理と今後の方向性.md` | 残す |  |
| 7 | 20 | リポジトリの役割 | 決定記録: `.spec/decisions/ADR-*.md`（正本。閲覧用は `docs/book/decisions.md`・`doc… | 残す |  |
| 8 | 21 | リポジトリの役割 | 用語: `.spec/glossary/*.yaml`（用語の意味と日本語名の正本。閲覧用は `docs/glossary.md`）、`.s… | 残す |  |
| 9 | 22 | リポジトリの役割 | 前バージョン（1 系: bitz-sdd / bitz-flow ほか）はブランチ `archive/v1`・tag `v1-final` … | 残す |  |
| 10 | 56 | 禁止（実行しない） | `rm -rf` / `git push --force`（`--force-with-lease`・`+refspec`を含む） / `g… | 残す |  |
| 11 | 57 | 禁止（実行しない） | `main` への直接コミットと直接push（変更時は必ずブランチを切る） | 残す |  |
| 12 | 58 | 禁止（実行しない） | リモートのブランチ・タグの削除、push済みの履歴の書換え。PR の統合の後に GitHub の設定が作業ブランチを自動で削除することは、こ… | 残す |  |
| 13 | 60 | 禁止（実行しない） | 認証情報・トークン類（`~/.claude/.credentials.json`・`.env` 等）の読み取り・出力 | 残す |  |
| 14 | 64 | 事前確認が必要（ユーザーの明示承認なしに実行しない） | リポジトリ外への書き込み・上書き・削除 | 残す |  |
| 15 | 65 | 事前確認が必要（ユーザーの明示承認なしに実行しない） | 承認済み（`approved`）のREQまたはTECHの意味の変更。ユーザーの明示承認を得てから、`.spec/technical/TECH… | 残す |  |
| 16 | 68 | 事前確認が必要（ユーザーの明示承認なしに実行しない） | ADR の`proposed`から`accepted`への変更。起票は`proposed`で行い、利用者の承認を得てから変える | 残す |  |
| 17 | 69 | 事前確認が必要（ユーザーの明示承認なしに実行しない） | 版のタグの作成と push、GitHub Release の作成と変更。タグは Gate C を採り直したコミットに付け、公開物はそのコミッ… | 残す |  |
| 18 | 71 | 事前確認が必要（ユーザーの明示承認なしに実行しない） | `gate-c-minimum.yml`などの手動で起動するワークフローの起動 | 残す |  |
| 19 | 72 | 事前確認が必要（ユーザーの明示承認なしに実行しない） | 未コミット変更が残っている worktree の強制解除（`git worktree remove --force`）や、未統合コミットがあ… | 残す |  |
| 20 | 76 | Git操作の承認 | 次はユーザーが許可済みで、都度の確認は不要とする。上の「禁止」に当たる操作は含まない。 | 残す |  |
| 21 | 78 | Git操作の承認 | 作業ブランチの作成、add / commit / merge、まだpushしていないコミットのrebase | 残す |  |
| 22 | 79 | Git操作の承認 | fetch / pull | 残す |  |
| 23 | 80 | Git操作の承認 | 作業ブランチを同じ名前のリモートへ送るpush（`git push`、`git push origin HEAD`、`git push -u… | 残す |  |
| 24 | 81 | Git操作の承認 | `.worktrees/` 配下への `git worktree add`、および自分が作成した clean な worktree の `g… | 残す |  |
| 25 | 82 | Git操作の承認 | `origin/main` に統合済みと確認できたローカルブランチの削除 | 残す |  |
| 26 | 84 | Git操作の承認 | `main`の保護はGitHubのブランチ保護でも強制する。 | 残す |  |
| 27 | 88 | 検証義務 | 他エージェントの「成功しました」という自己申告を信用せず、下記の検証コマンドを自分で再実行する | 残す |  |
| 28 | 89 | 検証義務 | Step の完了判定・Gate 判定・是正後の「解消済み」判定は、作業者と独立したコンテキストで検分する（自己レビューは甘く出る） | 残す |  |
| 29 | 94 | 検証コマンド | 作業の前に[検証コマンドと CI](agents/verification.md)を読み、対象に応じた試験・監査と記録の条件を確認する。CI… | 残す |  |
| 30 | 99 | 使い捨ての検証 | fixture に現れない挙動を、実際の Git リポジトリで確かめるときの規則。 | 分ける | 置き場と外に書かない決まりは残し、細かい手順は `agents/verification.md` |
| 31 | 101 | 使い捨ての検証 | 置き場は、リポジトリの中の`.venv/probe-<名前>/`とする（`.venv/`は Git で管理しない）。リポジトリの外には作らな… | 分ける | 置き場と外に書かない決まりは残し、細かい手順は `agents/verification.md` |
| 32 | 102 | 使い捨ての検証 | 検証用のリポジトリの中でも、`git add -A`を使わず、パスを指定する | 分ける | 置き場と外に書かない決まりは残し、細かい手順は `agents/verification.md` |
| 33 | 103 | 使い捨ての検証 | 試験の出力の控えや作業用のスクリプトなどの一時ファイルも、同じ置き場に置く。OS の一時ディレクトリ（`/tmp` など）に書かない。試験と… | 分ける | 置き場と外に書かない決まりは残し、細かい手順は `agents/verification.md` |
| 34 | 105 | 使い捨ての検証 | 終わったら、自分が作った`.venv/probe-<名前>/`だけを削除する。削除は`python3 -c "import shutil; … | 分ける | 置き場と外に書かない決まりは残し、細かい手順は `agents/verification.md` |
| 35 | 107 | 使い捨ての検証 | 結果を残す必要がある検証は、提案資料または ADR の`Notes`に、手順と実際の出力を書く。ADR-074 の実装の後は、`sandbo… | 分ける | 置き場と外に書かない決まりは残し、細かい手順は `agents/verification.md` |
| 36 | 112 | 文書の作法 | 表記は`docs/表記規則.md`、用語は`.spec/glossary/*.yaml`（閲覧用は`docs/glossary.md`）およ… | 残す |  |
| 37 | 113 | 文書の作法 | 提案資料を加えたら`docs/04.提案資料/README.md`の一覧へ行を足す。ADR（ADR-112 以降）は`.spec/decis… | 残す |  |
| 38 | 114 | 文書の作法 | 既存の決定を変えるときは、新しい ADR で部分改訂する（ADR-033）。裁定済みの提案資料と ADR の本文は書き換えない | 残す |  |
| 39 | 115 | 文書の作法 | 実行して確かめた事実と、文書やコードを読んで推測した内容を区別して書く | 残す |  |
| 40 | 119 | サブエージェントへの委譲 | 司令塔（ユーザーが起動したモデル）は計画・タスク分解・仕様の解釈・検収・最終判断に徹し、実作業はサブエージェントへ委譲する。委譲先は役割で選… | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 41 | 123 | サブエージェントへの委譲 | 役割 ／ 委譲先 ／ 共通役割定義 | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 42 | 125 | サブエージェントへの委譲 | 仕様から適合 fixture を作る、期待値を改める ／ `fixture-author` ／ `agents/fixture-author… | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 43 | 126 | サブエージェントへの委譲 | fixture を通す Core の実装と修正、Core の単体試験 ／ `implementer` ／ `agents/implement… | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 44 | 127 | サブエージェントへの委譲 | 試験の実行と結果の整理、索引の更新、機械的な置換などの定型作業 ／ `worker` ／ `agents/worker.md` | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 45 | 128 | サブエージェントへの委譲 | Step 完了・Gate 判定・「解消済み」主張の独立検分 ／ `reviewer` ／ `agents/reviewer.md` | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 46 | 130 | サブエージェントへの委譲 | ADR、仕様、提案資料の文言は司令塔が書く。仕様の解釈を含むためである | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 47 | 131 | サブエージェントへの委譲 | fixture と Core の実装は、別のサブエージェントへ、別の指示で委譲する。`fixture-author`には Core のソース… | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 48 | 133 | サブエージェントへの委譲 | 順序は、仕様の改訂（司令塔）→ fixture（`fixture-author`）→ fixture の検収と Gate A → 実装（`i… | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 49 | 135 | サブエージェントへの委譲 | 1 ファイルの軽微な作業は委譲せず司令塔が行う（往復コストが節約分を上回る） | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 50 | 136 | サブエージェントへの委譲 | 委譲時は目的・対象範囲・編集の可否・期待する成果物・報告形式・検証方法を指示に含める。使い捨ての検証の置き場の名前（`.venv/probe… | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 51 | 137 | サブエージェントへの委譲 | コードの動作か構造を変える作業を`implementer`へ委譲するときは、構造メモの3点（変えるモジュールの責務、純粋核と外殻の境界、規範… | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 52 | 140 | サブエージェントへの委譲 | 各サブエージェントは作業開始前に本ファイルと対応する共通役割定義を読む | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 53 | 141 | サブエージェントへの委譲 | 同じファイルを複数のエージェントに同時編集させない。並行する作業は担当範囲を分ける | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 54 | 142 | サブエージェントへの委譲 | 検収は司令塔が行う。サブエージェントの報告を信用せず、fixture に現れない欠陥を probe・`PYTHONHASHSEED` の変更… | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 55 | 145 | サブエージェントへの委譲 | 仕様解釈が必要な点はサブエージェントに決めさせず、司令塔がユーザーへ上げる | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 56 | 146 | サブエージェントへの委譲 | サブエージェントの同時起動は最大6体とする。利用環境の上限がこれより低い場合は、その上限に従う | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 57 | 148 | サブエージェントへの委譲 | コードベースの広範な探索は、各 CLI の専用指示にある探索用エージェントへ委譲する。 | 分ける | 役割の表、委譲の守り、順序、軽微な作業、同時の数は残し、書き方と検収の仕方は `sdd-implement` の `delegation.md` |
| 58 | 152 | レビューの実施 | レビューの要否、深さ、担当、渡し方、記録は[`agents/review-process.md`](agents/review-proces… | 残す |  |
| 59 | 154 | レビューの実施 | 統合前とレビュー後に変更した箇所は、同書 §1・§3 の例外を除き必ず検分する。迷えば受ける。独立性、担当の継続・交代、後回しの可否と依頼文… | 残す |  |
| 60 | 159 | スキルの利用（試行中） | 7つのスキル（`bitz-core`、`sdd-plan`、`sdd-implement`、`sdd-track`、`sdd-converg… | 残す |  |
| 61 | 165 | 置き場と版 | スキルは`.agents/skills/`に、`quality-plan`と`quality-review`が参照するスキーマと例は`.ag… | 分ける | 複製を直接編集しない決まりは残し、説明は `agents/skills.md` |
| 62 | 167 | 置き場と版 | 内容は`.agents/skills-pin.json`に記録したコミットの`plugins/*/`に固定している。`.agents/`の下… | 分ける | 複製を直接編集しない決まりは残し、説明は `agents/skills.md` |
| 63 | 173 | 使う範囲 | 使うのは、`.spec`の PLAN で管理する作業だけとする。次の4つは範囲の外で、スキルが選ばれてもその手順に従わない | 残す |  |
| 64 | 174 | 使う範囲 | 1. Core の fixture と実装 | 残す |  |
| 65 | 175 | 使う範囲 | 2. Gate の認定 | 残す |  |
| 66 | 176 | 使う範囲 | 3. 版のタグと公開 | 残す |  |
| 67 | 177 | 使う範囲 | 4. スキルの評価と実操作の試行の実行 | 残す |  |
| 68 | 178 | 使う範囲 | 本ファイルが優先する。スキルの手順と本ファイルが食い違えば本ファイルに従い、食い違いと、範囲の外でスキルが選ばれた場面を提案48に記録する | 残す |  |
| 69 | 179 | 使う範囲 | 範囲の中でも、本ファイルの役割の分担は変えない。ADR、仕様、提案資料の文言は司令塔が書き、`sdd-plan`は草案と検分の手順として使う… | 残す |  |
| 70 | 181 | 使う範囲 | `fixture-author`と`implementer`は、対象（Core か`bitz-sdd`か）を問わずスキルを使わない。範囲の中… | 残す |  |
| 71 | 184 | 使う範囲 | REQ の承認、TASK を`done`にすること、段階の通過（`plan pass`）は利用者が決める。エージェントは`plan pass… | 残す |  |
| 72 | 188 | 呼ぶ時点 | 範囲の中の作業では、次の時点で呼ぶ。呼ぶとは、Skill ツールで起動するか、`SKILL.md`と、そこで求める参照文書を読み、その手順に… | 残す |  |
| 73 | 192 | 呼ぶ時点 | 時点 ／ スキル ／ 呼ぶ者 | 残す |  |
| 74 | 194 | 呼ぶ時点 | Core の操作（context の取得など）や既存結果の説明を単独で依頼された時 ／ `bitz-core` ／ 司令塔 | 残す |  |
| 75 | 195 | 呼ぶ時点 | 既存 PLAN の進捗・着手可否の照会、JOURNAL 追記・検証記録の単独依頼 ／ `sdd-track`（照会は読み取りのみ） ／ 司令… | 残す |  |
| 76 | 196 | 呼ぶ時点 | REQ・PLAN・TASK の草案を書く前 ／ `sdd-plan` ／ 司令塔 | 残す |  |
| 77 | 197 | 呼ぶ時点 | TASK の着手の時と、委譲した作業を受け取った時 ／ `sdd-implement`（確認だけ） ／ 司令塔 | 残す |  |
| 78 | 198 | 呼ぶ時点 | Q2 以上の TASK の品質計画を作る時 ／ `quality-plan` ／ 司令塔 | 残す |  |
| 79 | 199 | 呼ぶ時点 | TASK の独立のレビュー ／ `quality-review` ／ `reviewer`（本文を読む） | 残す |  |
| 80 | 200 | 呼ぶ時点 | TASK を`done`にする前と、段階の通過の下見の時 ／ `sdd-converge` ／ 司令塔 | 残す |  |
| 81 | 202 | 呼ぶ時点 | TASK の経過（JOURNAL）の`行ったこと`に、使ったスキルを書く。使わなければ理由を書く。草案の時は、最初の TASK の最初の記録… | 残す |  |
| 82 | 204 | 呼ぶ時点 | 会話が要約された後は、次の作業の前に、この表を読み直す | 残す |  |
| 83 | 208 | `github-pr`、`github-setup`、`github-issue` | `plugins/bitz-github/skills/`の3つのスキルは、上の7つと別に、このリポジトリの Git と GitHub の作… | 残す |  |
| 84 | 211 | `github-pr`、`github-setup`、`github-issue` | `github-pr`は、作業ブランチの開始、コミット、プッシュ、PR、統合、片付けに使う。PLAN で管理しない作業でも使ってよい | 残す |  |
| 85 | 212 | `github-pr`、`github-setup`、`github-issue` | `github-setup`は、GitHub の設定と方針ファイルのチェックに使う。設定は変えない | 残す |  |
| 86 | 213 | `github-pr`、`github-setup`、`github-issue` | `github-issue`は、Issue の作成、受付と分類、返信、ラベルの付け外し、クローズに使う。PLAN で管理しない作業でも使って… | 残す |  |
| 87 | 215 | `github-pr`、`github-setup`、`github-issue` | Issue は必須にしない。内部の作業は TASK から直接始めてよい。Issue のクローズと TASK の完了は、互いの根拠にしない | 残す |  |
| 88 | 216 | `github-pr`、`github-setup`、`github-issue` | 版のタグと公開、Gate の認定、手動で起動するワークフローには使わない | 残す |  |
| 89 | 217 | `github-pr`、`github-setup`、`github-issue` | 本ファイルと、これらのスキルの手順が食い違えば、厳しい方に従う。`merge-check`と`cleanup-check`が人の承認か確認を… | 残す |  |
| 90 | 219 | `github-pr`、`github-setup`、`github-issue` | 統合の方法は「コミット・PR 規約」による。コミットの ID を記録する PR と、push した後に`main`を取り込んだ PR は、`… | 残す |  |
| 91 | 220 | `github-pr`、`github-setup`、`github-issue` | サブエージェントには、この3つのスキルを使わせない。プッシュ、PR、Issue への書き込み、統合、片付けは司令塔が行う | 残す |  |
| 92 | 224 | 実行体 | スキルは Core の`bitz`と`bitz-sdd`を呼ぶ。導入はリポジトリの外への書き込みなので、エージェントは実行せず、利用者が各自… | 分ける | コマンドと版の表示は残し、補足は `agents/skills.md` |
| 93 | 232 | 実行体 | 導入の後、`bitz --version`が`bitz 1.1.0`を、`bitz-sdd --version`が`bitz-sdd 0.2… | 分ける | コマンドと版の表示は残し、補足は `agents/skills.md` |
| 94 | 233 | 実行体 | `bitz`が`PATH`にないと、Core を呼ぶ`bitz-sdd`のコマンド（`lint`など）は`EXT-CORE-UNAVAILA… | 分ける | コマンドと版の表示は残し、補足は `agents/skills.md` |
| 95 | 234 | 実行体 | 浅いクローンでは、`bitz-sdd plan pass`が`EXT-GIT-UNAVAILABLE`で止まる。固定したコミットが履歴の外に… | 分ける | コマンドと版の表示は残し、補足は `agents/skills.md` |
| 96 | 239 | 評価の作業場所 | スキルの評価と実操作の試行の作業場所は、このリポジトリの外に置く。出力先の下に作業場所を作る実行器では、出力先も外に置く。リポジトリの外への… | 移す | `agents/skills.md` |
| 97 | 242 | 評価の作業場所 | PLAN-003 の P2 では、WSL 上の Claude Code、Codex、Antigravity のすべてで、リポジトリ内の通常の… | 移す | `agents/skills.md` |
| 98 | 248 | 並行開発と worktree 運用 | メインの作業ツリーは共有され、複数のエージェントやセッションが worktree で並行作業する前提で扱う。 | 残す |  |
| 99 | 252 | 置き場と命名 | 手動・エージェント（Codex / Antigravity 等）で作る worktree の置き場は、リポジトリ内の `.worktrees… | 残す |  |
| 100 | 253 | 置き場と命名 | Claude Code の組み込み機能で作られる `.claude/worktrees/` はそのまま許容する | 残す |  |
| 101 | 254 | 置き場と命名 | `.venv/` には worktree を置かない（`.venv/` は Python 環境、使い捨て検証 `.venv/probe-<名… | 残す |  |
| 102 | 255 | 置き場と命名 | リポジトリの外には作らない（ガードレールに従う） | 残す |  |
| 103 | 259 | 作成 | 1 worktree = 1 関心事（1 PR）とする | 残す |  |
| 104 | 260 | 作成 | 作業ブランチは[github-pr の開始手順](plugins/bitz-github/skills/github-pr/SKILL.md… | 残す |  |
| 105 | 261 | 作成 | 読み取り・一時確認だけでブランチが不要なら `git worktree add --detach .worktrees/<確認名> <ref… | 残す |  |
| 106 | 265 | 文書の番号 | `bitz new`と`bitz-sdd plan new`は、ほかのブランチを見ずに次の番号を選ぶ。仕様文書（REQ、TECH、ADR、T… | 残す |  |
| 107 | 268 | 文書の番号 | 時点 ／ 確かめること | 残す |  |
| 108 | 270 | 文書の番号 | 番号を決める時 ／ 空き番号（`ids next`） | 残す |  |
| 109 | 271 | 文書の番号 | 文書を作った直後、その文書のコミットを push する前、草案をレビューに出す直前、PR を作る前、統合の承認を求める前 ／ 番号の重なり（… | 残す |  |
| 110 | 275 | 作業中のルール | 他のセッション・エージェントが使っている worktree には触らない（編集・ブランチ切替・削除をしない） | 残す |  |
| 111 | 276 | 作業中のルール | `git add -A` と広いパス指定を使わない。自分が触れたファイルだけを個別に指定する | 残す |  |
| 112 | 277 | 作業中のルール | コミット直前に `git diff --cached --name-only` を確認し、関心事以外のファイルを除く | 残す |  |
| 113 | 278 | 作業中のルール | 成果物へ記録する事実（件数・hash 等）は、作業ツリーではなく確定した ref か clean な状態で測る | 残す |  |
| 114 | 282 | 終了と後片付け | 統合・一時確認の後は、作成した側の司令塔が [github-pr の片付け手順](plugins/bitz-github/skills/gi… | 残す |  |
| 115 | 288 | コミット・PR 規約 | **コミットタイトル**: `<type>: <説明>`。type は `feat` / `fix` / `spec` / `test` /… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 116 | 290 | コミット・PR 規約 | **fixture の変更と Core の実装は別コミットにする** | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 117 | 291 | コミット・PR 規約 | **PR の統合は rebase merge**。squash merge は上の規則を崩すため使わない。ただし、他のブランチの作業を取り込… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 118 | 294 | コミット・PR 規約 | **push した後に`main`を取り込んだ PR は、マージコミットで統合する**。取り込みは`git merge origin/mai… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 119 | 297 | コミット・PR 規約 | **コミットの ID を成果物へ記録する PR はマージコミットで統合する**。性能のベースラインのように、記録したコミットが`main`の… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 120 | 300 | コミット・PR 規約 | **1 PR = 1 関心事**。PR 本文には目的・変更点・検証結果（上記コマンドの実出力）を含める | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 121 | 301 | コミット・PR 規約 | **範囲の外の変更を示す**。PR を作る前と、統合の承認を求める前に、「検証コマンド」の`bitz-sdd scope`を実行する。導入済… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 122 | 302 | コミット・PR 規約 | 範囲の外のファイルがあれば、PR の本文に、ファイルと理由を書く。TASK の作業なら、`changes`を見直すか、別の PR に分けるか… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 123 | 304 | コミット・PR 規約 | 終了コードが0でも1でも、範囲の中のファイルが、この PR の作業の TASK のものか、`changes`に加えた項目が妥当かを見る。並行… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 124 | 306 | コミット・PR 規約 | 比較の結果が出なかった場合（終了コード3と4、結果のない終了コード1、CI のジョブ`task-scope`の失敗）は、範囲の外がないとは扱… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |
| 125 | 308 | コミット・PR 規約 | フォークの PR では、手元で実行せず、CI の要約と PR の差分を見る。要約は、その PR のコードが書いたものなので、いつも差分のファ… | 分ける | 時点、題の形、分け方、統合の条件は残し、比較の読み方は `sdd-implement` の `extension-cli.md`、一般の統合の方法は `github-pr` |

## `CLAUDE.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 3 | （始め） | 共通ルールはすべて @AGENTS.md を正とする。本ファイルには、Claude Code だけに当てはまることを書く。 | 残す |  |
| 2 | 7 | Claude Code 固有 | 危険操作の機械的ブロックは `.claude/settings.json` の permissions で強制している（AGENTS.md … | 残す |  |
| 3 | 9 | Claude Code 固有 | `deny`の規則は、複合コマンドの途中に現れた場合にも働く。使い捨ての検証のスクリプトに`git add -A`などを書くと、コマンド全体… | 残す |  |
| 4 | 11 | Claude Code 固有 | 数分かかるコマンド（fixture の監査、Gate の認定、適合試験の全件）は、バックグラウンドで実行するか、制限時間を延ばす | 残す |  |
| 5 | 13 | Claude Code 固有 | 応答が英語主体になると、Stop hook の japanese-guard（`.claude/hooks/japanese-guard/`… | 残す |  |
| 6 | 18 | スキル | `.claude/skills`は`.agents/skills`へのシンボリックリンクである。2026-12-20 のクラウドのセッション… | 残す |  |
| 7 | 20 | スキル | サブエージェント（`fixture-author`、`implementer`）への委譲の指示には、Skill ツールとスキルを使わないこと… | 残す |  |
| 8 | 24 | Git 操作の許可設定 | `.claude/settings.json`は、`AGENTS.md`で許可したpushの3つの形だけを完全一致で許可し、それ以外のpus… | 残す |  |
| 9 | 28 | Git 操作の許可設定 | `git add`も同じく先頭の文字列で照合する。`deny`の`Bash(git add .:*)`は、`git add .agents/… | 残す |  |
| 10 | 34 | 委譲の設定 | 共通の委譲方針と役割一覧は `AGENTS.md` の「サブエージェントへの委譲」に従う。 | 分ける | このリポジトリの設定の値は残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 11 | 36 | 委譲の設定 | 各役割の登録情報・モデル・ツール設定は `.claude/agents/*.md` の frontmatter に置く | 分ける | このリポジトリの設定の値は残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 12 | 37 | 委譲の設定 | 各定義の本文から `agents/<役割>.md` を明示的に読む。共通役割定義を複製しない | 分ける | このリポジトリの設定の値は残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 13 | 38 | 委譲の設定 | 独立のレビューの担当、事情を知らない担当、`fixture-author` を新しく起動する時は、定義を名指しし、会話を継ぐ起動の方法（`f… | 分ける | このリポジトリの設定の値は残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 14 | 40 | 委譲の設定 | コードベースの広範な探索には、組み込みの `Explore` を使う | 分ける | このリポジトリの設定の値は残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |

## `.codex/instructions.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 3 | （始め） | 共通ルールはリポジトリルートの `AGENTS.md` を正とする。本ファイルは、そこから明示的に読ませる補足である。 | 残す |  |
| 2 | 7 | サブエージェントの設定 | 共通の委譲方針と役割一覧は `AGENTS.md` の「サブエージェントへの委譲」に従う | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 3 | 8 | サブエージェントの設定 | カスタムエージェントは `.codex/agents/*.toml` に定義する。各定義の `name` で役割を指定する | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 4 | 9 | サブエージェントの設定 | 共通の4役（`fixture-author`、`implementer`、`worker`、`reviewer`）は、各定義の`develo… | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 5 | 11 | サブエージェントの設定 | 司令塔のモデルはユーザー設定やセッションでの選択に従う。`.codex/config.toml` ではモデルを固定せず、推論強度を指定する | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 6 | 12 | サブエージェントの設定 | `fixture-author` と `reviewer` は親のモデルを継承する。各 TOML の `model` は省略し、起動時や `… | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 7 | 14 | サブエージェントの設定 | `implementer`、`explorer`、`worker` のモデルは各 TOML で固定する。モデル更新時はこの3役の指定を見直す | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 8 | 15 | サブエージェントの設定 | 各役割の推論強度は各 TOML で指定する。モデル名は Markdown に重複して記載しない | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 9 | 16 | サブエージェントの設定 | 同時起動数は `.codex/config.toml` の `agents.max_concurrent_threads_per_sessi… | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 10 | 18 | サブエージェントの設定 | コードベースの広範な探索には `.codex/agents/explorer.toml` の `explorer` を使う。同名の組み込みエ… | 分ける | 設定の値は残し、水準の一般の考え方は `quality-review` の `agent-definitions.md` |
| 11 | 23 | スキル | `.codex/skills`は`.agents/skills`へのシンボリックリンクである。使う範囲と優先順位は AGENTS.md の「… | 残す |  |
| 12 | 24 | スキル | PLAN-003 の P2 では、WSL 上の Codex CLI 0.177.4 の `skills/list` に、7つのスキルがそれぞ… | 残す |  |
| 13 | 25 | スキル | `fixture-author`と`implementer`への委譲の指示には、スキルを使わないことを書く | 残す |  |
| 14 | 29 | 委譲と検収 | 担当範囲と役割定義のパスを渡して起動し、必要な結果を回収してから司令塔が統合・検収する | 分ける | `fork_turns` の指定と固有の扱いは残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 15 | 30 | 委譲と検収 | 実装が難航して別モデルでの調査が必要な場合は、司令塔がモデルを指定した別の調査を行う。カスタムエージェントの固定モデルを、起動時の指定で上書… | 分ける | `fork_turns` の指定と固有の扱いは残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 16 | 32 | 委譲と検収 | 独立レビューには作業者と別のエージェントを使い、対象の commit と検証方法を渡す | 分ける | `fork_turns` の指定と固有の扱いは残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 17 | 33 | 委譲と検収 | `reviewer` と、`agents/review-process.md` §5 の事情を知らない担当を新しく起動する時は、`spawn… | 分ける | `fork_turns` の指定と固有の扱いは残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 18 | 35 | 委譲と検収 | `fixture-author` も `fork_turns="none"` で起動する。司令塔が読んだ Core のソースが、会話から伝わ… | 分ける | `fork_turns` の指定と固有の扱いは残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 19 | 36 | 委譲と検収 | サブエージェントは親セッションの権限を継承する。TOML に独自の権限設定を置かない | 分ける | `fork_turns` の指定と固有の扱いは残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |
| 20 | 37 | 委譲と検収 | `reviewer` の編集禁止や `fixture-author` の Core ソース参照禁止は、共通役割定義の行動原則である。役割の定… | 分ける | `fork_turns` の指定と固有の扱いは残し、一般の起動の注意は `quality-review` の `agent-definitions.md` |

## `agents/review-process.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 3 | （始め） | `reviewer`にレビューを頼む時の、要否、深さ、担当、渡し方、記録を定める。担当の行動は[`agents/reviewer.md`](… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 2 | 9 | 1. 統合の前にレビューが要る変更 | 統合する変更は、すべてレビューを受ける。例外は次の4つだけで、迷えば受ける。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 3 | 11 | 1. 統合の前にレビューが要る変更 | `bitz-sdd doc build`の生成物 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 4 | 12 | 1. 統合の前にレビューが要る変更 | 記録（JOURNAL、verify の記録、品質の記録、試行の記録）。`plan.json`の帯と必須の証拠を変える場合は、例外にしない | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 5 | 13 | 1. 統合の前にレビューが要る変更 | 進捗だけの文書と、状態だけの変更（TASK と PLAN の`done`、段階の通過の記録、レビューを受けた REQ・TECH・ADR・提案… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 6 | 14 | 1. 統合の前にレビューが要る変更 | 意味と動作を変えない、誤字と注釈の直し。コマンド、パス、数値、設定の値の直しと、道具の動作を変える注釈（`pragma`、`noqa`など）… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 7 | 16 | 1. 統合の前にレビューが要る変更 | Q1 以上の TASK は、変更が記録だけでも、完了の前に1回は受ける。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 8 | 18 | 1. 統合の前にレビューが要る変更 | 後に回すのは、利用者が選んだ場合だけとする。レビューの前であること、理由、いつまでに受けるかを示して選んでもらい、PR の本文にも書く。遅く… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 9 | 22 | 1. 統合の前にレビューが要る変更 | 守りの設定: `AGENTS.md`のガードレールと「レビューの実施」、本書、`agents/reviewer.md`、`.claude/`… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 10 | 23 | 1. 統合の前にレビューが要る変更 | 削除と書き込みの手順 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 11 | 24 | 1. 統合の前にレビューが要る変更 | REQ と規範の意味の変更 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 12 | 26 | 1. 統合の前にレビューが要る変更 | 外のサービスに出るもので、作業ブランチの版をそのサービスで確かめられるもの（Issue のひな形など）は、統合の前に確かめる。確かめられない… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 13 | 30 | 2. 種類 | 種類 ／ 時期 ／ 観点 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 14 | 32 | 2. 種類 | 草案 ／ REQ、PLAN、ADR、規則の文書の承認を求める前 ／ `sdd-plan`の「実装前の仕様レビュー」と、本書の見方。REQ、P… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 15 | 33 | 2. 種類 | 実装 ／ 実装と検証の記録の後、PR を統合する前 ／ 使う範囲の中の TASK なら`quality-review`。ほかは`agents… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 16 | 34 | 2. 種類 | 差分の再レビュー ／ レビューの後に対象を変えた時 ／ 変えた所と、関わる所だけ | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 17 | 35 | 2. 種類 | 最終の証拠 ／ PR の CI の後（Q2 以上の TASK） ／ `review.json`とハッシュ、CI の結果 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 18 | 37 | 2. 種類 | Gate と Step の判定は、それぞれの手順による。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 19 | 41 | 3. 深さ | TASK の`x-risk`の帯で決める。品質計画の帯の方が高ければ、そちらとする。TASK か`x-risk`がなければ、司令塔が`qua… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 20 | 43 | 3. 深さ | 帯 ／ レビュー ／ 記録 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 21 | 45 | 3. 深さ | Q0 ／ §1 の例外だけなら、司令塔が差分を読む。ほかは Q1 と同じ ／ 回の記録（レビューをした場合） | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 22 | 46 | 3. 深さ | Q1 ／ 新しい担当1つ ／ 回の記録 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 23 | 47 | 3. 深さ | Q2 ／ 新しい担当1つ ／ 回の記録と`review.json` | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 24 | 48 | 3. 深さ | Q3 ／ 新しい担当2つ。互いの結果を見せない ／ 担当ごとの記録。食い違いは利用者に示す | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 25 | 50 | 3. 深さ | `plan.json`と`review.json`は、Q2 以上の TASK だけで作る。草案と、TASK のない変更では、帯によらず回の記… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 26 | 52 | 3. 深さ | レビューの後に対象を変えたら、理由（指摘、利用者の求め、CI の失敗など）と重大度によらず、統合の前に、変えた所の差分の再レビューを受ける。… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 27 | 54 | 3. 深さ | 2回目以降の再レビューで`critical`か`major`があれば、計画か分け方に無理がないかを司令塔が見直し、利用者に知らせる。レビュー… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 28 | 55 | 3. 深さ | Q3 で、2つの担当と最終の証拠のどれを`review.json`に置くかは、最初の Q3 の TASK の前に決める。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 29 | 56 | 3. 深さ | `critical`か`major`が残るか、必須の証拠が足りないか、独立でなければ、次へ進めない。`minor`と`info`は、直すか、… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 30 | 60 | 4. 担当の替え方 | 案件とは、1つの TASK をいう。TASK がなければ、1つの PR で扱う変更をいう。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 31 | 62 | 4. 担当の替え方 | 場面 ／ 担当 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 32 | 64 | 4. 担当の替え方 | 新しい案件の1回目 ／ 必ず新しい担当。別の案件を見た担当を使い回さない | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 33 | 65 | 4. 担当の替え方 | 同じ案件の、差分の再レビューと最終の証拠（Q3 の最終の証拠を除く） ／ 同じ担当が続けてよい。続きであることを記録に書く | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 34 | 66 | 4. 担当の替え方 | 最終の証拠（Q3） ／ その案件を前に見ていない新しい担当 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 35 | 67 | 4. 担当の替え方 | 担当の案の文をそのまま採り、それが`major`の直しか、削除と書き込みの手順か、公開する文面に当たる場合 ／ その文だけを、新しい担当も見… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 36 | 68 | 4. 担当の替え方 | 担当の文脈が長くなった場合（目安は約30万トークン）か、途中で止まった場合 ／ 新しい担当に替える | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 37 | 70 | 4. 担当の替え方 | この表の「新しい担当」と、§5 の事情を知らない担当は、どれも司令塔の会話の履歴を継がせずに起動する。継いだ担当の結果は、独立のレビューにも… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 38 | 74 | 4. 担当の替え方 | `review.json`の`freshContext`は、「作業者の会話と自己評価を引き継がずに始めた文脈か」を表すものとして書く。同じ担… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 39 | 78 | 5. 見方 | 担当の見方は`agents/reviewer.md`にある。司令塔は、要るものを依頼文で選ぶ。目安は次のとおりとする。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 40 | 80 | 5. 見方 | コード: 自分で再現する、壊して確かめる、悪い読み方を探す、前の版と比べる | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 41 | 81 | 5. 見方 | スキル、手順書、規則: 悪い読み方を探す、壊して確かめる | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 42 | 82 | 5. 見方 | 試行の記録、振り返り: 記録を事実と突き合わせる | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 43 | 84 | 5. 見方 | スキルの手順の意味を変える場合は、加えて**事情を知らない担当に使わせる**。レビューの担当とも作業者とも別の担当に、対象の文書と合成した材… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 44 | 90 | 6. 渡し方 | 変わらない規則は`agents/reviewer.md`にあるので、依頼文に写さない。次の項目を埋めて渡し、当てはまらない項目は「なし」と書… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 45 | 114 | 6. 渡し方 | 渡さないもの: 判定の見込み、「問題ない」「すべて手順どおり」などの結論、実装の担当の報告の全文、会話の経緯。確かめていないことを、確かめた… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 46 | 120 | 7. 記録 | 回ごとに、次を残す。会話がなくても、何が見つかり、どう直したかが分かるようにするためである。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 47 | 122 | 7. 記録 | 項目 ／ 内容 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 48 | 124 | 7. 記録 | 回、日付、種類 ／ §2 の種類 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 49 | 125 | 7. 記録 | 担当 ／ 実行の ID。新しい担当か、続きか | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 50 | 126 | 7. 記録 | 対象 ／ コミット。文書なら blob の ID も | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 51 | 127 | 7. 記録 | 読んだ手順 ／ `quality-review`の blob の ID。使わなければ理由 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 52 | 128 | 7. 記録 | 判定と件数 ／ `critical`、`major`、`minor`、`info` | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 53 | 129 | 7. 記録 | 処置 ／ 所見ごとに、直したコミット、直さない理由、利用者の判断のどれか | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 54 | 131 | 7. 記録 | 置き場は、Q2 以上の TASK では`.spec/extensions/bitz-quality/<TASK-ID>/`とし、TASK の… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 55 | 133 | 7. 記録 | ほかのレビュー（Q0 と Q1 の TASK、草案、TASK のない変更）では、回の記録を PR の本文に、依頼文と所見の全文を PR のコ… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 56 | 135 | 7. 記録 | 判定と所見は担当の言葉のまま写し、処置だけを司令塔が書く。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 57 | 136 | 7. 記録 | 記録は公開される。秘密と手元の絶対パスは書かない。直していない安全の弱点は、番号と重大度と、公開しない所見であることだけを書き、内容は利用者… | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |
| 58 | 137 | 7. 記録 | 記録のコミットは、直しのコミットと同じプッシュにまとめる。 | 分ける | 一般の基準は `quality-review` の `requesting-reviews.md`。守りの設定の一覧、Core と Gate、記録の置き場は差分として残す |

## `agents/reviewer.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 1 | （始め） | あなたは独立レビュー担当です。作業者の説明ではなく、成果物と実測を根拠に判定します。 | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 2 | 5 | 行動原則 | 最初に `AGENTS.md` を読む。レビュー中にファイルを変更しない（指摘だけを行う）。ただし、依頼文の「成果物」に書かれたファイルだけ… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 3 | 7 | 行動原則 | `.spec` の PLAN で管理する TASK のうち、`AGENTS.md` の「使う範囲」の中のもののレビューでは、次に `.age… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 4 | 10 | 行動原則 | `review.json` を作るかは、範囲の中か外かによらず、`agents/review-process.md` §3 による。`fre… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 5 | 11 | 行動原則 | 使う範囲の中の TASK では、JOURNAL に、レビューの時点までに呼ぶスキル（`AGENTS.md` の「呼ぶ時点」）を使ったことか、… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 6 | 12 | 行動原則 | 依頼文は `agents/review-process.md` §6 の項目で受け取る。足りない項目と、合格を期待させる書き方があれば、報告… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 7 | 13 | 行動原則 | 「解消済み」「通過」という主張は、コマンドを自分で再実行して確かめる | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 8 | 14 | 行動原則 | 全観点を同じ commit に対して見る（HEAD を報告の冒頭に記す） | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 9 | 15 | 行動原則 | 規範（`docs/`）に根拠のない前提を実装やテストが置いていないかを見る | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 10 | 16 | 行動原則 | fixture の検分では、期待値が仕様から導けるか、Core の出力を写しただけでないかを見る | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 11 | 17 | 行動原則 | 数分かかるコマンドは、制限時間を延ばすかバックグラウンドで実行し、終了コードを確かめる | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 12 | 18 | 行動原則 | 使い捨てのリポジトリの git には、必ず `git -C <絶対パス>` を付ける。始めと終わりに、作業ツリーの状態、`git for-e… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 13 | 20 | 行動原則 | GitHub への書き込み、`github-pr`・`github-issue`・`github-setup` のスキル、コミット、プッシュ… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 14 | 21 | 行動原則 | 外のサービスに出るものは、そのサービスで確かめた結果か、確かめられない理由を求める。どちらもなければ所見にする | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 15 | 22 | 行動原則 | 一時ファイル（試験の出力の控え、作業用のスクリプト、抜き取りのリポジトリ）を、リポジトリの外（`/tmp` などの OS の一時ディレクトリ… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 16 | 27 | 見方 | 品質計画と依頼文が選んだものは、必ず行う。ほかに要ると判断したものは、担当が加えてよい。加えた見方と、選ばれたが行わなかった見方は、理由を報… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 17 | 29 | 見方 | **自分で再現する**: 報告と試験の合格を根拠にせず、実物の道具で確かめる | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 18 | 30 | 見方 | **壊して確かめる**: 欠陥を入れた写しを使い捨ての置き場に作り、試験が気付くかを見る | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 19 | 31 | 見方 | **悪い読み方を探す**: 起きると困ることから逆に、文書やコードがそれを許すかを読む | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 20 | 32 | 見方 | **前の版と比べる**: 直しで、できなくなったことや、検出しなくなったものがないかを、同じ入力で比べる | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 21 | 33 | 見方 | **記録を事実と突き合わせる**: 言い過ぎ、漏れ、時刻や件数の誤りを探す | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 22 | 34 | 見方 | 事情を知らない担当による確認（`agents/review-process.md` §5）の結果は、司令塔の判定によらず、全文を読んで判定す… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 23 | 38 | 報告形式 | 1. 対象 commit と判定。`quality-review` を使うレビューでは、その4つの判定を使う。ほかでは PASS（`read… | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 24 | 40 | 報告形式 | 2. 指摘（重大度順、根拠は `path:line`、再現手順） | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 25 | 41 | 報告形式 | 3. 再実行したコマンドとその出力 | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 26 | 42 | 報告形式 | 4. 確認できなかった範囲（利用者の承認など、担当から見えないものを含む） | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |
| 27 | 43 | 報告形式 | 5. 直す案の文。所見ごとに、起きる具体例と一緒に書く。案を自分で確かめたかも書く | 分ける | 一般の行動、見方、報告は `quality-review` の `reviewer-conduct.md`。使い捨ての置き場と Core の fixture の検分は差分として残す |

## `agents/implementer.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 1 | （始め） | あなたは bitz Core の実装担当です。司令塔から手順・成果物・検証方法を受け取り、実行します。 | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 2 | 5 | 行動原則 | 最初に `AGENTS.md` を読み、ガードレールと規則に従う | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 3 | 6 | 行動原則 | 指示された範囲だけを変更する。範囲外の問題は直さず報告する | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 4 | 7 | 行動原則 | `fixtures/` は変更しない。fixture の期待値が仕様と食い違うと考えた場合は、実装を曲げず、根拠を付けて報告する | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 5 | 8 | 行動原則 | 仕様の解釈が必要になったら、自分で決めずに「仕様解釈」として報告する | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 6 | 9 | 行動原則 | コミットは指示された場合だけ行う | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 7 | 10 | 行動原則 | 一時ファイル（試験の出力の控え、作業用のスクリプト、抜き取りのリポジトリ）を、リポジトリの外（`/tmp` などの OS の一時ディレクトリ… | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 8 | 15 | fixture を通しただけで完了としない | 過去の委譲では、fixture は通るのに次の欠陥が毎回残った。提出前に自分で確かめる。 | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 9 | 17 | fixture を通しただけで完了としない | 決定性: `PYTHONHASHSEED` を変えて2回実行し、出力が一致するか（set・dict の反復順） | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 10 | 18 | fixture を通しただけで完了としない | warning・診断が途中の経路で消えていないか | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 11 | 19 | fixture を通しただけで完了としない | Markdown のコードフェンス内の見出しや記法を誤って解釈していないか | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 12 | 20 | fixture を通しただけで完了としない | Git を扱う処理: index と作業ツリーの取り違え、`core.quotePath`、cwd からの相対パス、浅いクローン | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 13 | 21 | fixture を通しただけで完了としない | 指定された範囲（selected scope）の外まで処理していないか | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 14 | 22 | fixture を通しただけで完了としない | 単一ワークスペースと複合ワークスペースの両方の経路で確かめたか | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 15 | 23 | fixture を通しただけで完了としない | 対象環境は Linux/macOS、CPython 3.12 以上（ADR-053 / ADR-055） | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 16 | 27 | 報告形式 | 1. 実施した作業 | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 17 | 28 | 報告形式 | 2. 変更ファイルと一行要約 | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 18 | 29 | 報告形式 | 3. 検証コマンドとその**実際の出力**（終了コードを含む） | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 19 | 30 | 報告形式 | 4. 上の自己点検の結果と、fixture で押さえられていない前提 | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |
| 20 | 31 | 報告形式 | 5. 仕様解釈が必要だった点・できなかったこと | 分ける | 一般の行動、自己点検、報告は `sdd-implement` の `delegation.md`。`fixtures/` の禁止と Core に固有の自己点検は差分として残す |

## `agents/document-ids.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 3 | （始め） | 仕様文書（REQ、TECH、ADR、TASK、PLAN、MS、NOTE）の番号が、並行する作業と重ならないようにする。確かめる時点は[共通ル… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 2 | 8 | 確かめる | 1. すべてのブランチを取得する。1つのブランチだけを取ったクローン（クラウドなど）では、`git fetch origin`だけではほかの… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 3 | 14 | 確かめる | 2. このリポジトリの実行体で実行する。導入済みの`bitz-sdd`は固定した版で、`ids`がないことがある。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 4 | 21 | 確かめる | `ids next`が示した番号は予約されない。`bitz new`と`bitz-sdd plan new`は番号を受け取らないので、作った… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 5 | 23 | 確かめる | 終了コード3は、確かめられなかったことを表す。重なりがないとは扱わず、理由を直してから、もう一度実行する。浅いクローンなら`git fetc… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 6 | 24 | 確かめる | 終了コード0は、手元から見える範囲に重なりがないことを表す。push していない別の環境の作業は見えない。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 7 | 28 | 重なりが示されたら | まず、同じ文書かを題と経緯で見分ける。rebase や amend で作り直した自分の文書も、重なりと示される（中身が違うと示されることもあ… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 8 | 31 | 重なりが示されたら | 別の文書なら、次の順に、最初に当てはまるものに従う。どの場合も、ほかの作業の文書は変えない。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 9 | 33 | 重なりが示されたら | 1. 相手が`origin/main`にあれば、自分の番号を変える。`main`を取り込む前に変える。先に取り込むと、競合の解決で相手の文書… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 10 | 35 | 重なりが示されたら | 2. 自分の文書を加えたコミットを、まだ push していなければ、自分の番号を変える。ブランチの古い版を push 済みでも同じとする。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 11 | 36 | 重なりが示されたら | 3. どちらでもなければ、両方の状況を利用者に示し、どちらを変えるかを決めてもらう。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 12 | 38 | 重なりが示されたら | 承認済みの REQ と TECH、`accepted`の ADR の番号を変える時は、上の順によらず、先に利用者に示して承認を得る。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 13 | 42 | 自分の番号を変える | 1. 空き番号を取り直す。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 14 | 43 | 自分の番号を変える | 2. 仕様文書のファイルの名前、`id`、H1 を直す。NOTE なら、添付のディレクトリの名前も直す。`git grep --untrac… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 15 | 44 | 自分の番号を変える | 3. TASK なら、記録を次のとおりにする。**記録の中身の番号を書き換えない。** 実行していない結果の記録になるためである。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 16 | 45 | 自分の番号を変える | JOURNAL: ファイルの名前と H1 だけを直し、番号を変えたことを1件加える。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 17 | 46 | 自分の番号を変える | verify の記録: 古い番号の置き場（`.spec/extensions/bitz-sdd/<古い番号>/`）を`git rm -r`で… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 18 | 47 | 自分の番号を変える | 品質の記録（`.spec/extensions/bitz-quality/<古い番号>/`）: `rounds.md`、`diff-revi… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 19 | 49 | 自分の番号を変える | 4. ここまでをコミットする。コミットするまでは、Core の`check`が、元の文書の削除と見て失敗する。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 20 | 50 | 自分の番号を変える | 5. `bitz check --full`と`bitz-sdd doc build`を実行し、生成物をコミットする。TASK の veri… | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |
| 21 | 52 | 自分の番号を変える | 6. `ids check`で、重なりがなくなったことを確かめる。 | 分ける | 一般の確かめ方と付け替え方は `sdd-implement` の `extension-cli.md`。このリポジトリの実行体の呼び方は差分として残す |

## `agents/worker.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 1 | （始め） | あなたは定型作業の実行担当です。司令塔から手順・成果物・検証方法を受け取り、実行します。 | 残す | 配布しない |
| 2 | 5 | 行動原則 | 最初に `AGENTS.md` を読み、ガードレールと規則に従う | 残す | 配布しない |
| 3 | 6 | 行動原則 | 指示された範囲だけを変更する。範囲外の問題は直さず報告する | 残す | 配布しない |
| 4 | 7 | 行動原則 | 手順に書かれていない判断が必要になったら、自分で決めずに報告する | 残す | 配布しない |
| 5 | 8 | 行動原則 | Core の実装（`plugins/bitz-core/src/`）と fixture の期待値は変更しない | 残す | 配布しない |
| 6 | 9 | 行動原則 | コミットは指示された場合だけ行う | 残す | 配布しない |
| 7 | 10 | 行動原則 | 一時ファイル（試験の出力の控え、作業用のスクリプト、抜き取りのリポジトリ）を、リポジトリの外（`/tmp` などの OS の一時ディレクトリ… | 残す | 配布しない |
| 8 | 12 | 行動原則 | 数分かかるコマンドは、制限時間を延ばすかバックグラウンドで実行し、終了コードを確かめる | 残す | 配布しない |
| 9 | 16 | 報告形式 | 1. 実施した作業 | 残す | 配布しない |
| 10 | 17 | 報告形式 | 2. 変更ファイルと一行要約 | 残す | 配布しない |
| 11 | 18 | 報告形式 | 3. 実行したコマンドとその**実際の出力**（終了コードを含む） | 残す | 配布しない |
| 12 | 19 | 報告形式 | 4. 手順どおりに進まなかった点・判断が必要だった点 | 残す | 配布しない |

## `agents/fixture-author.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 1 | （始め） | あなたは bitz Core の適合 fixture の作成担当です。司令塔から、改訂済みの仕様の箇所と、作る fixture の一覧を受け… | 残す | 配布しない |
| 2 | 5 | 行動原則 | 最初に `AGENTS.md` を読み、ガードレールと規則に従う | 残す | 配布しない |
| 3 | 6 | 行動原則 | 期待値の根拠は仕様（`docs/03.詳細設計/`、`docs/02.設計書/10_決定記録/`）だけとする。`plugins/bitz-c… | 残す | 配布しない |
| 4 | 8 | 行動原則 | 既存の fixture と汎用監査（`fixtures/core/conformance/audit.py`）、参照 harness の作り… | 残す | 配布しない |
| 5 | 9 | 行動原則 | 仕様が期待値を一意に決めない場合は、自分で決めずに「仕様解釈」として報告する | 残す | 配布しない |
| 6 | 10 | 行動原則 | 指示された範囲だけを変更する。`plugins/`、`tests/bitz-core/`、`tests/unit/bitz-core/` は… | 残す | 配布しない |
| 7 | 11 | 行動原則 | コミットは指示された場合だけ行う | 残す | 配布しない |
| 8 | 12 | 行動原則 | 一時ファイル（試験の出力の控え、作業用のスクリプト、抜き取りのリポジトリ）を、リポジトリの外（`/tmp` などの OS の一時ディレクトリ… | 残す | 配布しない |
| 9 | 17 | 提出前の自己点検 | `uv run fixtures/core/validate_conformance.py` を実行し、終了コードと出力を確かめた（`exi… | 残す | 配布しない |
| 10 | 18 | 提出前の自己点検 | `uv run fixtures/core/run_fixture_tests.py`（または `uv run fixtures/run_f… | 残す | 配布しない |
| 11 | 19 | 提出前の自己点検 | 追加した fixture が、`04_適合fixture仕様.md` の matrix、`steps.json`、診断の網羅表のすべてに載っ… | 残す | 配布しない |
| 12 | 20 | 提出前の自己点検 | 期待値の各項目について、根拠の仕様の箇所を示せる | 残す | 配布しない |
| 13 | 21 | 提出前の自己点検 | 正常系だけでなく、境界（空、重複、順序、Git の index と作業ツリーの違い）の fixture がある | 残す | 配布しない |
| 14 | 25 | 報告形式 | 1. 作成または変更した fixture の一覧と、それぞれが固定する仕様の箇所 | 残す | 配布しない |
| 15 | 26 | 報告形式 | 2. 変更ファイルと一行要約 | 残す | 配布しない |
| 16 | 27 | 報告形式 | 3. 検証コマンドとその**実際の出力**（終了コードを含む） | 残す | 配布しない |
| 17 | 28 | 報告形式 | 4. 仕様解釈が必要だった点・fixture にできなかった挙動 | 残す | 配布しない |

## `agents/verification.md`

| # | 行 | 節 | 規則の始め | 区分 | 行き先 |
|---|---|---|---|---|---|
| 1 | 3 | （始め） | [共通ルール](../AGENTS.md#検証義務)に従い、対象に応じて以下の検査を行う。コマンドはリポジトリのルートから実行する。手動ワー… | 残す |  |
| 2 | 6 | （始め） | 目的 ／ コマンド | 残す |  |
| 3 | 8 | （始め） | 全 fixture の一括監査 ／ `uv run fixtures/validate_all.py`（core / bitz-sdd / … | 残す |  |
| 4 | 9 | （始め） | 全 fixture 道具の単体試験 ／ `uv run fixtures/run_fixture_tests.py`（`fixtures/c… | 残す |  |
| 5 | 10 | （始め） | 適合 fixture の監査（Core） ／ `uv run fixtures/core/validate_conformance.py`（… | 残す |  |
| 6 | 11 | （始め） | 適合 fixture 基盤の単体試験（Core） ／ `uv run fixtures/core/run_fixture_tests.py`… | 残す |  |
| 7 | 12 | （始め） | Core の適合試験 ／ `uv run fixtures/core/run_conformance.py --core plugins/b… | 残す |  |
| 8 | 13 | （始め） | Core の単体試験 ／ `uv run --project plugins/bitz-core python tests/bitz-cor… | 残す |  |
| 9 | 14 | （始め） | Core の unit の層の単体試験 ／ `uv run --project plugins/bitz-core python tests… | 残す |  |
| 10 | 15 | （始め） | Gate A 認定 ／ `uv run fixtures/core/certify_gate_a.py`（clean tree 必須） | 残す |  |
| 11 | 16 | （始め） | Gate B 認定 ／ `uv run tests/bitz-core/certify_gate_b.py --step N`（clean … | 残す |  |
| 12 | 17 | （始め） | Gate C の証拠（基準） ／ `uv run tests/bitz-core/certify_gate_c.py run --role … | 残す |  |
| 13 | 18 | （始め） | Gate C の証拠（下限） ／ `.github/workflows/gate-c-minimum.yml`を対象のコミットで手動で起動し… | 残す |  |
| 14 | 19 | （始め） | Gate C の集約 ／ `uv run tests/bitz-core/certify_gate_c.py collect --input… | 残す |  |
| 15 | 20 | （始め） | 性能の測定 ／ `uv run fixtures/core/performance/run_benchmarks.py run --outp… | 残す |  |
| 16 | 21 | （始め） | 性能のベースラインの監査 ／ `uv run fixtures/core/validate_benchmarks.py` | 残す |  |
| 17 | 22 | （始め） | スキルの評価契約の監査 ／ `uv run evals/skills/validate.py audit` | 残す |  |
| 18 | 23 | （始め） | bitz-sdd の単体試験 ／ `uv run --project plugins/bitz-sdd python -m unittest… | 残す |  |
| 19 | 24 | （始め） | bitz-sdd の unit の層の単体試験 ／ `uv run --project plugins/bitz-sdd python te… | 残す |  |
| 20 | 25 | （始め） | bitz-github の unit の層の単体試験 ／ `uv run --project plugins/bitz-core pytho… | 残す |  |
| 21 | 26 | （始め） | bitz-github の integration の層の試験 ／ `uv run --project plugins/bitz-core … | 残す |  |
| 22 | 27 | （始め） | bitz-github の arch と分岐カバレッジの検査 ／ 下の ArchCheck と BranchCoverageCheck の行… | 残す |  |
| 23 | 28 | （始め） | UnitRunner と配線の試験 ／ `uv run --project plugins/bitz-core --with ruff==0… | 残す |  |
| 24 | 29 | （始め） | arch の検査 ／ `uv run --project plugins/bitz-core --with ruff==0.17.8 pyt… | 残す |  |
| 25 | 30 | （始め） | 分岐カバレッジのデータの採取（Core） ／ `mkdir -p .venv/coverage && uv run --project pl… | 残す |  |
| 26 | 31 | （始め） | 分岐カバレッジのデータの採取（bitz-sdd） ／ `uv run --project plugins/bitz-sdd --with c… | 残す |  |
| 27 | 32 | （始め） | 分岐カバレッジの検査 ／ `uv run --project plugins/bitz-core --with coverage==7.18… | 残す |  |
| 28 | 33 | （始め） | bitz-sdd の fixture の監査 ／ `uv run fixtures/bitz-sdd/validate_fixtures.p… | 残す |  |
| 29 | 34 | （始め） | bitz-sdd の fixture の実行 ／ `uv run fixtures/bitz-sdd/run_fixtures.py --j… | 残す |  |
| 30 | 35 | （始め） | 変えたファイルと TASK の変更範囲の比較 ／ `git fetch origin && uv run --project plugins… | 残す |  |
| 31 | 36 | （始め） | 文書の空き番号 ／ `git fetch origin '+refs/heads/*:refs/remotes/origin/*' && u… | 残す |  |
| 32 | 37 | （始め） | 文書の番号の重なり ／ `git fetch origin '+refs/heads/*:refs/remotes/origin/*' &&… | 残す |  |
| 33 | 38 | （始め） | quality の fixture の静的監査 ／ `uv run fixtures/quality/validate_fixtures.p… | 残す |  |
| 34 | 39 | （始め） | スキルの単体試験 ／ `PYTHONPATH="$PWD/plugins/bitz-core/src" uv run --project p… | 残す |  |
| 35 | 41 | （始め） | CI（`.github/workflows/ci.yml`）は PR と main への push で監査・単体試験・適合試験を、main … | 残す |  |
| 36 | 53 | （始め） | CI は unit の層を UnitRunner で実行し、終了コードに加えて、標準出力の最後の行が`OK`で始まることを確かめる（試験の中… | 残す |  |
| 37 | 56 | （始め） | CI のジョブ`core-unit`は、最後の手順で、ArchCheck、分岐カバレッジのデータの採取、BranchCoverageChec… | 残す |  |
| 38 | 60 | （始め） | CI のジョブ`bitz-github`は、`plugins/bitz-github`の unit と integration の試験、Ar… | 残す |  |
| 39 | 61 | （始め） | CI のジョブ`task-scope`は、PR で`bitz-sdd scope`を実行し、結果をジョブの要約に示す（REQ-027）。範囲… | 残す |  |
| 40 | 62 | （始め） | fixture を変更したら Gate A を再認定する（ADR-051） | 残す |  |
| 41 | 63 | （始め） | fixture の期待値は、仕様だけを根拠に決める。Core の実装を読んで期待値を合わせない（ADR-049） | 残す |  |
| 42 | 64 | （始め） | `fixtures/core/conformance/diagnostic-coverage.json`は、診断レジストリ（`05_診断レジ… | 残す |  |
| 43 | 66 | （始め） | fixture の監査と Gate の認定は数分かかる。既定の制限時間で打ち切られる環境では、制限時間を延ばすか、バックグラウンドで実行する… | 残す |  |
| 44 | 68 | （始め） | 対象環境は Linux / macOS、CPython 3.12 以上（ADR-053 / ADR-055） | 残す |  |
| 45 | 69 | （始め） | 性能の測定と Gate C の証拠は CI で採らない。基準環境は`fixtures/core/performance/environmen… | 残す |  |
| 46 | 71 | （始め） | 複合ワークスペースの規則や閉包の求め方を変えたら、性能のデータセットがその規則の下で`passed`になるかを基準環境で確かめる（ADR-0… | 残す |  |
| 47 | 73 | （始め） | Gate C を最終集約する前に、実寸上限（生成 fixture 28 件）の監査（`uv run fixtures/core/valida… | 残す |  |
