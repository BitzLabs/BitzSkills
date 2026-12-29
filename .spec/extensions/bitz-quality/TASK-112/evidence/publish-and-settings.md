# TASK-112 公開・更新確認・利用者設定の証拠

実施日: 2026-12-29

## 1. タグ公開と版検査
- 対象コミット: `3233f9c06a5bcda809d1b96fc1988c1e0c00cceb`（PR #632 統合後 `main`、CI run `52455584064` 全ジョブ成功）
- 版検査: `python3 tests/tools/skills_release_check.py --base origin/main --target 3233f9c06a5bcda809d1b96fc1988c1e0c00cceb` → `status: "checked"`, `from: skills-v0.1.0`, `missed: []`
- 公開タグ: 注釈付きタグ `skills-v0.1.1` を利用者承認のうえ作成・push
- 前半 PR: PR #633（統合コミット `40fb17f2345cd7436efbe391c9803c458ce1fa79`）で `.claude-plugin/marketplace.json`・`README.md`・`REQ-038:AC-09` 試験を統合

## 2. `skills-v0.1.0` → `skills-v0.1.1` 更新と取り除き（モデル非呼出し・一時置き場 `/tmp/bitz-task112-verify/`）
- **Antigravity 1.6.4**（GitHub 直接）: `skills-v0.1.0`（`bitz-core 1.1.1`, `bitz-github 0.1.1`, `bitz-quality 0.1.9`, `bitz-sdd 0.22.1`）→ `skills-v0.1.1`（`bitz-core 1.1.1`, `bitz-github 0.1.2`, `bitz-quality 0.1.10`, `bitz-sdd 0.22.2`、`standing-rules.md` 3件配置）→ 取り除き（残存 0 件）
- **Claude Code 2.1.355**（手元 bare 写しで定義を `3233f9c06` → `40fb17f23` へ進めて実施）: `marketplace update` + `plugin update` で 4 プラグイン更新確認 → `uninstall` + `marketplace remove` 成功
- **Codex 0.177.4**（手元 bare 写しで同上）: `marketplace upgrade bitzskills` で 4 プラグイン一括更新（`standing-rules.md` 3件配置）→ `remove` + `marketplace remove` 成功
- **`bitz-sdd` CLI**（GitHub 直接・一時 `UV_TOOL_DIR`/`UV_TOOL_BIN_DIR`）: `skills-v0.1.0`（`bitz-sdd 0.22.1`）→ `skills-v0.1.1`（`bitz-sdd 0.22.2`）→ `uv tool uninstall bitz-sdd` 成功

## 3. 固定複製と公開版 `skills-v0.1.1` の両方がある時（`main` `40fb17f23` 写し）
- **Claude Code（Sonnet、2/2 回・承認上限内）**: `sdd-track` と `bitz-sdd:sdd-track` の両方が一覧に並び、固定複製（`sdd-track`）が選ばれることを確認
- **Codex・Antigravity（モデル非呼出し）**: ファイル配置上の衝突・消失なし。実行時の優先順位は未確認

## 4. 利用者の設定登録と 1 系控えの扱い
- **利用者決定（2026-12-29）**: スキルはリポジトリ内のみ有効とするため、3 CLI とも利用者設定へ 2 系を登録しない。
- **Codex 1 系控え削除（利用者明示承認）**: `~/.codex/backup-bitzskills-v1/` を `shutil.rmtree` で削除（`backup existed before: True`, `exists after: False`）。
- **前後比較**: 一時置き場 `/tmp/bitz-task112-verify/` 削除済み。3 CLI の設定ファイル・プラグイン置き場（深さ 4 まで）の前後ハッシュ・一覧に差分 0 件。
