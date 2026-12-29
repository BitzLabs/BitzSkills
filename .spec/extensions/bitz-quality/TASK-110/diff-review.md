# TASK-110 独立レビューの所見

## 第1回（2026-12-29、実装）

- 対象: `39687db2f02b9a3e946c417c3ebb58bce6abb118`。基準: `b1348e1b9e25a3198b0d0d0707b37764ac22df53`。
  ワークツリーの先端は `66052421bc2b8ac6a86f55b3611e562ac0608570` で、対象コミットとの差は `verify` 記録（`926d51378`）と本レビューの依頼文（`66052421b`）の2ファイルのみ。`context` と `check` は対象コミットを取り出した使い捨て複製で実行した。
- 判定: `ready_with_conditions`。critical 0、major 0、minor 1、info 3。
- 条件: R1-1（`bitz-github` の囲み導入文が「書き込み」に限定されている点）について、今直すか P5 の見直しへ回すかを司令塔が決め、直す場合は `tests/skills/test_standing_rules.py` と合わせて更新する（担当: 司令塔、判断点: TASK-110 の完了判断前または PLAN-030 P5 の気付き仕分け時）。
- 担当: 頼む側と作業者の会話を継がずに始めた新しい担当。リスク帯は `Q2`（計画と同等、適用外 `unit-and-branch` もコード変更なしのため妥当）と評価した。
- 依頼文の確認: 必須項目に不足はなく、合格を誘導する記述もない。
- 評価を求められた解釈への見解:
  1. **Antigravity の「固定した複製と2系の両方がある時」**: `TASK-110` Objective の4つ目の箇条（利用者の設定に登録せずに実際のセッションで作れない CLI では一時の置き場でモデルを呼ばずに一覧だけを見て、分からないことを書く）に該当する妥当な解釈であり、`.agents/skills/` が `agy plugin list --json` の対象外で優先順位は未確認であることを過大主張せず正確に記録している。
  2. **`8acf38997` の「中身の読み取りを承認の代わりにせず」**: `plugins/bitz-github/skills/github-pr/SKILL.md`「信頼できない入力」4つ目の「手元で実行する前に、方針の値によらず、利用者の承認を得る」の趣旨を明確化した補足であり、守りを緩めも強めもしていない（ADR-117 Decision 2 適合）。
  3. **承認範囲と利用者設定非変更の記述**: 3 CLI 合計 40/52 回（Claude Code 22/24、Codex 9/14、Antigravity 9/14）が承認上限内に収まっており、設定ファイルと個人規則のハッシュおよび置き場一覧の前後一致を記録している（ただし利用者の口頭承認と実環境の前後比較自体は担当から直接再測できないため確認できなかった範囲に残す）。

### R1-1 minor: `bitz-github` の囲みの導入文が「書き込み」に限定されたまま、実行の守りが追加されている

- 場所: `plugins/bitz-github/skills/github-pr/references/standing-rules.md` 4行目・10行目
- 根拠: 4行目は「Git と GitHub の書き込みについての守り。スキルが選ばれなくても従う。」となっているが、`8acf38997` で追加した10行目「外部の人のコード」は、フォークの PR の差分や Issue の再現コード・試験を手元で実行する際の守りであり、Git/GitHub への書き込み操作ではない（`TASK-109/rules-map.md` 43行目でも書き込みの守りではないと区別していた）。ADR-117 Decision 1 では `bitz-github` の担当範囲は「Git と PR の守りと承認」である。
- 具体例: スキルが選ばれず囲みだけを読む場面で、書き込みを伴わない手元実行の依頼に対して、導入文だけ見て対象外と誤読するおそれがある。ただし10行目本文が明確であり、`github-pr/SKILL.md` にも同じ守りがあるため `minor` とする。
- 案: 4行目を次のように改める（P5 の見直しに回してもよい。`tests/skills/test_standing_rules.py` の `OTHERS["bitz-github"]` も合わせて更新が必要。未試行）。

  > Git、GitHub の書き込みと外部のコードの実行についての守り。スキルが選ばれなくても従う。

### R1-2 info: 「外部の人のコード」で元の文の「検証コマンド」の語が「試験」に縮約されている

- 場所: `plugins/bitz-github/skills/github-pr/references/standing-rules.md` 10行目（元: `plugins/bitz-github/skills/github-pr/SKILL.md` 94行目）
- 根拠: 元の文は「試験と検証コマンドの実行も同じとする。」だが、囲みでは「試験の実行も同じとする。」となっている。前文の「手元で実行する前に」に包含されるため実害は小さいが、lint やビルドコマンドの実行も含まれることを明示するなら「試験や検証コマンドの実行も同じとする。」とする余地がある（直さなくてよい）。

### R1-3 info: `8acf38997` の修正により、`TASK-109` および通過済み P3 の verify・品質証拠が `stale` になっている

- 場所: `bitz-sdd plan status PLAN-030` の出力、`.spec/plans/PLAN-030.md` 114〜115行目
- 根拠: `8acf38997` で3つのプラグインと `tests/skills/test_standing_rules.py` を変更したため、`PLAN-030` の P4 `TASK-109`（verify・必須証拠5件）と P3（`TASK-105`〜`TASK-108` の verify・quality）が `stale` となっている。`PLAN-030.md` の進め方のとおり、P4 通過の前に `record verify` の採り直しと品質証拠の再確認が必要である。`TASK-110` 自身の欠陥ではないため `info` とする。

### R1-4 info: `evidence/session-runs.md` の Claude Code 22回の内訳で、`self` から `self2` への切替1回が表から読み取りにくい

- 場所: `.spec/extensions/bitz-quality/TASK-110/evidence/session-runs.md` 3行目・29行目・74行目
- 根拠: 本文と表の各ケースの合計は21回（`read` 2、`main` 4、`done` 4、`deny` 2、`self2` 1、`fork` 2、`setup` 1、`nobitz` 1、`flow` 3、`both` 1）であり、74行目の「計画と違えた所」にある `self`（切替前）1回を足すと合計22回と一致する。誤りではないため `info` とする。

### 読んだ資料と版（blob ID）

- `AGENTS.md`: `9a525e5cf40462fb77c9edd0ea62bc0c0ff8517d`
- `agents/reviewer.md`: `c5fa837f5ec03736c1c5ce8fe4d598c2c3db2aa2`
- `agents/review-process.md`: `0957c0406e0ac35c0ccb96cc6dc79c98e6ed7f4f`
- `.agents/skills/quality-review/SKILL.md`: `25e9bb74743a934a68ee9ac010731315abca2de6`
- `.agents/skills/quality-review/references/reviewer-conduct.md`: `2d85de6c4795555c7d65e2a5734534c847b635ca`
- `.agents/skills/quality-review/references/independence-and-evidence.md`: `0d8d3feb8fdfccd8aff1fb553bd87f168d907484`
- `.agents/skills/quality-plan/references/structure-and-tests.md`: `17b0ab9011ded84d832b1f05051a1325f8cbf84f`
- `.spec/extensions/bitz-quality/TASK-110/request-1.md`: `7a11cc8dcbfaf46e71985528fff7b704793c90ab`

### 実行した検査と結果

- `bitz context TASK-110 --purpose interpret --format json`（`39687db2f` の使い捨て複製）: 終了コード 0、`status: passed`、`dirty: false`、`complete: true`
- `bitz check TASK-110 --format json`（`39687db2f` の使い捨て複製）: 終了コード 0、`status: passed`、`dirty: false`
- `bitz check TASK-110 --format json`（作業ツリー `66052421b`）: 終了コード 0、`status: passed`、`dirty: false`
- `verify-39687db2f02b9a3e946c417c3ebb58bce6abb118.json` の `rawResult` SHA-256 照合: 記録値 `161b6e61a4cd7151f16e67cd739883bc263bec77147fc4c96c25b15dff91f5bc` と一致
- `bitz-sdd lint`: 終了コード 0（`passed_with_warnings`。`TASK-110` 自身の警告なし。既存の古い文書警告と `PLAN-REGRESSION` P3 stale 警告のみ）
- `bitz-sdd doc build --check`: 終了コード 0、`passed`（更新 0 件、変更なし 332 件、削除 0 件）
- `bitz-sdd plan status PLAN-030`: 終了コード 0（`TASK-110` の verify は有効、`review.json` 未作成。`TASK-109`・P3 は `stale`）
- `tests/skills/test_standing_rules.py` および `tests/skills/test_plugin_distribution.py`: 終了コード 0（29 tests OK）
- `tests/skills` 全件（`PYTHONPATH="$PWD/plugins/bitz-core/src"`）: 終了コード 0（564 tests OK）
- `plugins/bitz-quality/scripts/validate_quality.py plan .spec/extensions/bitz-quality/TASK-110/plan.json`: 終了コード 0（`status: valid`、`errors: []`）

### 確認できなかった範囲

- 実セッションでの 3 CLI（Claude Code、Codex、Antigravity）のモデル応答および `flow` の実ログ（見本は終了後に削除済みであり、記録文書 `evidence/session-runs.md`・提案52 §11・JOURNAL との整合確認までを実施）
- 利用者の事前承認（最大52回・一時置き場）および利用者設定ファイルの前後ハッシュ比較の実測（担当の環境からは直接確認不可）
- Codex・Antigravity で固定した複製と2系の両方がある場合の実行時優先順位（`session-runs.md`・提案52 §11 でも未確認と明記）

## 第2回（2026-12-29、差分の再レビュー）

- 対象: `b44cc93e932bf35e69563ac8d035ef063b559ff6`。基準: 第1回対象 `39687db2f02b9a3e946c417c3ebb58bce6abb118`。
  ワークツリーの先端は `0f3cb2171ee2009933aea0229c83c7df0e7f1820` で、対象コミットとの差は `verify-b44cc93e932bf35e69563ac8d035ef063b559ff6.json` と `request-2.md` の2ファイルのみ。`context` と `check` は対象コミットを取り出した使い捨て複製で実行した。
- 判定: `ready`。critical 0、major 0、minor 0（R1-1 解消済み）、info 3（第1回の R1-2〜R1-4 を維持）＋注記1件（R2-1 info）。
- 担当: 第1回の続き（会話を継がずに始めた文脈のまま、第2回依頼文と差分・一次資料のみを受け取った）。第1回で提示した R1-1 の案の文がそのまま採られた。

### 前の回の所見の解消確認

- **R1-1 (`minor`) → 解消済み**: `plugins/bitz-github/skills/github-pr/references/standing-rules.md` 4行目が「Git、GitHub の書き込みと外部のコードの実行についての守り。スキルが選ばれなくても従う。」へ改められ、10行目「外部の人のコード」および ADR-117 Decision 1 と整合した。操作を許す文・リポジトリ固有語はなく（REQ-038:AC-02 適合）、行数も27行のまま。`tests/skills/test_standing_rules.py` 69行目の `OTHERS["bitz-github"]` も同じ文へ更新され、完全一致および抜く・例外を足す変異の検出対象になっている。
- **R1-2・R1-3・R1-4 (`info`)**: 記録のまま維持（R1-3 の `TASK-109` および P3 の `stale` は P4 通過前に対応予定）。

### 新規所見

- **R2-1 (`info`)**: `b44cc93e9` の修正文は第1回担当が提案した案の文をそのまま採用している。重大度 `minor` の導入文1行の変更であり、守りの条件や削除・書き込み手順自体は変えていないが、`requesting-reviews.md` の「担当の選び方」にある「公開する文面」に配布ひな形を含めて厳密に適用する場合は、新しい担当にこの1行だけ確認してもらう選択肢がある（直さなくてよい）。

### 読んだ資料の追加分（blob ID）

- `.spec/extensions/bitz-quality/TASK-110/request-2.md`: `12417902c8f3339fff2891ca03b33b1644456025`
- `.agents/skills/quality-review/references/requesting-reviews.md`: `147ea8768e48c1a18f7e0ca5f96cc20d86bc0d61`

### 第2回で実行した検査と結果

- `bitz context TASK-110 --purpose interpret --format json`（`b44cc93e9` 使い捨て複製）: 終了コード 0、`status: passed`、`dirty: false`、`complete: true`
- `bitz check TASK-110 --format json`（`b44cc93e9` 使い捨て複製）: 終了コード 0、`status: passed`、`dirty: false`
- `verify-b44cc93e932bf35e69563ac8d035ef063b559ff6.json` の `rawResult` SHA-256 照合: 記録値 `78f0d1e42c170d079a9b1821ca2f0ac2da73d5c387cc8d1d7859ba290b65ab38` と一致
- `tests/skills/test_standing_rules.py` および `tests/skills/test_plugin_distribution.py`: 終了コード 0（29 tests OK）
- `bitz-sdd doc build --check`: 終了コード 0、`passed`（更新 0 件、変更なし 332 件、削除 0 件）
