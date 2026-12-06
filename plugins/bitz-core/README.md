# bitz-core

Bitz Core 1.0 のCLI実装（`bitz` コマンド）。`context` / `check` / `verify` / `doctor` の4操作を提供する。

- source tree: `src/bitz/`（配布物名・import package名・CLI実行体名はすべて `bitz`）
- runtime依存: `ruamel.yaml==0.19.1`（YAML 1.2部分集合を安全に解析するためのexact pin）
- 実行: `uv run --project . bitz <operation> [...]`
- ライセンス: MIT（[`LICENSE`](LICENSE)）
- 試験: `tests/bitz-core/`（このディレクトリの外。ADR-049）
- 変更の記録: [`CHANGELOG.md`](CHANGELOG.md)

## 導入

Core 1.0はPyPIへ登録せず、GitHubのタグとReleaseで配布する（ADR-090）。PyPIの`bitz`は別のプロジェクトなので、
`pip install bitz`や`uv tool install bitz`を実行しない。

```text
uv tool install https://github.com/BitzLabs/BitzSkills/releases/download/v1.0.0/bitz-1.0.0-py3-none-any.whl
uv tool install "git+https://github.com/BitzLabs/BitzSkills@v1.0.0#subdirectory=plugins/bitz-core"
bitz --version
```

## リリースの手順（保守者向け）

1. 版の値が、`pyproject.toml`の`version`、`src/bitz/__init__.py`の`__version__`、`src/bitz/doctor.py`の`CORE_VERSION`、
   `plugin.json`の`version`、`CHANGELOG.md`の見出しで一致していることを確かめる。`CHANGELOG.md`の日付はタグを付ける日にする。
2. `main`の確定したコミットで、Gate Cの2環境の証拠を採り直して集約し、`gateC: "Passed"`を得る（ADR-090の5番目の項目）。
   下限の環境は`.github/workflows/gate-c-minimum.yml`を対象のコミットで手動で起動し、基準の環境は基準の機械で
   `uv run tests/bitz-core/certify_gate_c.py run --role reference ...`を実行し、`certify_gate_c.py collect`で集約する
   （[提案12 §9.1](../../docs/04.提案資料/12_Core-1.0実装計画.md#91-gate-c-core-10のリリース受入)）。結果は
   [Gate C認定記録](../../tests/bitz-core/Gate-C認定記録.md)に書く。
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
