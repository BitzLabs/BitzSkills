# TASK-076 の検証

対象 e72e9ed7c534dc430d4c2596a5f659fe082b6884。WSL 上で固定シード 12345、PYTHONPATH に plugins/bitz-core/src を指定。模擬入力のみ。

- unit・integration は次の評価試験146件が成功。test_eval_routing_reads.py と test_eval_cli.py に、同一試行の読取り、拒否、混入、未読、非発火、失敗時の安全優先、再採点の改変検出を含む。
- regression は tests/skills 全475件が成功（上記と重複）。jsonschema.RefResolver の既存の非推奨警告あり。自己仕様18件成功。audit は 0.7.2、0.7.10、0.8.0、0.8.1 の4版とも Passed。
- Core の verify は commands が空。別に実施した上記の試験を根拠とする。bitz check --full は250対象で診断0、lint の新規警告0、doc build --check は296件変更なし、scope は範囲内。

```sh
export PYTHONHASHSEED=12345 PYTHONPATH=$PWD/plugins/bitz-core/src
uv run --offline --project plugins/bitz-core --with jsonschema==4.23.0 python -B -m unittest discover -s tests/skills -p 'test_eval*.py'
uv run --offline --project plugins/bitz-core --with jsonschema==4.23.0 python -B -m unittest discover -s tests/skills
uv run --offline --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_self_*_spec.py
for v in 0.7.2 0.7.10 0.8.0 0.8.1; do
  uv run --offline --project plugins/bitz-core --with jsonschema==4.23.0 python -B evals/skills/cli.py audit --evaluation-set-version $v
done
```
