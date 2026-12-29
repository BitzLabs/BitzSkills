# TASK-129 独立品質レビュー所見

## 第1回実装品質レビュー（2026-12-29）

### 1. 判定・対象・独立性

- **対象 TASK**: `TASK-129`（`PLAN-030` P5、リスク帯 `Q2`）
- **対象コミット**: `3e5e469505c720d4bd7ba596602b233748dae328`（基準: `c2c1ebab2c549e9e2d6c212794bd3aa5a4e1bc93`、作業ブランチ `spec/plan-030-p5-tasks` の先端 `5a7ddb651a8810bfbf9534433a23f3a8cc048646` は検証記録・経過・依頼文の追加のみ）
- **判定**: `ready_with_conditions`（助言であり、利用者の承認・TASK 完了・出荷許可を代行しない）
- **条件**:
  - **C-01（F-01 対応）**: `extension-cli.md:224`（「気付きを残す」）から「段階のまとめ」の具体的な見出し（`## 段階のまとめ` / `### <段階のID>`）と途中追記可否（同 277 行目）への案内を追記するか、今回見送る理由を利用者へ明示して合意を取る（担当: 司令塔、期限/判断点: TASK-129 の完了判定または次回 `extension-cli.md` 更新時）
- **重大度別の件数**: `critical`: 0、`major`: 0、`minor`: 1、`info`: 2
- **独立性**: 成立（`independent: true`）。作業者・頼む側の非公開会話履歴や自己評価を継がない新しいサブエージェント文脈で開始し、一次文書・差分・実コマンド実行・壊して確かめる検証を直接行った。依頼文（`request-1.md`）に足りない項目や合格を誘導する記述はなかった。
- **JOURNAL のスキル記録確認**: `.spec/journal/TASK-129.md` の `行ったこと` に、レビュー時点までに必要なスキル（`sdd-plan`、`sdd-implement`、`quality-plan`）の使用が記録されていることを確認した。

---

### 2. 所見

#### F-01（`minor`）: `### 気付きを残す` から「段階のまとめ」の具体的な見出し名・途中追記可否への導線がない

- **場所**: `plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md:224`（関連: 同 277 行目、`plugins/bitz-sdd/skills/sdd-track/SKILL.md`）
- **起きる具体例**: `TASK-106` の気付き（`.spec/journal/TASK-106.md:21`）は、`### 気付きを残す` を読んだ時点で「段階のまとめの見出しと、段階の途中で書いてよいかが決まらない」という内容だった。本変更では `## 段階を通過させる > ### 気付きを集めて仕分ける`（277 行目）に `## 段階のまとめ` 配下の `### <段階のID>` へ段階の途中でも `- 気付き:` 書式で書き足してよいと明記されたが、`### 気付きを残す`（224 行目）は「段階のまとめ（PLANの本文に置く）」のままである。`sdd-track` の入口リンク（`#気付きを残す`）だけから段階途中で完了済み TASK 後の気付きを残そうとする担当は、下の「気付きを集めて仕分ける」まで読まないと見出し名と途中追記可否に気付きにくい。
- **根拠**: `extension-cli.md:224`・`277`、`TASK-106` JOURNAL 21 行目。なお、同ファイル 277 行目に明記済みであり、`REQ-039:AC-03` および `TASK-129` の完了条件は満たしているため、統合を止める重大事項ではない。
- **直す案**: 次回の文書更新時などに `extension-cli.md:224` の「段階のまとめ（PLANの本文に置く）」を「段階のまとめ（下の「気付きを集めて仕分ける」のとおり、PLAN本文の `## 段階のまとめ` 配下に置く）」のように案内し、`tests/skills/test_feedback_guidance.py` の `ITEMS[4]` もあわせて更新する（本レビューでは対象ファイル未変更のため案の実行確認は未実施）。

#### F-02（`info`）: `naive-use.md` の「終了後に削除」の記述と `.venv/probe-task-129/` の実状態のズレ

- **場所**: `.spec/extensions/bitz-quality/TASK-129/evidence/naive-use.md:6`
- **内容**: 6 行目に「合成材料（使い捨て置き場 `.venv/probe-task-129/naive-case/`、終了後に削除）」とあるが、検分時点で `.venv/probe-task-129/` 配下（`naive-case/` および `naive-use-1.md`）が残存していた（依頼文で元ログ参照先として提示するために残されていたとみられる）。検分で元ログ全文を確認する上では有益だったが、TASK 完了・PR 統合前の片付けで不要な使い捨て置き場 `.venv/probe-task-129/` を削除しておくとよい。

#### F-03（`info`）: `tests/skills/test_feedback_guidance.py` の更新に伴う `PLAN-030` P3・P4 の `PLAN-CHECK-CHANGED` / `PLAN-REGRESSION` 警告

- **場所**: `.spec/plans/PLAN-030.md`（`bitz-sdd lint --only-new-warnings` 出力）
- **内容**: `bitz-sdd lint --only-new-warnings --base c2c1ebab2c549e9e2d6c212794bd3aa5a4e1bc93 --format json` は終了コード 0（`passed_with_warnings`）で、`PLAN-CHECK-CHANGED`（`tests/skills/test_feedback_guidance.py` の変更）と `PLAN-REGRESSION`（P3・P4 の `verify` と `quality` が `stale`）を出した。P3・P4 でも参照している既存試験ファイルへ AC-03・AC-04 試験を追記したことによる仕様どおりの挙動であり、TASK-129 単独の欠陥ではないが、P5 の段階通過前に `bitz-sdd record verify --plan PLAN-030 --all-phases` および P3・P4 品質証拠の再確認処置が必要となる。

---

### 3. 観点別の検分結果

- **評価依頼 1（AC-03・AC-04・TASK-106 の気付きの充足）**:
  - `extension-cli.md` の「段階を通過させる」手順 2（255 行目）、「気付きを集めて仕分ける」（272〜279 行目）、「気付きを作り手に送る」（281〜287 行目）、および `sdd-converge/SKILL.md`（17 行目・70 行目）が、`REQ-039:AC-03`・`AC-04`・提案52 §4.2・`TASK-106` の気付き（見出し `## 段階のまとめ` / `### <段階のID>`、段階途中の追記可）を過不足なく満たしている。
  - 一時ワークスペースで `PLAN-001.md` 末尾に `## 段階のまとめ` / `### P1` と `- 気付き:` 行を追記して `bitz-sdd lint --format json`（0.22.3）を実行し、終了コード 0（`passed`、診断 0 件）を確認した。
- **評価依頼 2（事情を知らない担当の試行 `naive-use` と迷い 12 件の処置）**:
  - 元ログ `.venv/probe-task-129/naive-use-1.md` の全文を読み、`naive-use.md` の要約と照合した。秘密・個人情報・導入先名・業務コード・絶対パス・内部用語の 6 種除外、未修正の安全の弱点の公開 Issue からの分離と Security ページ案内、承認前作成禁止、無断確定禁止のすべてが手順どおり機能していた。
  - 迷い 12 件のうち 4 件（#2 TASK 特定方法、#5 3 区分の括弧説明、#8 確定結果の残し先、#9 作り手リポジトリ URL）を反映し、残り 8 件を直さないとした判断は妥当である（#11 の非公開報告時の事前承認についても、`判断の主体` の「作り手への送信を行わない」および立ち上がり規則で別の守りがある）。
- **評価依頼 3（`bitz-sdd` 0.22.3 版上げの網羅と非変更の確認）**:
  - `agents/release.md` ステップ 1 の全対象（`plugin.json`、`.claude-plugin/plugin.json`、`standing-rules.md` 目印、`pyproject.toml`、`src/bitz_sdd/__init__.py`、`core-compatibility.json`、`uv.lock`、`spec/01_共通契約.md` §3、`tests/bitz-sdd/`、`fixtures/bitz-sdd/`）が 0.22.3 で一致している。`plugins/bitz-sdd/`・`tests/bitz-sdd/`・`fixtures/bitz-sdd/` に `0.22.2` の取り残しはない（`spec/01_共通契約.md:73` の履歴列挙のみ）。
  - コミット `3e5e46950` の 946 ファイル差分（946 行追加・946 行削除）は全行が `0.22.2`→`0.22.3` の版更新のみであることを確認した。`plugins/bitz-sdd/src/` の変更は `__version__` のみで CLI 動作・スキル数（4 件）・`description` は変わっていない。変更した `sdd-converge`（0.1.7）・`sdd-implement`（0.1.11）の `metadata.version` / `updated` も更新済み。
- **特に疑う所 1（負の例による弱体化検出 — 壊して確かめる）**:
  - `test_feedback_guidance.py` は節内の非空行全体の完全一致で検査しており、除外 6 種（秘密・個人情報・導入先名・コード・パス・内部用語）の個別削除、公開 Issue 明示の削除、全文提示の削除、非公開報告の削除、末尾への例外箇条書き追加、URL 改変、段階のまとめ見出し削除の 12 種の改変を直接試したところ、すべて検出された。
- **特に疑う所 2（`REQ-039.md` の変更が意味変更に当たらないか）**:
  - 差分はフロントマター `tests[0].covers` への `REQ-039:AC-03`・`AC-04` 追加と `## Verification` の事実更新のみであり、`## Intent` と `## Acceptance Criteria`（AC-01〜AC-04）の文言は一切変わっていない。承認済み REQ の意味変更には当たらない。
- **特に疑う所 3（URL・相対リンクと配布物外参照検査の整合）**:
  - `extension-cli.md` の `https://github.com/BitzLabs/BitzSkills` および `sdd-converge/SKILL.md` の相対リンクは `test_plugin_distribution` および `test_sdd_converge_connection` を含む 39 件の試験をすべて通過した。
- **構造と試験の層の確認**:
  - 純粋核および CLI 動作の変更がない（`plugins/bitz-sdd/src/` の変更は `__version__` 定数 1 行のみ）ことを差分で直接確認した。`plan.json` で `unit-and-branch` を適用外とした判断は妥当である。

---

### 4. 読んだ資料（blob ID）と実行したコマンド

#### 読んだ資料（作業ツリー先端 `5a7ddb651a8810bfbf9534433a23f3a8cc048646` 時点の blob ID）

| パス | blob ID |
|---|---|
| `AGENTS.md` | `538bf30f97d394ac4b300daecfb95dd94c3bad99` |
| `agents/reviewer.md` | `29d51f29fc5adba558130df19e5fb2ade134a3f6` |
| `agents/review-process.md` | `730d0be12b71b222f3feecc4dffdc3afc9307e71` |
| `agents/release.md` | `16ff8d04e0735df2ba9ae69262c5798447525c3b` |
| `.agents/skills/quality-review/SKILL.md` | `162905d81a3053d7bc7dbbab253965674eb52090` |
| `.agents/skills/quality-review/references/reviewer-conduct.md` | `2d85de6c4795555c7d65e2a5734534c847b635ca` |
| `.agents/skills/quality-review/references/independence-and-evidence.md` | `0d8d3feb8fdfccd8aff1fb553bd87f168d907484` |
| `.agents/skills/quality-plan/references/structure-and-tests.md` | `17b0ab9011ded84d832b1f05051a1325f8cbf84f` |
| `.spec/tasks/TASK-129.md` | `6c836e8e32271f7a7c52db7e56dfa352f7804e62` |
| `.spec/requirements/REQ-039.md` | `3d0029037ca358e9874e0191b586aca10870e9e8` |
| `.spec/journal/TASK-129.md` | `a9021a392982d31d2bde766c7b1b143d66c623ac` |
| `.spec/journal/TASK-106.md` | `8a4ac843f8dbcb8e425def056d282ed1051eddc1` |
| `.spec/extensions/bitz-quality/TASK-129/plan.json` | `e2ba0da7e8efa3f7863f0eceabb11c13b22ce7b9` |
| `.spec/extensions/bitz-quality/TASK-129/request-1.md` | `610eb0d9b8f0ba5794901440a7aa806f7f6e5c11` |
| `.spec/extensions/bitz-quality/TASK-129/evidence/naive-use.md` | `91469823d109230fcbf275bb70523e01ac8b6ab2` |
| `.spec/extensions/bitz-sdd/TASK-129/observations/verify-3e5e469505c720d4bd7ba596602b233748dae328.json` | `a56be22735ecf11171ac6720122e7ccb4b62f7b8` |
| `plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md` | `27845c7c32d1fa097f07d5b587a353cdf0168e51` |
| `plugins/bitz-sdd/skills/sdd-converge/SKILL.md` | `faaaf99a9d9bac989b0ff0efb8ad0fea07dc4e8c` |
| `plugins/bitz-sdd/skills/sdd-implement/SKILL.md` | `71db7b29b131fef0100918c929e9b02ef6445a98` |
| `tests/skills/test_feedback_guidance.py` | `d730cbfba70c1e9cd9b2d3303a001343d1400700` |
| `tests/skills/test_plugin_distribution.py` | `b5553f38b1f834d140e820a37c959ae23785f96d` |
| `plugins/bitz-quality/schemas/quality-review.schema.json` | `7f393f72c219e4345d25ad5313da56c80b3fd3c3` |
| `docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md` | `f403d9668fc96b68b64af1871cfbf49ff0707a87` |

あわせて未追跡の試行元ログ `.venv/probe-task-129/naive-use-1.md` を全文直接読了した。

#### 実行したコマンドと結果

1. `bitz check TASK-129 --format json`（対象コミット `3e5e46950` の隔離チェックアウトおよび作業ツリー先端 `5a7ddb651` の両方で実行）: 終了コード `0`、`status: "passed"`、診断 0 件
2. `bitz context TASK-129 --purpose verify --format json`（同上）: 終了コード `0`、`status: "passed"`、`resolution.complete: true`、`contextDigest: "sha256:1bf6de9710b08f386b87b6ce7b49c3f18a93d4f539c5430c2c9c96390dc5c3df"`
3. `bitz-sdd lint --only-new-warnings --base c2c1ebab2c549e9e2d6c212794bd3aa5a4e1bc93 --format json`: 終了コード `0`、`status: "passed_with_warnings"`（`PLAN-CHECK-CHANGED` と `PLAN-REGRESSION` の警告 2 件。F-03 に記録）
4. `bitz-sdd scope TASK-129 --base c2c1ebab2c549e9e2d6c212794bd3aa5a4e1bc93 --format json`: 終了コード `0`、`status: "passed"`、`outside: []`、`outsideWorkspace: []`
5. `UV_OFFLINE=1 PYTHONPATH="$PWD/plugins/bitz-core/src:$PWD/plugins/bitz-sdd/src:$PWD/tests/skills" uv run --offline --project plugins/bitz-sdd python -m unittest test_feedback_guidance test_sdd_converge_connection test_plugin_distribution test_standing_rules`: 終了コード `0`（39 件通過）
6. `uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-129/plan.json`: 終了コード `0`、`status: "valid"`、`errors: []`
7. `UV_OFFLINE=1 uv run --offline --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'`: 終了コード `0`（545 件通過）
8. `uv run --offline --project plugins/bitz-sdd python fixtures/bitz-sdd/validate_fixtures.py`: 終了コード `0`（fixture 1209 件、問題 0 件）
9. `uv run --offline --project plugins/bitz-sdd python -m unittest discover -s fixtures/bitz-sdd/tests -p 'test_*.py'`: 終了コード `0`（60 件通過）
10. `uv run --offline --project plugins/bitz-sdd python fixtures/bitz-sdd/run_fixtures.py --jobs 6 --hash-seed 42`: 終了コード `0`（1209 件中 1209 件一致）
11. 壊して確かめる検証（`test_feedback_guidance.py` に対する 12 種の改変注入）: 終了コード `0`、12 種すべて検出
12. `PLAN-001.md` に `## 段階のまとめ` / `### P1` と `- 気付き:` 行を追記した一時ワークスペースでの `bitz-sdd lint --format json`（0.22.3）: 終了コード `0`、`status: "passed"`、診断 0 件

---

### 5. 確認できなかった範囲・写されていたもの・状態比較

- **確認できなかった範囲**:
  - 利用者の承認（TASK-129 の完了判断、段階通過判断）
  - リポジトリ外の見本プロジェクトでの実運用確認（次段の `TASK-130` で実施予定）
  - 固定複製 `.agents/skills/` と `AGENTS.md` の囲み版更新（`TASK-131` で実施予定）
  - `tests/skills/` のうち指定 4 モジュール以外の全 567 件の再実行（指定 4 モジュール 39 件と `verify-3e5e46950...json` の一次結果を確認済み）
- **文脈に自動で写されていたもの**: `AGENTS.md`（user_rules、1 件）、利用可能スキル一覧（7 件）、ワークスペース基本情報（OS・作業ディレクトリ・会話 ID）。作業者・頼む側の非公開会話や自己評価は含まれていない。
- **始めと終わりの状態の比較**: 開始時は `.worktrees/plan-030-p5`（`spec/plan-030-p5-tasks`、`5a7ddb651a8810bfbf9534433a23f3a8cc048646`）が clean。成果物 `diff-review.md` と `review.json` の 2 ファイルのみを作成し、使い捨て置き場 `.venv/probe-review-task-129/` は終了時に削除する。ブランチ・worktree 一覧に変化なし、手違いなし。
