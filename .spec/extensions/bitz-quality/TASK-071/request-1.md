# TASK-071 実装レビュー 第1回

- 起点は REQ-006 AC-01〜04、提案48 §7、PLAN-025 P1。基準は 7577cebfb08d7af0cb4871fb1fd2a932c8b3d9d3、対象は 620cae986f0cf57677ea193dcc992437b1b56c91。
- Q2。3つの CLI が使う手順に影響する。実装は /root/pin071、提案48と計画は司令塔。品質計画は同じディレクトリの plan.json。
- .agents/ は固定先と複製、AGENTS.md は導入と scope の説明、提案48は更新履歴。PLAN・TASK と品質計画は作業範囲と検証方法を示す。
- 必須証拠 requirements は .spec/requirements/REQ-006.md、regression は .spec/extensions/bitz-sdd/TASK-071/observations/verify-620cae986f0cf57677ea193dcc992437b1b56c91.json。diff-review は今回取得する。合成事例は observation.md を全文確認する。
- 固定版に GitHub 支援の3スキルを含めない解釈、品質資材とリンク、導入元、scope の扱いを、正本との差分、誤読の余地、履歴との照合で検分する。実環境への導入と正式評価は対象外。前回所見なし。
- git の読取り、bitz check TASK-071、python3 -B -m unittest discover -s tests/skills -p test_repo_skills.py と品質記録の形式検査を許可する。外部読取りなし。使い捨ての置き場は .venv/probe-review-pin071/。
- 成果物はこのディレクトリの diff-review.md、rounds.md、review.json。独立した判断と根拠を記録する。
