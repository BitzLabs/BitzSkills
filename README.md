# BitzSkills

AI と一緒に、仕様を先に決めて開発を進めるためのスキルと CLI です。スキルは日本語で書かれています。

| 名前 | できること |
|---|---|
| [bitz-core](plugins/bitz-core/README.md) | 仕様の検査、文脈の取得、テストの実行をする CLI `bitz` と、その操作のスキル |
| [bitz-sdd](plugins/bitz-sdd/README.md) | 仕様の計画、実装、進捗、完了の確認のスキルと、計画や経過の記録を扱う CLI `bitz-sdd` |
| [bitz-quality](plugins/bitz-quality/README.md) | 品質計画と独立レビューのスキル |
| [bitz-github](plugins/bitz-github/README.md) | Git と GitHub の作業のスキルと、確認の道具 |

## 公開の状況

| 公開しているもの | 版 |
|---|---|
| CLI `bitz` | 1.1.0 |
| 4つのプラグインと CLI `bitz-sdd`（試作版） | `skills-v0.1.1` |

試作版は、手順や書式が変わることがあります。

## 必要なもの

- Linux か macOS（macOS では動作を確かめていません）、CPython 3.12 以上、Git
- [uv](https://docs.astral.sh/uv/)（CLI の導入に使います）
- `bitz-github` を使うなら、認証済みの `gh`

## 導入

スキルと CLI は、別々に入れます。初めてなら、プラグインの `bitz-core` と `bitz-sdd`、CLI の `bitz` と `bitz-sdd` を入れてください。`bitz-quality` と `bitz-github` は、使う時に加えられます。
下の例の `bitz-sdd` を、ほかのプラグインの名前に替えて、1つずつ実行します。スキルは、プラグインごとにまとめて入ります。1つのスキルだけを選んで入れることはできません。

### Claude Code

使うプロジェクトのディレクトリで実行します。入れたプラグインは、そのプロジェクトの `.claude/settings.json` に記録されます。

```text
claude plugin marketplace add BitzLabs/BitzSkills
claude plugin install bitz-core@bitzskills --scope project
claude plugin install bitz-sdd@bitzskills --scope project
```

- **更新**: 次の2つを実行し、Claude Code を再起動します。版はプロジェクトごとに決まるので、2つ目は、導入したプロジェクトごとに、プラグインを1つずつ指して実行します。1つ目だけでは、古い版のままです。

  ```text
  claude plugin marketplace update bitzskills
  claude plugin update bitz-sdd@bitzskills --scope project
  ```

- **取り除く**: プロジェクトごとに、次を実行します。

  ```text
  claude plugin uninstall bitz-sdd@bitzskills --scope project
  ```

  どのプロジェクトでも使わなくなったら、`claude plugin marketplace remove bitzskills` で登録を外します。登録を外すと、**ほかのプロジェクトでも使えなくなります**。

### Codex

利用者の設定（`~/.codex/config.toml`）に入ります。プロジェクトごとには分かれません。

```text
codex plugin marketplace add BitzLabs/BitzSkills
codex plugin add bitz-core@bitzskills
codex plugin add bitz-sdd@bitzskills
```

- **更新**: `codex plugin marketplace upgrade bitzskills` を実行します。入れてあるプラグインも、まとめて新しい版になります。
- **取り除く**: プラグインを1つずつ指して、次を実行します。

  ```text
  codex plugin remove bitz-sdd@bitzskills
  ```

  入れたプラグインを**すべて外した後に**、`codex plugin marketplace remove bitzskills` で登録を外します。先に登録を外すと、プラグインの設定が残ります。

### Antigravity

リポジトリを取り出し、プラグインのディレクトリを指して入れます。取り出す場所（例では `~/bitzskills`）は変えられます。

```text
git clone --branch skills-v0.1.1 https://github.com/BitzLabs/BitzSkills ~/bitzskills
agy plugin install ~/bitzskills/plugins/bitz-core
agy plugin install ~/bitzskills/plugins/bitz-sdd
```

- **更新**: 次の2つで新しい版のタグに切り替えてから、上と同じ、プラグインを入れるコマンドをもう一度実行します。`<タグ>` は、[GitHub の README](https://github.com/BitzLabs/BitzSkills#readme) の「公開の状況」の版に替えます。取り出した場所にある README には、1つ前の版が書かれています。

  ```text
  git -C ~/bitzskills fetch origin tag <タグ>
  git -C ~/bitzskills checkout <タグ>
  ```

- **取り除く**: `agy plugin uninstall bitz-sdd` を実行します。

### CLI `bitz` と `bitz-sdd`

どちらも、PyPI には登録していません。PyPI の `bitz` は別のプロジェクトです。`pip install bitz` や `uv tool install bitz` を実行しないでください。

`bitz` は、次のどちらか一方で入れます。`bitz --version` が `bitz 1.1.0` と表示することを確かめます。

```text
uv tool install https://github.com/BitzLabs/BitzSkills/releases/download/v1.1.0/bitz-1.1.0-py3-none-any.whl
uv tool install "git+https://github.com/BitzLabs/BitzSkills@v1.1.0#subdirectory=plugins/bitz-core"
```

`bitz-sdd` は、次で入れます。`bitz-sdd --version` が `bitz-sdd 0.22.2` と表示することを確かめます。

```text
uv tool install "git+https://github.com/BitzLabs/BitzSkills@skills-v0.1.1#subdirectory=plugins/bitz-sdd"
```

- **更新**: [GitHub の README](https://github.com/BitzLabs/BitzSkills#readme) にある、新しい版のコマンドを実行します。版を指して入れるので、`uv tool upgrade` では新しい版になりません。スキルを更新したら、`bitz-sdd` も更新してください。
- **取り除く**: `uv tool uninstall bitz` と `uv tool uninstall bitz-sdd` を実行します。プロジェクトの `.spec/` は残ります。

wheel の照合の仕方は[運用手順](docs/specs/TECH-005.md#1-導入)、使い方は [bitz-core](plugins/bitz-core/README.md) と [bitz-sdd](plugins/bitz-sdd/README.md) の README にあります。

### 常に守る決まりの囲み（導入・更新・取り除く時）

スキルは選ばれた時にしか読まれません。`bitz-sdd`、`bitz-quality`、`bitz-github` には、選ばれなくても効かせたい守りのひな形（囲み）が含まれています。

- **導入の後**: 各プラグインの手順に従い、利用者の承認を得てプロジェクトの規則の文書（`AGENTS.md`、`CLAUDE.md` など）へ囲みを入れます。
- **更新の後**: 新しい版のひな形に合わせて、規則の文書の囲みを更新します。
- **取り除く時**: プラグインを取り除いても、規則の文書に入れた囲みは自動では消えません。不要であれば手順に従って囲みを消します。

手順は次の資料にあります（エージェントに「`<スキル名>` の手順で囲みを入れて／更新して／消して」と頼めます）。

- `bitz-sdd`: [sdd-implement/references/standing-rules-setup.md](plugins/bitz-sdd/skills/sdd-implement/references/standing-rules-setup.md)
- `bitz-quality`: [quality-review/references/standing-rules-setup.md](plugins/bitz-quality/skills/quality-review/references/standing-rules-setup.md)
- `bitz-github`: [github-pr/references/standing-rules-setup.md](plugins/bitz-github/skills/github-pr/references/standing-rules-setup.md)

### 確かめた CLI

2026-12-28〜29 に、この README の手順のままで、4つのプラグインと `bitz-sdd` CLI の導入、`skills-v0.1.0` から `skills-v0.1.1` への更新、取り除きができることを確かめました（Claude Code と Codex の更新確認は手元の bare 写しで定義を `skills-v0.1.0` から `skills-v0.1.1` へ進めて実施、Antigravity と `bitz-sdd` CLI は GitHub から直接実施）。

| CLI | 確かめた版 |
|---|---|
| Claude Code | 2.1.355 |
| Codex | 0.177.4 |
| Antigravity | 1.6.4 |

ほかの AI の CLI と、ほかの版では確かめていません。

## 困った時

不具合と要望は [Issue](https://github.com/BitzLabs/BitzSkills/issues) に書いてください。公開されるので、秘密や社内の情報は書かないでください。
安全に関わる弱点は、Issue ではなく [Security のページ](https://github.com/BitzLabs/BitzSkills/security)から非公開で報告してください。

## 開発に参加する

共通の規則は [AGENTS.md](AGENTS.md)、仕様は [docs/](docs/README.md) にあります。

ライセンスは MIT です（[LICENSE](LICENSE)）。
