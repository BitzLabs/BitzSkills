# BitzSkills

AI と一緒に、仕様を先に決めて開発を進めるためのスキルと CLI です。スキルは日本語で書かれています。

| 名前 | できること |
|---|---|
| [bitz-core](plugins/bitz-core/README.md) | 仕様の検査、文脈の取得、テストの実行をする CLI `bitz` と、その操作のスキル |
| [bitz-sdd](plugins/bitz-sdd/README.md) | 仕様の計画、実装、進捗、完了の確認のスキルと、計画や経過の記録を扱う CLI `bitz-sdd` |
| [bitz-quality](plugins/bitz-quality/README.md) | 品質計画と独立レビューのスキル |
| [bitz-github](plugins/bitz-github/README.md) | Git と GitHub の作業のスキルと、確認の道具 |

## 公開の状況

- CLI `bitz` は、1.1.0 を公開しています。
- スキルと CLI `bitz-sdd` は試作版で、まだ公開していません。公開した時に、ここに手順を書きます。

## 必要なもの

- Linux か macOS（macOS では動作を確かめていません）、CPython 3.12 以上、Git
- [uv](https://docs.astral.sh/uv/)

## CLI `bitz`

`bitz` も `bitz-sdd` も、PyPI には登録していません。PyPI の `bitz` は別のプロジェクトです。`pip install bitz` や `uv tool install bitz` を実行しないでください。

次のどちらか一方で導入し、`bitz --version` が `bitz 1.1.0` と表示することを確かめます。

```text
uv tool install https://github.com/BitzLabs/BitzSkills/releases/download/v1.1.0/bitz-1.1.0-py3-none-any.whl
uv tool install "git+https://github.com/BitzLabs/BitzSkills@v1.1.0#subdirectory=plugins/bitz-core"
```

- **更新**: 新しい版のコマンドを実行します。版を指して入れるので、`uv tool upgrade` では新しい版になりません。
- **取り除く**: `uv tool uninstall bitz` を実行します。プロジェクトの `.spec/` は残ります。

wheel の照合の仕方は[運用手順](docs/specs/TECH-005.md#1-導入)、使い方は [bitz-core の README](plugins/bitz-core/README.md) にあります。

## 困った時

不具合と要望は [Issue](https://github.com/BitzLabs/BitzSkills/issues) に書いてください。公開されるので、秘密や社内の情報は書かないでください。
安全に関わる弱点は、Issue ではなく [Security のページ](https://github.com/BitzLabs/BitzSkills/security)から非公開で報告してください。

## 開発に参加する

共通の規則は [AGENTS.md](AGENTS.md)、仕様は [docs/](docs/README.md) にあります。

ライセンスは MIT です（[LICENSE](LICENSE)）。
