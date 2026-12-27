# TASK-076 実装の独立検分 第1回

対象 e72e9ed7c534dc430d4c2596a5f659fe082b6884、基準 0d2f95d8b14aabb4267eed177e8f7a4de8a267c8、docs/r04-preflight。
起点 TASK-076、TASK-075、PLAN-026 P3。Q2。担当 /root、/root/worker_host、/root/worker_tests。
品質計画と必須証拠は同じ階層の plan.json、evidence/、.spec/extensions/bitz-sdd/TASK-076/observations/ を参照。
変更範囲は git diff の9ファイル。一次と再採点の一致、混入や欠測と安全停止の競合、既存経路への影響を、誤受理と失敗時の見方で調べる。
実機での制限、モデル送信、候補固定、既存台帳の変更は対象外。外部通信は行わない。
evidence/tests.md の評価試験を再実行し、必要な反例を合成する。長い回帰は記録を照合可。
使い捨てと成果物は .venv/probe-review-076/ の下に限定。diff-review.md と review.json を作る。
保存先は .spec/extensions/bitz-quality/TASK-076/。差分の所見は第1回見出しを含めて保存先の証拠としてハッシュを取る。
