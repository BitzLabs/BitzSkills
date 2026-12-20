# TASK-013 経過の記録

## 2026-12-20T12:58:06+00:00
- 状態: 停止
- 行ったこと: 未着手。他の環境へ引き継ぐため、再開に要ることをここに書いた。P2 の自動の条件（tasks、check、lint、verify、quality）はすべて通過している（abcf4a37）
- 止まった理由: P2 の manual の条件3件が、利用者の手元での確認を待っている（Codex と Antigravity が7つのスキルを認識するか、リポジトリの中に作った作業場所でこのリポジトリのスキルを読むか、配置と案内の独立の検分）
- 再開の条件: P2 の通過を記録すること（plan pass PLAN-003 P2 で下見し、利用者の判断で --by を付ける）。リポジトリの中の作業場所でスキルを読むと分かった場合は、先に AGENTS.md の「評価の作業場所（暫定）」を改める
- 次に行うこと: P3 で、次の観察の候補を提案48 と提案40 に書く。(1) 浅いクローンでは plan pass が EXT-GIT-UNAVAILABLE で止まり、git fetch --unshallow で解消した。(2) TASK-012 が TASK-011 を requires に持つため、TASK-011 が open の間は TASK-012 の verify を記録できず、段階の終わりにまとめて記録できなかった。TASK の順に done にして記録した。(3) uv run --project plugins/bitz-sdd で record verify を実行すると、VIRTUAL_ENV の絶対パスが記録に入った（提案40 の発見7 の再発）。env -u VIRTUAL_ENV で実行し直した。提案48 を変えると TASK-012 の記録が古くなり PLAN-REGRESSION が出るので、record verify --plan PLAN-003 --all-phases で採り直す。main へはマージコミットで統合する（P1 の通過の記録がコミット 6ef91444 を指すため）

## 2026-12-20T22:07:41+09:00
- 状態: 停止
- 行ったこと: Antigravity で claude/sharp-cerf-h2tcht の環境（bitz 1.1.0、bitz-sdd 0.12.0、非浅いクローン）とスキル認識を確認した。7つのスキル（bitz-core、sdd-plan、sdd-implement、sdd-track、sdd-converge、quality-plan、quality-review）すべてが .agents/skills/ から認識された
- 止まった理由: P2 の manual 条件の残り（Claude Code・Codex での認識、.venv/probe-* での読み込み確認、配置と案内の独立の検分）が未完了
- 再開の条件: P2 の残りの確認を終え、plan pass PLAN-003 P2 で下見し利用者の判断で --by を付けて通過を記録すること

## 2026-12-20T22:21:08+09:00
- 状態: 停止
- 行ったこと: WSL で P2 の2件を確認した。Claude Code 2.1.346（--setting-sources project の初期化応答）、Codex CLI 0.177.4（app-server の skills/list）、Antigravity 1.5.26（agy acp の available_commands_update）で、リポジトリ直下、.venv/probe-* 直下、その中で git init した slot-1/workspace の一覧を比較した。
- 検証と結果: 3つとも順に7件、7件、親のスキル0件。Codex は .agents/skills の7件が各1件。モデルによる実行は試していない。指定の2行で bitz 1.1.0 と bitz-sdd 0.12.0 を導入し、同梱の品質スキーマ3件は各配置先と一致。test_repo_skills.py は7件成功。225d18559 で P2 の下見は ready（自動5件 passed）。
- 止まった理由: 通常の子ディレクトリでは親のスキルが見える。P2 の通過は未記録。
- 再開の条件: 提案48 §6 に従い評価と実操作の試行をリポジトリ外に限る規則を AGENTS.md に反映し、TASK-012 の検証と品質記録、独立の検分を確認する。再度下見し、利用者の判断で P2 の通過を記録する。

## 2026-12-20T22:30:56+09:00
- 状態: 停止
- 行ったこと: P3 の観察候補。別の WSL Codex セッションに「AGENTS.md を読み、PLAN-003 を再開して」とだけ依頼した。スキル指定なしで sdd-track を選び、TASK-013 の JOURNAL と PLAN を読み、P2 の残作業を特定した。読み取り専用を指定したが、実際には確認結果の記録、作業場所の規則の改訂、検証記録の更新をコミットした（eb176ed12、411097371、855d0b774）。照会だけの試行には数えない。
- 検証と結果: 別の担当が 855d0b774 を独立に再検分。TASK-012 は ready_with_conditions。重大な指摘はなく、AC-04 の試験の補強は承認済みの次回更新時に行う。
- 止まった理由: P2 の通過は利用者の判断待ち。
- 再開の条件: P2 の下見で自動5件と手動3件の根拠を確認し、利用者の判断で通過を記録する。
- 次に行うこと: P3 に入ったらこの再開観察と最初の記録の候補を提案48・40に反映する。

## 2026-12-20T13:39:28+00:00
- 状態: 停止
- 行ったこと: 提案40 §3.4 に発見10〜14（浅いクローン、requires と verify の記録の順、VIRTUAL_ENV の再発、経過の文書の追記による stale、Codex の JOURNAL からの再開）と、未確認の項目の PLAN-003 での状況を書いた。§5 に、Q2 の TASK で品質の記録をそろえて段階を通過したことを書いた。利用者の決定: 提案48 は TASK-013 では変えず、PLAN-003 を done にした後に手入れとして直す。TASK-013 は open のまま残す
- 検証と結果: bitz check TASK-013 passed（診断0件）、bitz-sdd lint passed（診断0件）、plan status で P1・P2 は通過を記録したまま（PLAN-REGRESSION なし）
- 止まった理由: P3 の条件「0.12.0 の改良と発見1・4の運用を、この PLAN の外の PLAN で使った」は、PLAN-003 の外の PLAN がないと満たせない
- 再開の条件: PLAN-003 の外の PLAN の作業を始めること
- 次に行うこと: その PLAN で、sdd-track に照会だけを頼み変更も試験の起動もしないか、0.12.0 の改良と発見1・4の運用、AGENTS.md との競合と範囲の外での発火を見て、提案40 §3.4 に書く。TASK-013 を done にし、P3 を通過して PLAN-003 を done にした後に、提案48 の §9 と §10 を直す
