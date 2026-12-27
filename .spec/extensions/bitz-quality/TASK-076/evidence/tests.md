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

## 第2回

対象 38651477ce4727c4a6b904222f6f8c4a861db49d。同じ条件で評価試験159件と、それを含む skills 全488件が成功。自己仕様は TASK の範囲変更後に18件成功。audit 4版 Passed、check --full 250対象診断0、lint 新規警告0、doc build --check 296件変更なし、scope 範囲外0件。

- unit は MatchReadsTest の6件。ファイルを使わず辞書と配列を渡し、応答、本文、混入、番号、未完了、一覧を検査した。
- integration は CLI 試験22件を含む。発火と非発火の双方でターン混入、空の項目、未知のイベントを拒否し、失敗時の安全優先を検査した。
- 追加の疎通では製品7件23ファイルを一時作業場所に配置し、CodexDriver の起動引数からホストだけを別プロセスで起動した。公開は list_files と read_file の2件。sdd-track 本文の応答を合成したターンに入れ、照合に成功した。Codex 本体は起動していない。
- 実装版の context と check は同じ階層の JSON を参照。両方とも終了0。verify は登録0件。

第1回の unit 記載のうち、ファイルを準備して照合したものは結合試験として扱う。

## 第3回

対象 368d8e8fa2e6f7ad8eca7129008f860702fee77d。上と同じコマンドで評価試験163件、これを含む skills 全492件成功。4版の audit は Passed。自己仕様は前回以降に TASK と生成文書の変更がなく再実行していない。

単体では明示した停止条件違反と不完全な回答を区別した。結合では SE-047 と SE-062 の双方で失敗時に残る記録を調べ、回答順を入れ替えたケースと、通常の文章や途中で切れた JSON を扱うケースを加えた。
