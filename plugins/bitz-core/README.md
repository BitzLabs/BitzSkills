# bitz-core

公開版 1.0.1 の CLI（`bitz`）は `context`、`check`、`verify`、`doctor` を提供する。公開準備中の Core 1.1.0 では、単一ワークスペースに仕様文書を書く4操作と、検証の事前表示・絞り込み実行、文書索引を追加する。

- source tree: `src/bitz/`（配布物名・import package名・CLI実行体名はすべて `bitz`）
- runtime依存: `ruamel.yaml==0.19.1`（YAML 1.2部分集合を安全に解析するためのexact pin）
- 実行: `uv run --project . bitz <operation> [...]`
- ライセンス: MIT（[`LICENSE`](LICENSE)）
- 試験: `tests/bitz-core/`（このディレクトリの外。ADR-049）
- 変更の記録: [`CHANGELOG.md`](CHANGELOG.md)

## 導入

Core はPyPIへ登録せず、GitHubのタグとReleaseで配布する（ADR-090）。PyPIの`bitz`は別のプロジェクトなので、
`pip install bitz`や`uv tool install bitz`を実行しない。

```text
uv tool install https://github.com/BitzLabs/BitzSkills/releases/download/v1.0.1/bitz-1.0.1-py3-none-any.whl
uv tool install "git+https://github.com/BitzLabs/BitzSkills@v1.0.1#subdirectory=plugins/bitz-core"
bitz --version
```

## Core 1.1 開発版で仕様文書を書く

以下は開発版のソースから実行する例。公開版 1.0.1 では利用できない。
`--project` にこの `plugins/bitz-core` の絶対パスを指定し、仕様文書を置きたい空のディレクトリで実行する。

```sh
core=/path/to/BitzSkills/plugins/bitz-core
uv run --project "$core" bitz init --language ja
uv run --project "$core" bitz new task --title "保存結果を確認する"
uv run --project "$core" bitz edit TASK-001 --add-changes tests/save.py --dry-run
uv run --project "$core" bitz edit TASK-001 --add-changes tests/save.py
uv run --project "$core" bitz status TASK-001 done --dry-run
```

- `init` は `.spec/bitz.yaml` を作る。既存の設定を上書きしない。
- `new` は `req`・`tech`・`adr`・`task` のいずれかを作る。新規 REQ は各節にある「未記入」を置き換え、規範文を記述してから承認する。
- `edit` はフロントマターの関係や対応情報を変更する。題と H1 を変えるときは両方を手で更新する。
- `status` は承認や完了を人が判断した後に実行する。例の最終行は下見なので、TASK は `open` のまま残る。

下見では差分だけを確認できる。実行時に再検査するため、並行して変更があれば採番や結果は変わり得る。
外部エディターとの同時更新は避ける。`--format json` の `diff` は対象文書の全文を含むため、ログの共有範囲に注意する。
終了コードは成功0、検査違反1、前提不足2、入出力障害3、引数不正4。障害時は確定済みのパスを確認してから再試行する。

## 開発版 1.1 でテストの範囲を確認する

`bitz verify --dry-run` で引数列・作業ディレクトリ・タイムアウトを確認できる。テストは起動しない。
`bitz verify --command unit` は `unit` だけを実行する。複数の名前を選ぶには `--command` を繰り返す。
両方を指定すると、選んだ割当てと除外した割当てを起動前に確認できる。

これらの補助操作は正常に完了しても **終了5** となり、`--report` と併用できない。
最終判定や検証記録には、同じ対象に対して追加指定を外した `bitz verify` を使う。
詳細は [補助操作の仕様](../../docs/03.詳細設計/03_操作仕様/06_verifyの補助操作.md) を参照する。

## 開発版 1.1 で文書索引を取得する

`bitz index` は現在のワークスペースの全仕様文書を状態にかかわらず JSON で返す。
複合構成では `bitz index --workspace api` で登録済みの `api` を選び、
`bitz index --all-workspaces` でルートとメンバーをまとめて取得できる。
各文書には規範文の原文、関係、テスト対応、`x-` 項目が含まれる。公開や保存の前に内容を確認する。

正常な0件は `documents: []`、一覧を確定できないときは `documents: null` になる。
終了コード・操作名・版・状態と対象範囲を確認する。テストや文書生成は実行しない。
詳細は [文書索引仕様](../../docs/03.詳細設計/03_操作仕様/07_index.md) を参照する。

`.spec/notes/`・`.spec/extensions/`・`.spec/glossary/` は実ディレクトリの場合のみ予約される。
Core は内部を仕様文書として探索しない。これらの変更も TASK の `changes` に含める。

## リリースの手順（保守者向け）

1. 版の値が、`pyproject.toml`の`version`、`src/bitz/__init__.py`の`__version__`、`src/bitz/doctor.py`の`CORE_VERSION`、
   `plugin.json`の`version`、`uv.lock`の`bitz`、`CHANGELOG.md`の見出しで一致していることを確かめる。`CHANGELOG.md`の日付はタグを付ける日にする。
   `doctor` の期待値と `--version` のメジャー・マイナーの一致を確認し、期待値の変更後は Gate A と Gate B を採り直す。
2. `main`の確定したコミットで、Gate Cの2環境の証拠を採り直して集約し、`gateC: "Passed"`を得る（ADR-090の5番目の項目）。
   下限の環境は`.github/workflows/gate-c-minimum.yml`を対象のコミットで手動で起動し、基準の環境は基準の機械で
   `uv run tests/bitz-core/certify_gate_c.py run --role reference ...`を実行し、`certify_gate_c.py collect`で集約する
   （[提案12 §9.1](../../docs/04.提案資料/12_Core-1.0実装計画.md#91-gate-c-core-10のリリース受入)）。結果は
   [Gate C認定記録](../../tests/bitz-core/Gate-C認定記録.md)に書く。
   Core 1.1.0 では各環境の `cliSuites` の `write`、`verify_aux`、`index` について終了0、全件合格と
   対象コミットの試験定義との件数の一致を確認する（[ADR-105](../../docs/02.設計書/10_決定記録/ADR-105_Core-1.1の採用範囲と公開前の受入条件を定める.md)）。
   最終集約前に `uv run fixtures/core/validate_scale.py` と
   `uv run fixtures/core/run_conformance.py --core plugins/bitz-core --step 5 --suite scale` で実寸上限を確認する。
3. そのコミットに注釈付きのタグ`v<major>.<minor>.<patch>`を付けて、`git push origin v<major>.<minor>.<patch>`で送る。
   タグのpushは、`AGENTS.md`で許可したpushの形に入らないので、利用者の確認を得てから行う。
4. タグのクリーンなチェックアウトで`uv build --project plugins/bitz-core --out-dir <出力先>`を実行し、wheelとsdistを作る。
5. 出力先で`sha256sum bitz-*.whl bitz-*.tar.gz > SHA256SUMS`を作る。`gh release create v<major>.<minor>.<patch> <3つのファイル>`で、
   `CHANGELOG.md`の該当する版の記述を本文にしてReleaseを作る。
6. Releaseのwheelを隔離した環境へ導入し、`bitz --version`を確かめる。最小の設定（`schemaVersion`、`language`、`earsAi`）を置いたGitのリポジトリで、
   `bitz doctor`が`passed`になることを確かめる。

詳細な規範は `docs/03.詳細設計/` を正とする。

## 日本語Coreスキル

[`skills/bitz-core/SKILL.md`](skills/bitz-core/SKILL.md)は、4操作の選択、入力の確認、
安全な実行、公開結果の説明を担当する。操作・結果・安全の参照を必要な場面で読む。
スキルはプラグインの`skills/`から発見する。CLI実行体の導入は別途必要であり、
スキルの読込みだけでPython環境や依存をインストールしない。

対応範囲はCore 1.0、公開API 1.x、Linux／macOS、CPython 3.12以上。
仕様の構文、診断、合否はCoreの公開契約を正とし、スキルは内部Python APIに依存しない。
`verify`が起動するテストの副作用は実行前に確認する。
結果のJSON表示は保存を意味せず、保存を依頼された`check`・`verify`だけに`--report`を指定する。

本実装はPhase 1の検証対象である。Skill Gate 0〜3の独立認定とリリース認定は別に行う。
公開試作の結果やCoreのGate A〜Cを、スキルの認定へ読み替えない。
