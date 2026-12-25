# TASK-062 ArchCheck 結果（`arch`）

```text
$ UV_OFFLINE=1 uv run --project plugins/bitz-core --with ruff==0.17.8 python tests/tools/arch_check.py --base 4932882d3188451a5ac712b6c310f501128b4b22 --config tests/tools/arch-config.json
警告: plugins/bitz-sdd/src/bitz_sdd/basever.py:79 load_base の循環的複雑度が 13 で、10 を超えています
警告: plugins/bitz-sdd/src/bitz_sdd/cli.py:688 run の循環的複雑度が 19 で、10 を超えています。15 を超えているので、関数の分割を検討してください
警告: plugins/bitz-sdd/src/bitz_sdd/cli.py:688 run の引数の数が 6 です（6 以上）
警告: plugins/bitz-sdd/src/bitz_sdd/glossary_rules.py:258 GlossaryRules.__init__ の引数の数が 8 です（6 以上）
ArchCheck: 違反 0 件、警告 4 件（基準版 4932882d3188）
```

- 終了コード: `0`（違反 0 件、循環 0 件）
- 新規純粋核 `bitz_sdd.lint_diff`（`plugins/bitz-sdd/src/bitz_sdd/lint_diff.py`）: 違反 0 件、警告 0 件
- 既存関数の警告 4 件は、いずれも既存関数（`load_base`・`cli.run`・`GlossaryRules.__init__`）へ `--only-new-warnings` 対応を最小差分で追記したことによる既存在の複雑度・引数数超過であり、既存構造の過度な改変を避けるため据え置いた。
