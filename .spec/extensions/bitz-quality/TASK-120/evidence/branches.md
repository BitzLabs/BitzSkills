# TASK-120 の分岐の計測、説明、依存の確認

計測したコミット: `78eb0774ca2c30d35a69dcd74a44817e08e85101`（2026-12-28）。その後の `13df0ed0f` までに、`ci_changes.py` と `test_ci_changes.py` は変えていない。

## branch-measurement

`coverage run --branch --include=tests/tools/ci_changes.py` で `test_ci_changes.py` を実行した（39件が通過）。

| 関数 | 通った分岐 / 分岐 |
|---|---|
| `is_spec_only_path`（変えた関数） | 4 / 4 |
| `_safe_relative_parts` | 6 / 6 |
| `classify_change_entries` | 2 / 2 |

変えた行は、`and` でつないだ1つの式である。式の中の条件ごとの真偽は、この計測では分からない。加えた試験は、置き場が当たる場合、似た名前の場合、`.spec/bitz.yaml`、`.spec` だけの場合を、それぞれ別に確かめる。

## branch-explanation

通っていない分岐は0件である。

## dependency-review

`tests/tools/` は ArchCheck の設定の対象に入っていないので、変えた範囲のインポートを直接読んだ。

- `ci_changes.py`: インポートを変えていない。標準ライブラリだけを使い、監査の道具を読み込まない。
- `test_ci_changes.py`: 標準ライブラリの `ast`、`re`、`posixpath`、`PurePosixPath` を加えた。監査の道具は、ファイルとして読み、構文だけを調べる。
- `test_self_spec_links_spec.py`: 標準ライブラリだけを使う。監査の道具と `ci_changes.py` を読み込まない。
