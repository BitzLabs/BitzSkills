# TASK-133 公開・更新確認・利用者設定不変の証拠

実施日: 2026-12-29

## 1. タグ公開と版検査
- 対象コミット: `14c83d7e5088a3fa05cbc91762b6a931e73d69d1`（PR #642 統合後 `main`、CI Run `52509159753` 全ジョブ `success`）
- 版検査: `python3 tests/tools/skills_release_check.py --base origin/main --target 14c83d7e5088a3fa05cbc91762b6a931e73d69d1` → `status: "checked"`, `from: skills-v0.1.1`, `missed: []`
- `plugins/` 差分確認: `TASK-130` で導入確認したコミット `575d7ed19` との `plugins/` の差分 0 件
- 公開タグ: 利用者承認のうえ注釈付きタグ `skills-v0.1.2` を作成・push
- 前半 PR: PR #643（`main` コミット `0903b2ed3d485438959bcf97594e01489e512271`、CI Run `52516255014` 全ジョブ `success`）で `.claude-plugin/marketplace.json` と `README.md` を `skills-v0.1.2`（`bitz-sdd 0.22.3`）へ更新

## 2. `skills-v0.1.1` → `skills-v0.1.2` 更新と取り除き（モデル非呼出し・リポジトリ外の一時置き場）
- **Claude Code 2.1.355**（手元の bare 写しで定義を `14c83d7e5` → `0903b2ed3` へ進めて実施、一時 `CLAUDE_CONFIG_DIR`）:
  - `skills-v0.1.1` 導入: `bitz-core 1.1.1`, `bitz-sdd 0.22.2`, `bitz-quality 0.1.10`, `bitz-github 0.1.2`
  - `marketplace update bitzskills` + `plugin update <name>@bitzskills --scope project` → `bitz-sdd 0.22.3` へ更新（`sdd-implement/references/extension-cli.md` に「気付きを集めて仕分ける」配置確認）、他 3 プラグイン維持
  - `plugin uninstall` + `marketplace remove bitzskills` → 残存 0 件
- **Codex 0.177.4**（手元の bare 写しで同上、一時 `CODEX_HOME`）:
  - `skills-v0.1.1` 導入: `bitz-core 1.1.1`, `bitz-sdd 0.22.2`, `bitz-quality 0.1.10`, `bitz-github 0.1.2`
  - `marketplace upgrade bitzskills` → `bitz-sdd 0.22.3` へ一括更新（`extension-cli.md` に「気付きを集めて仕分ける」配置確認）、他 3 プラグイン維持
  - `plugin remove` + `marketplace remove bitzskills` → 成功
- **Antigravity 1.6.4**（GitHub 直接、一時 `HOME`/`XDG_CONFIG_HOME`）:
  - `git clone --branch skills-v0.1.1` + `agy plugin install` → `bitz-core 1.1.1`, `bitz-sdd 0.22.2`, `bitz-quality 0.1.10`, `bitz-github 0.1.2`
  - `git fetch origin tag skills-v0.1.2` + `git checkout skills-v0.1.2` + `agy plugin install` → `bitz-sdd 0.22.3` へ更新、他 3 プラグイン維持
  - `agy plugin uninstall` 4 プラグイン → `agy plugin list --json` 残存 0 件
- **`bitz-sdd` CLI（uv 0.11.28）**（GitHub 直接、一時 `UV_TOOL_DIR`/`UV_TOOL_BIN_DIR`）:
  - `skills-v0.1.1` 導入 → `bitz-sdd 0.22.2`
  - `skills-v0.1.2` 更新 → `bitz-sdd 0.22.3`
  - `uv tool uninstall bitz-sdd` → 削除確認

## 3. 片付けと利用者設定の不変確認
- 一時置き場は終了後に削除済み（`tmp_exists_after: false`）。
- 実行前後で以下のハッシュ・一覧（深さ 4 まで）を比較し、差分 0 件（`user_settings_unchanged: true`）を確認：
  - `~/.claude/settings.json`（SHA-256: `fdd0fcc1334e5560ddd5de44b006ee60b33fdf8ad0640ff535e5e4bde18b979f`）
  - `~/.codex/config.toml`（SHA-256: `e05bcc4a99a2640d2bc9f4f34804454827616fc95963e3f86054bbd5d1ea68a5`）
  - `~/.claude/plugins/`（213 件）、`~/.codex/plugins/`（46 件）、`~/.gemini/config/plugins/`（0 件）

## 4. `README.md` と `TECH-005.md` の整合確認
- 確認に使った 3 CLI の版（Claude Code 2.1.355、Codex 0.177.4、Antigravity 1.6.4）、日付（2026-12-29）、確かめ方は `README.md` および `TECH-005.md` の現行記載と一致しており、追加の改訂は不要。
