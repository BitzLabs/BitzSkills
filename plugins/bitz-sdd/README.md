# bitz-sdd 0.7.0

BitzSkills 2系の仕様計画と実装を支援する日本語スキルの試作版。1系とは別の実装である。
計画の入口は `skills/sdd-plan/SKILL.md`、実装の入口は `skills/sdd-implement/SKILL.md`、
収束の入口は `skills/sdd-converge/SKILL.md`。3工程全体のモデル行動とSkill Gateは未認定。

機能、バグ修正、保守、スパイクの相談を既存仕様に結び付く計画へ整理する。
計画だけの依頼は会話への提案、文書作成も依頼された場合は必要な草案の保存までを担当する。
要求の承認、コード実装、テスト実行、外部公開は計画と区別する。

実装は承認済みの起点から、完全なcontext、実装前check、書込み直前のdigest再照合を経て進める。
変更後のcheckと安全なverifyの実結果を人手レビューへ渡す。人手レビュー未実施は不足として残し、
Core通過をTASK完了や出荷許可に置き換えない。

収束は規範文と確定差分・実assert・Core一次結果・品質計画の必須証拠・レビューを照合する。
過去の前checkや書込み直前のdigest照合を、現在の成功から後付けせず、未実施の人手確認を残す。
Q2／Q3の独立品質検分と、SDDの人手レビュー・TASK状態変更・Git記録は個別に確認する。
収束担当は独立品質レビューを自己認定しない。

bitz-core 1.0.0の公開CLI、Linux / macOS、CPython 3.12以上が必要である。
Core実行体は別途導入する。スキルの正本はリポジトリのSDDフロー、SPECモデル、EARS-AI、ADR-060。本文と参照はそれらの利用手順である。

## SDDの拡張のCLI `bitz-sdd`

0.4.0から、SDDの拡張（NOTE、MS、PLAN、JOURNAL、spike）の検査を行うCLI `bitz-sdd` を同梱する（ADR-091）。
第1段（0.4.0）は、検討・調査の記録（NOTE、`.spec/notes/`）の検査と、ADRの承認の前の確認、ADRとTASKの大きさの目安、放置したNOTEの報告である。
第2段（0.5.0）で、TASKごとの経過の記録（JOURNAL、`.spec/journal/<TASK-ID>.md`）の検査と、使い捨ての検証（spike、`sandbox/<名前>/`）の検査、放置したTASKの報告を加えた。
第3段（0.6.0）で、マイルストーン（MS）と計画（PLAN、`.spec/plans/`）の静的な検査、TASKのリスクの帯（`x-risk`、`riskFloors`）の検査、期日を過ぎたMSの報告を加えた。
第4段（0.7.0）で、PLANの通過の条件の評価（`plan status`、`plan next`）と、通過の後の回帰と検査の変更の警告を加えた。verifyと品質の記録（`bitz-quality`）は読むだけで、書くコマンドは後の段で加える。
CLIはCoreの公開のCLIとJSONの結果だけを使い（`bitz doctor`と`bitz check --full`）、Coreの内部APIに依存しない。
Coreの仕様文書を書き換えず、Coreの結果を変えない。

```text
bitz-sdd lint [--workspace <パス>] [--base <リビジョン>] [--format json|text]
bitz-sdd report --stale [--workspace <パス>] [--note-days <日数>] [--task-days <日数>] [--now] [--format json|text]
bitz-sdd report --overdue [--workspace <パス>] [--now] [--format json|text]
bitz-sdd plan status <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
bitz-sdd plan next <PLAN-ID> [--workspace <パス>] [--base <リビジョン>] [--format json|text]
```

- 規範は [`spec/`](spec/README.md)、機械が読む形は `schemas/` のJSON Schemaを正本とする。
- 必要なCoreのAPIの範囲は [`core-compatibility.json`](core-compatibility.json) の `coreApi` に書く。
- Core 1.0は `.spec/notes/` と `.spec/extensions/` を未知のエントリとして警告する。TASKの作業でNOTEを変えるときは、
  TASKの `changes` にそのファイルを入れる（Core 1.1で予約する候補。提案35 §8）。
- `plan status` は、段階を通過できない理由を見つける道具で、通過の判断は人が行う。CIで使うときは、履歴と内容を全部取り（浅いクローンと部分クローンでは判定できない）、
  `--base` に統合先とのmerge baseを渡す。確かめないことは、規範の[既知の制限](spec/README.md)に書く。
- 拡張の版はCoreと別に管理し、タグは `bitz-sdd-v<版>` とする。ライセンスはMIT（`LICENSE`）。
- 試験: 単体試験は `uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'`、
  受入れの fixture は `uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/run_fixtures.py --jobs 6`（形の監査は同じく `validate_fixtures.py`）。
- 0.4.0〜0.7.0はCLIを足した版である。3つのスキルの本文の版は、各 `SKILL.md` の `metadata.version` で管理する。`evals/skills/sdd/batches/` の測定条件は0.3.0で測った記録で、
  候補の版がplugin.jsonと一致しないので、0.4.0以降の下では起動しない（`evals/skills/sdd/batch.py`）。スキルを測り直すときは、新しい測定条件を今の版で作る。

配布例のローカル検査:

```text
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=plugins/bitz-core/src:<ruamel.yaml-0.19.1のパス> \
  python3 tests/skills/test_sdd_plan_examples.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=plugins/bitz-core/src:<ruamel.yaml-0.19.1のパス> \
  python3 tests/skills/test_sdd_implement_connection.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=plugins/bitz-core/src:<ruamel.yaml-0.19.1のパス> \
  python3 tests/skills/test_sdd_converge_connection.py
```

計画の検査は公開CLIで構文・状態・境界を確認する。接続の検査は合成workspace内のPythonテストも実行し、
静的検査と実テスト、contextと差分、不足する人手レビューを区別する。
モデル行動や製品要求の実証・認定とは別の検査である。
