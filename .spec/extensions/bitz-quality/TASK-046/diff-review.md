# TASK-046 独立品質レビューの記録（diff-review）

- 対象のコミット: `2e4f3bec73447930296de69ac3537730ccc4b8dd`（PR #555）
- 基準版: `ae08481878bc6994e9ebe8d310f6da736f2a99ab`（検分のときの `origin/main`）
- レビューの実行 ID: `review-046-2`（1回目は `review-046-1`、対象 `edb22b871aa1dad57e2863f83cf9b118d50472c2`）。どちらも同じ検分者で、実装、試験、計画の作成に関わっていない
- 正とした文書: REQ-016、`plugins/bitz-github/spec/01_policy.md`、ADR-110、TASK-046、品質計画 `plan.json`
- リスク帯: Q2（計画の帯を保つ）
- 判定: PASS（`review.json` の `decision` は `ready`）。未解決の critical、major、minor は0件、info は5件
- このファイルは、再レビューの後に、そのときの実行の結果をまとめたものである。JOURNAL、PR の本文、verify の記録にある成功の記述は、判定の根拠にしていない

## 1. 差分の範囲

- `git diff origin/main...HEAD` のうち、規範、コード、試験、CI、設定、要求の変更と、1回目の対象からの差分の全行を読んだ。計画と verify の記録の JSON は、必要な項目を照合した
- `bitz check TASK-046 --base origin/main` は終了コード1だった。範囲の外とされたのは `docs/` の生成物3件（`docs/review-dashboard.md`、`docs/specs/REQ-016.md`、`docs/traceability.md`）だけで、
  独立したコミット `edb22b871` に分かれている
- REQ-016 の変更は、フロントマターの `tests` の登録だけである
- verify の記録（`5617275fc50e3b212391068b7f0a2a4910998d65`）から対象のコミットまでの差は、記録と JOURNAL だけである

## 2. 再実行した検査

対象のコミットの、変更のない作業ツリーで実行した。

| 検査 | 終了コード | 結果 |
|---|---|---|
| bitz-github の unit（UnitRunner） | 0 | 84件 |
| bitz-github の integration | 0 | 58件 |
| `tests/tools/test_repo_wiring.py` | 0 | 44件 |
| 上の unit と integration（CPython 3.13、3.14） | 0 | 142件ずつ |
| ArchCheck | 0 | 違反0件、警告0件（`arch.md`） |
| BranchCoverageCheck | 0 | 172/172（`branch-coverage.md`） |
| `bitz context TASK-046 --purpose verify` | 0 | `passed`、解決は完全、試験のない規範文は0件 |
| `bitz check TASK-046`、`bitz check --full` | 0 | `passed` |
| `bitz verify TASK-046` | 0 | `passed`（integration 54件、unit 84件） |
| `bitz-sdd lint`、`bitz-sdd doc build --check` | 0 | 誤り0件 |

integration の58件と verify の54件の差は、REQ-016 の `tests` に登録のない `tests/bitz-github/test_entry_point.py` の4件である。CI の専用のジョブと検証コマンドでは動く。

## 3. 重点ごとの確認

- **使う版**: 方針は、既定のブランチの先頭のコミットの ID を指定して取得する。ブランチの名前で取得する変異と、手元のファイルを読む変異は、試験が検出した
- **対象の決定**: 36通りの URL を純粋核に渡した。GitHub のホスト、SSH の形、知らないスキーム、記号や符号化の混ざったものは、どれも対象を決めなかった。
  除かれたのは、ほかのホストの `http`、`https` の URL、`file` の URL、ローカルのパスだけだった。偽の gh と実際の git でも、別名、`www.github.com`、`pushurl` だけのリモートを試した
- **方針がない、確かめられない、誤りの区別**: 応答の種類ごとの試験を読み、404、401、403、409 を取り違える変異を試験が検出することを確かめた。実際の GitHub では、方針のないリポジトリが4、読めないリポジトリが3になった
- **出力の安全**: gh と git の標準エラー出力、例外の文、応答の本文、引数の値を写す変異を、試験が検出した。不正なトークンと、認証情報を含むプロキシの URL を渡しても、出力に出なかった（1回目の対象で実行した）
- **CI の配線**: 検査の手順が1つという試験は、ジョブごとに1つで、ほかのジョブに0という条件に保たれている。`ci.yml` とこの試験は、1回目の対象から変わっていない

## 4. 変異の結果

複製に変異を1つずつ入れ、unit と integration（`ci.yml` の変異では `test_repo_wiring.py`）を実行した。

| 対象 | 変異 | 検出 | 検出しなかったもの |
|---|---|---|---|
| `edb22b871` の道具 | 46通り | 44通り | TOML の例外の文を写す変異（minor 3 とし、解消済み）、`casefold` を `lower` に替える変異（実害なし） |
| `edb22b871` の `ci.yml` | 9通り | 9通り | なし |
| `2e4f3bec7` の道具、JSON Schema、規範 | 44通り | 40通り | JSON Schema の `User`（info 1）、理由の文の `User` の表記、ホストの判定での逆斜線と改行の扱い（今の動作は規範に合う） |

## 5. 所見の解消の経緯

1回目の判定は `not_ready` だった。5件の所見（major 1件、minor 4件）と、info のうち3件が、対象のコミットで解消した。

| 所見 | 1回目の根拠 | 対象のコミットでの確認 |
|---|---|---|
| major: GitHub を指すリモートの一部を黙って除き、別のリポジトリを選ぶ（AC-12） | `git@github.com-work:org/app.git` と `https://github.com/vendor/lib.git` の2つで、`vendor/lib` の方針を終了コード0で返した。`www.github.com` でも同じ | 同じ手順で、gh を起動せずに `TARGET-UNDECIDED`、終了コード4 |
| minor: 所有者の名前の下線を認めない | `--repo alice_acme/repo` が引数の誤りになった | GitHub への要求まで進んだ |
| minor: 64 KiB 以下の方針で約4 GB のメモリを使う | 65,422 バイトの内容で、最大4,104 MB | 上限を16 KiB に下げた。上限に近い2通りで、最大272 MB、0.9秒以下 |
| minor: 例外の文を写さないことの試験が恒真 | 例外の文を写す変異で、すべての試験が通った | 同じ変異で試験が失敗した |
| minor: `branch.bypassActors` が GitHub の形を表しきれない | `User` と迂回の場面を書けない | `User` を加え、場面によらず数えると規範に書いた。PR だけの迂回も数えるので、`[]` と書いた方針が誤って一致にならない |
| info: JSON Schema との違いの説明、古い Python、書式の文字 | README の説明と合わない、構文の誤りで終わる見込み、U+202E がそのまま出る | README、入口の版の確認、規範 §5.3 で対応した |

残る info は次の5件で、受け入れの条件にしていない。詳しい根拠は `review.json` にある。

1. 一致の試験が、JSON Schema の `User` の欠落を検出しない（今の JSON Schema は正しい）
2. `.git/remotes/` に手で置いた古い形のリモートは、`git remote` の一覧に出ないので見落とす
3. 規範 §3.1 の箇条書きの直後の2つの文が、Markdown の表示で3番目の条件の続きになる見込み（表示はしていない）
4. 成り立たない期待値の組を正しい方針とする（TASK-047 で決めると JOURNAL にある）
5. コミットが見つからない404も、方針がないとする（REQ-016 のとおり）

## 6. 確かめなかったこと

- 3.12 より古い Python での実際の起動（版の値を差し替えた試験だけ）
- 実際の SSH の別名での通信、Enterprise Managed Users の実在するリポジトリ、非公開のリポジトリと権限の限られたトークン
- macOS での動作
- `tests/tools/` の残りの試験と、Core と bitz-sdd の試験の手元での実行（CI の結果で確認した）
