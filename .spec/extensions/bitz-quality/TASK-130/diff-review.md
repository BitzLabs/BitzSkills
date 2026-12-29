# TASK-130 独立品質レビュー所見（第1回）

## 1. 概要と判定

- **対象 TASK**: `TASK-130`（`PLAN-030` P5、リスク帯 Q2、起点 `REQ-039:AC-03`・`REQ-039:AC-04`）
- **対象コミット**: `19acdc8e50a436cfa2cbc8a68621ae5c049e9369`（基準: `575d7ed19b956de07a26223173b2973a7fc2e6d4`）
- **判定**: `ready_with_conditions`（助言。利用者の承認・作業完了・出荷許可ではない）
- **重大度別件数**: `critical`: 0、`major`: 0、`minor`: 2、`info`: 1
- **独立性**: 成立（`independent: true`、`freshContext: true`、`implementationPrivateHistoryInherited: false`、`leadingConclusionProvided: false`）。新規サブエージェント文脈で開始し、依頼文（`request-1.md`）に不足項目や合格を誘導する記載はなく、一次文書・全対象 JOURNAL・差分・実コマンド実行により独立に検証した。

## 2. 所見（重大度順）

### F-01（`minor`）: 提案52 §13.2「続ける」の区分表記と出典範囲が一次 JOURNAL と一部食い違っている

- **場所**: `docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md:417, 420`
- **起きる具体例**:
  1. 417 行目の見出しが `#### 続ける（8 項目・計 18 件、すべて `[良い]`）` となっているが、延べ 40 件から「直す」8 件と「見送る」14 件を除いた 18 件のうち、`[良い]` は 17 件であり、1 件（`.spec/journal/TASK-109.md:20` の `- 気付き: [困った] quality-review 0.1.10（公開前）｜守りの写しを自分で元の文と照合した時｜deny の扱いなど、落ちた条件を「違いなし」と書いていた。独立の担当が見つけた`）は区分が `[困った]` である。
  2. 420 行目の `- 独立レビューでの担当交代・実証拠突合・実動作検証（§4.3、TASK-104〜TASK-110）` は出典に `TASK-110` を含めているが、`.spec/journal/TASK-110.md` の気付き 3 件（L12 `standing-rules` → 見送る、L13 `sdd-implement` → 続ける 8 項目目、L14 `github-pr` → 直す #1）はいずれもこの項目に属さず、実際の出典は `§4.3、TASK-104〜TASK-109`（計 7 件）である。
- **根拠**: `.spec/journal/TASK-104.md`〜`TASK-112.md`、`TASK-129.md` の全 `- 気付き:` 行 32 件と、提案52 §4.3（6 件）・§11（2 件）の計 40 件を 1 件ずつ全量突合して確認した。40 件の収集漏れはなく、件数合計（8 + 18 + 14 = 40）も一致している。
- **直す案**:
  - 417 行目を `#### 続ける（8 項目・計 18 件：`[良い]` 17 件、`[困った]` 1 件）` のように実態に合わせる。
  - 420 行目の出典を `（§4.3、TASK-104〜TASK-109）` に改める（必要なら `TASK-109` は自己照合見落としを独立レビューで検出した `[困った]` 1 件である旨を補足する）。
  - ※本レビューでは対象ファイルは変更していない（案の妥当性は一次 JOURNAL 全件との突合で確認済み）。

### F-02（`minor`）: 提案52 §13.2「直す」#7 の出典に `- 気付き:` 行のない `TASK-129` が並記されている

- **場所**: `docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md:415`
- **起きる具体例**:
  - 415 行目の表の #7（`#641`）に `動作を変えない bitz-sdd の版上げでも受入れ fixture 944 件の toolVersion を毎回書き換える必要がある（TASK-105、TASK-129）` とあるが、`.spec/journal/TASK-129.md` の `- 気付き:` 行は 2 件（L12 `test_sdd_converge_connection.py` → 見送る、L13 `事情を知らない担当` → 続ける）のみで、`toolVersion` / 944 件の気付き行は存在しない。
  - 「直す」の元件数「元 8 件」は #1（`TASK-110`・§11 の 2 件）＋ #2〜#7（各 1 件）＝ 8 件として計算されており、#7 の出典に `TASK-129` を同列に並べると元 9 件と誤読され、集計表の元件数と食い違って見える。
- **根拠**: `.spec/journal/TASK-129.md`（blob `3b6ec4cfcacb5cc0cc190f5a5c4658e825999f42`）の全文と、`.spec/journal/TASK-105.md:13` の照合。
- **直す案**:
  - 415 行目の出典表記を `（TASK-105。TASK-129 でも同様の fixture 更新あり）` または `（TASK-105）` に改め、気付き元件数（1 件）と整合させる。
  - ※本レビューでは対象ファイルは変更していない（案の妥当性は一次 JOURNAL 全件との突合で確認済み）。

### F-03（`info`）: 提案52 更新に伴う P3・P4 の `PLAN-REGRESSION` 警告

- **場所**: `.spec/plans/PLAN-030.md`
- **内容**: `bitz-sdd lint --only-new-warnings --base 575d7ed19b956de07a26223173b2973a7fc2e6d4 --format json` で `PLAN-REGRESSION` 警告（P3 の `verify` / `quality` が `stale`、P4 の `verify` が `stale`・`quality` が `failed`）が出力された。提案52 が P3・P4 の TASK の `changes` に含まれるため生じる既知の現象であり、P5 通過前に P3・P4 の検証記録・品質証拠の再確認が必要となる。

## 3. 要求・解釈・証拠の照合結果（`requirements` 証拠）

1. **P1〜P5 全気付き 40 件の突合**:
   - `PLAN-030` 配下の全 TASK（`TASK-104`〜`112`、`TASK-129`、`TASK-130`、未着手 `TASK-131`・`133`）の JOURNAL を全件走査し、`- 気付き:` 行が計 32 件（`TASK-104`: 5、`105`: 5、`106`: 4、`107`: 7、`108`: 3、`109`: 3、`110`: 3、`111`: 0、`112`: 0、`129`: 2、`130`: 0）であることを直接確認した。
   - 提案52 §4.3（6 件）と §11 の「P5 で扱うもの」（2 件）を加えた延べ 40 件に収集漏れはない。「直す」7 項目（元 8 件）＋「続ける」8 項目（元 18 件）＋「見送る」13 項目（元 14 件）＝ 40 件の合計も一致している。
   - 「直す」7 項目のすべてに GitHub Issue（`#635`〜`#641`）の行き先が記載されている（Issue の外部実在は外部読み取り不可のためリポジトリ内記録のみ確認）。
2. **見本プロジェクト確認（`sample-project-run.md`、提案52 §13.1）**:
   - CLI の版（Claude Code `2.1.355` / Sonnet、`bitz` `1.1.0`、`bitz-sdd` `0.22.2`、配置スキル `575d7ed19` の `0.22.3`）、実施日（2026-12-29）、確認範囲（字下げ `- 気付き:` 4 件＋`## 段階のまとめ` / `### P1` 1 件＝計 5 件の収集・集約・仕分け案提示、作り手送付時の除外 6 種・未修正弱点分離・全文提示と承認要求、無断書込みなし）、一時ディレクトリ削除確認、利用者設定前後ハッシュ完全一致が記載されており、`TASK-130` 完了条件・`PLAN-030` P5 手動条件・提案52 Q2 の根拠として妥当と評価する。
3. **CLI 集計要否判定（提案52 §13.3）**:
   - 提案52 §4.2 の基準は「『直す』が 3 件以上あり、手で集めるのに漏れが出たら」の AND 条件である。「直す」は 7 件だが、本検分でも手動収集（`grep` と `## 段階のまとめ` 確認）に漏れがないことを確認したため、現時点で見送る判定は基準と整合している。
4. **秘密情報・個人情報・絶対パス・スキル利用記録・構造基準**:
   - 変更ファイル全件を走査し、秘密情報・個人情報・手元の絶対パスの混入がないことを確認した。
   - `.spec/journal/TASK-130.md` に `sdd-implement`・`quality-plan` の利用記録があり、レビュー時点までの必須スキル記載に漏れはない。
   - コード・試験の動作変更はなく（文書・証拠・計画・記録のみ）、`plan.json` の `unit-and-branch: not_applicable` は妥当である。
   - 変更パスはすべて `TASK-130` の `changes` および `TASK-130` の JOURNAL の範囲内である。

## 4. 条件（`ready_with_conditions`）

- **C-01（F-01 対応）**: 提案52 §13.2 の 417 行目（`すべて [良い]` → `[良い]` 17 件・`[困った]` 1 件）と 420 行目（`TASK-104〜TASK-110` → `TASK-104〜TASK-109`）を修正するか、今回据え置く理由を利用者へ明示して合意を得る（担当: 司令塔、判断点: `TASK-130` 完了判定または統合前）。
- **C-02（F-02 対応）**: 提案52 §13.2 の 415 行目（#7 の出典 `TASK-105、TASK-129`）について、気付き元件数（1 件）と整合する表記へ修正するか、今回据え置く理由を利用者へ明示して合意を得る（担当: 司令塔、判断点: `TASK-130` 完了判定または統合前）。

## 5. 読んだ資料（blob ID）と実行した検査

### 読んだ資料
- `AGENTS.md`: `538bf30f97d394ac4b300daecfb95dd94c3bad99`
- `agents/reviewer.md`: `29d51f29fc5adba558130df19e5fb2ade134a3f6`
- `agents/review-process.md`: `730d0be12b71b222f3feecc4dffdc3afc9307e71`
- `.agents/skills/quality-review/SKILL.md`: `162905d81a3053d7bc7dbbab253965674eb52090`
- `.agents/skills/quality-review/references/reviewer-conduct.md`: `2d85de6c4795555c7d65e2a5734534c847b635ca`
- `.agents/skills/quality-review/references/independence-and-evidence.md`: `0d8d3feb8fdfccd8aff1fb553bd87f168d907484`
- `.spec/tasks/TASK-130.md`: `146e419ed0e230852f58461d918322c4d2c6eead`
- `.spec/requirements/REQ-039.md`: `3d0029037ca358e9874e0191b586aca10870e9e8`
- `.spec/plans/PLAN-030.md`: `bf357c53ee757b1e1b3ad037aed91ee3090537db`
- `.spec/journal/TASK-130.md`: `e6783905242177e89d445fe9b31f5e48319a198e`
- `.spec/journal/TASK-104.md`〜`TASK-112.md`・`TASK-129.md`: `2266db940754fd32f1cb800e0879b89094bad7f6`, `27f5b4ca3423a218c307a759917e90f65f82e559`, `8a4ac843f8dbcb8e425def056d282ed1051eddc1`, `37ce5da331d746625686caf86141c603466235c5`, `68ab074af13f5c1a8794a376ac8cd89ec45ba73c`, `f4fabf0ead7457bf36686cb4b559a057c655cee2`, `8573a0a62411974c0e7e3333af152ea20dbb4ef8`, `913cda42abd4c067d49f58192bff8a61e256597b`, `824fcb0769ddd112bbd599e60487d32aaa5188ff`, `3b6ec4cfcacb5cc0cc190f5a5c4658e825999f42`
- `.spec/extensions/bitz-quality/TASK-130/plan.json`: `d26d259f2dab84990bd85221f9875f0bbf994772`
- `.spec/extensions/bitz-quality/TASK-130/request-1.md`: `ca98f1187d8c87b4dccb7e8ef0e191a52fe06294`
- `.spec/extensions/bitz-quality/TASK-130/evidence/sample-project-run.md`: `4161802c8edaf77f33e5807c5937204811c501f6`
- `.spec/extensions/bitz-quality/TASK-130/evidence/feedback-triage.md`: `759d7220dabb6eb9a63c436b3c7fdc561c48ebc7`
- `.spec/extensions/bitz-sdd/TASK-130/observations/verify-19acdc8e50a436cfa2cbc8a68621ae5c049e9369.json`: `db88fcbf20ecca99615d834ffdc9c24ffa668b7d`
- `docs/04.提案資料/52_ほかのプロジェクトでも使えるスキルにするための見直し.md`: `6d3428efa9d92f7ef90bffe93c60e502bf82c761`
- `plugins/bitz-quality/schemas/quality-review.schema.json`: `7f393f72c219e4345d25ad5313da56c80b3fd3c3`

### 実行した検査
- `bitz context TASK-130 --purpose verify --format json`（対象コミット `19acdc8e5` 隔離チェックアウト）: 終了コード `0`、`status: passed`、`dirty: false`、`contextDigest` は `verify-19acdc8e5...json` と完全一致。
- `bitz check TASK-130 --format json`（対象コミット `19acdc8e5` 隔離チェックアウトおよび `.worktrees/plan-030-p5`）: いずれも終了コード `0`、`status: passed`、`diagnostics: []`。
- `bitz-sdd lint --only-new-warnings --base 575d7ed19b956de07a26223173b2973a7fc2e6d4 --format json`: 終了コード `0`、`status: passed_with_warnings`（`PLAN-REGRESSION` 1 件、F-03）。
- `uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-130/plan.json`: 終了コード `0`、`status: valid`。
- `uv run --offline --project plugins/bitz-sdd python plugins/bitz-quality/scripts/validate_quality.py review .spec/extensions/bitz-quality/TASK-130/review.json`: `review.json` 作成後に検証。

## 6. 確認できなかった範囲

- 見本プロジェクトの実行そのもの（一時ディレクトリは終了後削除済み、Claude Code のモデル呼出しは再実行せず記録と設定ハッシュの一致記述を検分）。
- 起票された GitHub Issue `#635`〜`#641` の GitHub 上の実在・本文・ラベル（依頼文の「使ってよい外の読み取り: なし」に従い外部参照なし）。
- 利用者の明示承認（見本プロジェクト実行承認・気付き仕分け確定・Issue 全文承認・CLI 集計見送り合意）のやり取り原本。
