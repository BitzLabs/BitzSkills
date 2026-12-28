"""CI の変更範囲判定（`tests/tools/ci_changes.py`）の単体試験・統合試験（ADR-107 / ADR-109 / ADR-119 / REQ-015 AC-03・AC-07）。

`is_spec_only_path`・`is_doc_build_managed_path`・`classify_changes`・`classify_change_entries`・
`parse_raw_diff_z`・`format_github_summary` の網羅試験と、一時 Git リポジトリでのマージコミット差分・
2 親検証・オプション注入拒否・リネーム・シンボリックリンク・日本語パス・
`.spec/bitz.yaml`・`.spec/technical/`・`.spec/decisions/` の除外・
`doc build` 管理対象パス 9 種の許可と手書き `docs/` 等の除外・
異常系・`--github-output` / `--github-summary` 出力の統合試験を行う。
適合 fixture の監査の道具のソースに書かれた `.spec/` の置き場が、軽い経路の対象に入っていないことも確かめる（REQ-015 AC-07）。

Git を子のプロセスとして起動するので、unit の層（`tests/unit/`）には置かない。
"""

from __future__ import annotations

import ast
import json
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parent
if str(TOOLS) not in sys.path:
    sys.path.insert(0, str(TOOLS))

import ci_changes  # noqa: E402

SCRIPT_PATH = TOOLS / "ci_changes.py"
ROOT = TOOLS.parents[1]

# `.spec/` の文書を読む、適合 fixture の監査の道具（REQ-015 AC-07）。道具が増えた時は、ここへ足す。
AUDIT_TOOLS = (
    "fixtures/core/validate_conformance.py",
    "fixtures/core/conformance/audit.py",
    "fixtures/core/conformance/step_assignment.py",
    "fixtures/core/conformance/target_vectors.py",
    "fixtures/core/conformance/diagnostic_coverage.py",
)
# 文字列の中の `.spec` か `.spec/...`。`.spec-other` や `x.spec` のような別の名前は拾わない。
_SPEC_PATH_RE = re.compile(r"(?<![\w.-])\.spec(?![\w.-])(?:/[^\s`'\"]*)?")


def spec_paths_in_source(source: str) -> list[str]:
    """Python のソースの文字列の定数から、`.spec` の置き場を取り出す。

    ソースは実行も読込みもせず、構文として読む。docstring のように式だけの文字列は、読む先ではないので数えない。
    次のものは拾えないので、検分で見る: 途中で切った文字列をつないだもの、文字列でない定数、ほかのモジュールから受け取った置き場。
    f 文字列、`+`、`Path` の `/` で組み立てたものは、`.spec` を含む部分だけを拾う。
    """
    tree = ast.parse(source)
    bare = {id(node.value) for node in ast.walk(tree) if isinstance(node, ast.Expr)}
    return sorted(
        {
            posixpath.normpath(match)
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in bare
            for match in _SPEC_PATH_RE.findall(node.value)
        }
    )


def light_route_paths(paths: list[str]) -> list[str]:
    """置き場のうち、軽い経路の対象に入るもの。拡張子のないものはディレクトリとみなし、配下の仮のファイルで判定する。

    組立ての途中の `.spec` だけが書かれていれば、`.spec/` の全体を読むとみなして対象に入れる（見逃さない側に倒す）。
    """
    return [
        path
        for path in paths
        if ci_changes.is_spec_only_path(path if PurePosixPath(path).suffix else f"{path}/仮のファイル.md")
    ]


def _isolated_git_env(home: Path) -> dict[str, str]:
    global_config = home / "global.gitconfig"
    if not global_config.exists():
        global_config.write_text("", encoding="utf-8")
    env = {key: value for key, value in os.environ.items() if not key.startswith("GIT_")}
    env.update(
        {
            "GIT_CONFIG_GLOBAL": str(global_config),
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_AUTHOR_NAME": "Test User",
            "GIT_AUTHOR_EMAIL": "test@example.com",
            "GIT_COMMITTER_NAME": "Test User",
            "GIT_COMMITTER_EMAIL": "test@example.com",
            "PYTHONDONTWRITEBYTECODE": "1",
        }
    )
    return env


class GitRepoFixture:
    """利用者の Git 設定から隔離した一時 Git リポジトリ。"""

    def __init__(self, testcase: unittest.TestCase) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="bitz-ci-changes-")
        testcase.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        self.root = self.home / "repo"
        self.root.mkdir()
        self.env = _isolated_git_env(self.home)
        self.git("init", "-b", "main")
        # core.quotepath=true を明示設定し、ci_changes.py の core.quotepath=false 指定を確かめる。
        self.git("config", "core.quotepath", "true")

    def git(self, *args: str) -> str:
        completed = subprocess.run(
            ["git", *args],
            cwd=self.root,
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )
        if completed.returncode != 0:
            raise AssertionError(
                f"`git {' '.join(args)}` failed ({completed.returncode}):\n"
                f"stdout:\n{completed.stdout}\nstderr:\n{completed.stderr}"
            )
        return completed.stdout.strip()

    def write(self, relpath: str, content: str) -> None:
        target = self.root / relpath
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def remove(self, relpath: str) -> None:
        (self.root / relpath).unlink()

    def commit(self, message: str, *paths: str, allow_empty: bool = False) -> str:
        if paths:
            self.git("add", "--", *paths)
        commit_args = ["commit", "-m", message]
        if allow_empty:
            commit_args.append("--allow-empty")
        self.git(*commit_args)
        return self.git("rev-parse", "HEAD")

    def make_pr_merge(self, apply_pr_changes) -> tuple[str, str]:
        """`main` と PR ブランチのマージコミットを作成し、`(base_sha, merge_sha)` を返す。"""
        base_sha = self.git("rev-parse", "HEAD")
        self.git("checkout", "-b", "pr-branch")
        apply_pr_changes()
        self.git("checkout", "main")
        self.git("merge", "--no-ff", "pr-branch", "-m", "PR をマージ")
        merge_sha = self.git("rev-parse", "HEAD")
        return base_sha, merge_sha

    def run_cli(
        self,
        *args: str,
        extra_env: dict[str, str] | None = None,
    ) -> subprocess.CompletedProcess[str]:
        env = dict(self.env)
        if extra_env:
            env.update(extra_env)
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), "--repo", str(self.root), *args],
            cwd=self.home,
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )


class PureClassificationTests(unittest.TestCase):
    """`is_spec_only_path`・`classify_changes`・`classify_change_entries`・要約無害化の網羅試験。"""

    def test_is_spec_only_path_accepts_valid_spec_paths(self) -> None:
        valid_paths = [
            ".spec/tasks/TASK-001.md",
            ".spec/plans/PLAN-001.md",
            ".spec/journal/TASK-001.md",
            ".spec/requirements/REQ-001.md",
            ".spec/extensions/x-plan/plan.yaml",
            ".spec/journal/経過の記録.md",
            ".spec/tasks/サブ/日本語ファイル.md",
            ".spec/tasks/bitz.yaml",
            ".spec/a/b/c/d.txt",
            ".spec/notes.md",
        ]
        for path in valid_paths:
            with self.subTest(path=path):
                self.assertTrue(ci_changes.is_spec_only_path(path))

    def test_is_spec_only_path_rejects_excluded_and_invalid_paths(self) -> None:
        invalid_paths = [
            "",
            ".spec",
            ".spec/",
            ".spec/bitz.yaml",
            "/.spec/tasks/TASK-001.md",
            ".spec//tasks/TASK-001.md",
            ".spec/tasks/",
            ".spec/./tasks/TASK-001.md",
            ".spec/../README.md",
            ".spec/tasks/../bitz.yaml",
            ".spec\\tasks\\TASK-001.md",
            ".spec/tasks\\TASK-001.md",
            ".spec-other/TASK-001.md",
            "plugins/bitz-core/src/bitz/cli.py",
            ".github/workflows/ci.yml",
            "AGENTS.md",
            "schemas/core/result.schema.json",
            "docs/02.設計書/01.md",
            ".spec/tasks/TASK\x00.md",
            ".spec/tasks/TASK\n.md",
            ".spec/tasks/TASK\r.md",
            ".spec/tasks/TASK\t.md",
            ".spec/tasks/TASK\x1b.md",
            ".spec/tasks/TASK\x7f.md",
            ".spec/tasks/TASK\x01.md",
        ]
        for path in invalid_paths:
            with self.subTest(path=path):
                self.assertFalse(ci_changes.is_spec_only_path(path))

    def test_is_spec_only_path_rejects_technical_and_decisions(self) -> None:
        """監査と試験が読む `.spec/technical/` と `.spec/decisions/` は、配下のどのファイルも対象にしない（ADR-119）。"""
        for name in ("technical", "decisions"):
            for path in (
                # 置き場そのもののパスは、ディレクトリをファイルかリンクに替えた変更で現れる。
                f".spec/{name}",
                f".spec/{name}/TECH-011.md",
                f".spec/{name}/日本語の名前.md",
                f".spec/{name}/深い/階層/a/b.md",
                f".spec/{name}/tasks/TASK-001.md",
                f".spec/{name}/data.json",
                f".spec/{name}/拡張子なし",
                f".spec/{name}/.hidden",
            ):
                with self.subTest(path=path):
                    self.assertFalse(ci_changes.is_spec_only_path(path))

    def test_is_spec_only_path_keeps_similar_names_and_other_spec_dirs(self) -> None:
        """似た名前の置き場と、ほかの `.spec/` の置き場は、今までどおり対象に残す（ADR-119）。"""
        for path in (
            ".spec/technical-x/TECH-001.md",
            ".spec/technicals/TECH-001.md",
            ".spec/technical.md",
            ".spec/xtechnical/TECH-001.md",
            ".spec/decisions2/ADR-001.md",
            ".spec/decision/ADR-001.md",
            ".spec/decisions.md",
            ".spec/plans/technical/a.md",
            ".spec/plans/decisions/a.md",
            ".spec/tasks/technical",
            ".spec/requirements/REQ-015.md",
            ".spec/glossary/core.yaml",
            ".spec/plans/PLAN-032.md",
            ".spec/tasks/TASK-120.md",
            ".spec/notes/NOTE-005.md",
            ".spec/journal/TASK-120.md",
            ".spec/extensions/bitz-doc.yaml",
        ):
            with self.subTest(path=path):
                self.assertTrue(ci_changes.is_spec_only_path(path))

    def test_classify_changes_with_technical_or_decisions_runs_full(self) -> None:
        """軽い経路の対象に、2 つの置き場の変更が 1 件でも混ざれば、位置によらず通常経路にする（ADR-119）。"""
        light = [".spec/plans/PLAN-032.md", "docs/README.md", "docs/specs/TECH-011.md", "docs/archive/ADR-002.md"]
        self.assertTrue(ci_changes.classify_changes(light, event_name="pull_request").spec_only)
        for heavy in (".spec/technical/TECH-011.md", ".spec/decisions/ADR-119.md"):
            for paths in ([heavy], [heavy, *light], [*light, heavy], [*light[:2], heavy, *light[2:]]):
                with self.subTest(paths=paths):
                    decision = ci_changes.classify_changes(paths, event_name="pull_request")
                    self.assertFalse(decision.spec_only)
                    self.assertTrue(decision.run_full)

    def test_classify_change_entries_with_technical_or_decisions_runs_full_for_every_status(self) -> None:
        """追加、更新、削除と、ほかの置き場との間の移動（削除と追加の 2 件）を、どれも通常経路にする（ADR-119）。"""
        def entry(old_mode: str, new_mode: str, status: str, path: str) -> ci_changes.ChangeEntry:
            return ci_changes.ChangeEntry(old_mode, new_mode, status, path)

        for heavy in (".spec/technical/TECH-011.md", ".spec/decisions/ADR-119.md"):
            light = ".spec/notes/NOTE-001.md"
            for label, entries in (
                ("add", [entry("000000", "100644", "A", heavy)]),
                ("modify", [entry("100644", "100644", "M", heavy)]),
                ("delete", [entry("100644", "000000", "D", heavy)]),
                ("move_out", [entry("100644", "000000", "D", heavy), entry("000000", "100644", "A", light)]),
                ("move_in", [entry("100644", "000000", "D", light), entry("000000", "100644", "A", heavy)]),
            ):
                with self.subTest(path=heavy, case=label):
                    decision = ci_changes.classify_change_entries(entries, event_name="pull_request")
                    self.assertFalse(decision.spec_only)
                    self.assertTrue(decision.run_full)

    def test_is_spec_only_path_accepts_all_nine_doc_build_managed_paths(self) -> None:
        managed_paths = [
            "docs/.bitz-doc-manifest.json",
            "docs/README.md",
            "docs/glossary.md",
            "docs/traceability.md",
            "docs/roadmap.md",
            "docs/review-dashboard.md",
            "docs/book/core.md",
            "docs/book/unclassified.md",
            "docs/book/日本語.md",
            "docs/book/a.md",
            "docs/specs/REQ-015.md",
            "docs/specs/PLAN-011.md",
            "docs/archive/TASK-001.md",
            "docs/archive/REQ-001.md",
        ]
        for path in managed_paths:
            with self.subTest(path=path):
                self.assertTrue(ci_changes.is_doc_build_managed_path(path))
                self.assertTrue(ci_changes.is_spec_only_path(path))

    def test_is_spec_only_path_rejects_handwritten_and_unmanaged_docs_paths(self) -> None:
        rejected_docs_paths = [
            "docs",
            "docs/",
            "docs/01.検討資料/01_概要.md",
            "docs/02.設計書/10_決定記録/ADR-109.md",
            "docs/03.詳細設計/unmanaged.md",
            "docs/04.提案資料/43_仕様文書からのドキュメント生成と用語集の設計.md",
            "docs/表記規則.md",
            "docs/用語集.md",
            "docs/other.md",
            "docs/index.md",
            "docs/README.MD",
            "docs/README.txt",
            "docs/.bitz-doc-manifest.json.bak",
            "docs/book",
            "docs/book/",
            "docs/book/.md",
            "docs/specs/.md",
            "docs/archive/.md",
            "docs/book/sub/a.md",
            "docs/specs/sub/REQ-015.md",
            "docs/archive/2026/TASK-001.md",
            "docs/book/core.txt",
            "docs/book/core.MD",
            "docs/book/core.md.bak",
            "docs/specs/REQ-015.json",
            "docs/archive/TASK-001.yaml",
            "/docs/README.md",
            "docs//README.md",
            "docs/./README.md",
            "docs/book/./a.md",
            "docs/book/../README.md",
            "docs/book/a.md/",
            "docs\\README.md",
            "docs/book\\a.md",
            "docs/book/a\nb.md",
            "docs/book/a\r.md",
            "docs/book/a\x00.md",
            "docs/book/a\x7f.md",
        ]
        for path in rejected_docs_paths:
            with self.subTest(path=path):
                self.assertFalse(ci_changes.is_doc_build_managed_path(path))
                self.assertFalse(ci_changes.is_spec_only_path(path))

    def test_classify_changes_doc_build_combinations(self) -> None:
        all_nine = [
            "docs/.bitz-doc-manifest.json",
            "docs/README.md",
            "docs/glossary.md",
            "docs/traceability.md",
            "docs/roadmap.md",
            "docs/review-dashboard.md",
            "docs/book/core.md",
            "docs/specs/REQ-015.md",
            "docs/archive/TASK-001.md",
        ]
        docs_only = ci_changes.classify_changes(all_nine, event_name="pull_request")
        self.assertTrue(docs_only.spec_only)
        self.assertFalse(docs_only.run_full)

        mixed_spec_and_docs = ci_changes.classify_changes(
            [".spec/extensions/bitz-doc.yaml", *all_nine],
            event_name="pull_request",
        )
        self.assertTrue(mixed_spec_and_docs.spec_only)
        self.assertFalse(mixed_spec_and_docs.run_full)

        for excluded in (
            "docs/01.検討資料/a.md",
            "docs/02.設計書/a.md",
            "docs/03.詳細設計/a.md",
            "docs/04.提案資料/a.md",
            "docs/表記規則.md",
            "docs/用語集.md",
            "docs/book/sub/a.md",
            "docs/book/.md",
            "docs/book/a.txt",
            "docs/unknown.md",
            "schemas/core/result.schema.json",
        ):
            with self.subTest(excluded=excluded):
                decision = ci_changes.classify_changes(
                    [".spec/tasks/TASK-045.md", "docs/README.md", excluded],
                    event_name="pull_request",
                )
                self.assertFalse(decision.spec_only)
                self.assertTrue(decision.run_full)

        for event_name in ("push", "schedule", "workflow_dispatch"):
            with self.subTest(event=event_name):
                decision = ci_changes.classify_changes(all_nine, event_name=event_name)
                self.assertFalse(decision.spec_only)
                self.assertTrue(decision.run_full)

    def test_classify_change_entries_enforces_allowed_file_modes_on_doc_build_paths(self) -> None:
        target_paths = (
            "docs/.bitz-doc-manifest.json",
            "docs/README.md",
            "docs/book/core.md",
            "docs/specs/REQ-015.md",
            "docs/archive/TASK-001.md",
        )
        for path in target_paths:
            for old_mode, new_mode, status in (
                ("000000", "100644", "A"),
                ("100644", "100755", "M"),
                ("100755", "000000", "D"),
            ):
                with self.subTest(path=path, old=old_mode, new=new_mode):
                    entry = ci_changes.ChangeEntry(old_mode, new_mode, status, path)
                    decision = ci_changes.classify_change_entries([entry], event_name="pull_request")
                    self.assertTrue(decision.spec_only)
                    self.assertFalse(decision.run_full)

            for old_mode, new_mode, status in (
                ("000000", "120000", "A"),
                ("120000", "100644", "T"),
                ("100644", "120000", "T"),
                ("000000", "160000", "A"),
                ("160000", "000000", "D"),
            ):
                with self.subTest(rejected=path, old=old_mode, new=new_mode):
                    entry = ci_changes.ChangeEntry(old_mode, new_mode, status, path)
                    decision = ci_changes.classify_change_entries([entry], event_name="pull_request")
                    self.assertFalse(decision.spec_only)
                    self.assertTrue(decision.run_full)

    def test_classify_changes_pull_request_cases(self) -> None:
        spec_only = ci_changes.classify_changes(
            [".spec/plans/PLAN-001.md", ".spec/journal/記録.md"],
            event_name="pull_request",
        )
        self.assertTrue(spec_only.spec_only)
        self.assertFalse(spec_only.run_full)
        self.assertEqual(spec_only.changed_paths, (".spec/plans/PLAN-001.md", ".spec/journal/記録.md"))

        empty = ci_changes.classify_changes([], event_name="pull_request")
        self.assertFalse(empty.spec_only)
        self.assertTrue(empty.run_full)

        mixed_with_source = ci_changes.classify_changes(
            [".spec/tasks/TASK-001.md", "tests/tools/ci_changes.py"],
            event_name="pull_request",
        )
        self.assertFalse(mixed_with_source.spec_only)
        self.assertTrue(mixed_with_source.run_full)

        mixed_with_bitz_yaml = ci_changes.classify_changes(
            [".spec/tasks/TASK-001.md", ".spec/bitz.yaml"],
            event_name="pull_request",
        )
        self.assertFalse(mixed_with_bitz_yaml.spec_only)
        self.assertTrue(mixed_with_bitz_yaml.run_full)

        traversal = ci_changes.classify_changes(
            [".spec/tasks/../README.md"],
            event_name="pull_request",
        )
        self.assertFalse(traversal.spec_only)
        self.assertTrue(traversal.run_full)

    def test_classify_change_entries_enforces_allowed_file_modes(self) -> None:
        allowed_cases = [
            ("add_regular", "000000", "100644", "A"),
            ("modify_regular", "100644", "100644", "M"),
            ("chmod_exec", "100644", "100755", "M"),
            ("delete_exec", "100755", "000000", "D"),
        ]
        for label, old_mode, new_mode, status in allowed_cases:
            with self.subTest(case=label):
                entry = ci_changes.ChangeEntry(
                    old_mode=old_mode,
                    new_mode=new_mode,
                    status=status,
                    path=".spec/tasks/TASK-001.md",
                )
                decision = ci_changes.classify_change_entries([entry], event_name="pull_request")
                self.assertTrue(decision.spec_only)
                self.assertFalse(decision.run_full)

        rejected_cases = [
            ("add_symlink", "000000", "120000", "A"),
            ("delete_symlink", "120000", "000000", "D"),
            ("regular_to_symlink", "100644", "120000", "T"),
            ("symlink_to_regular", "120000", "100644", "T"),
            ("add_submodule", "000000", "160000", "A"),
            ("update_submodule", "160000", "160000", "M"),
            ("delete_submodule", "160000", "000000", "D"),
        ]
        for label, old_mode, new_mode, status in rejected_cases:
            with self.subTest(case=label):
                entry = ci_changes.ChangeEntry(
                    old_mode=old_mode,
                    new_mode=new_mode,
                    status=status,
                    path=".spec/tasks/TASK-001.md",
                )
                decision = ci_changes.classify_change_entries([entry], event_name="pull_request")
                self.assertFalse(decision.spec_only)
                self.assertTrue(decision.run_full)

    def test_classify_changes_non_pull_request_always_runs_full(self) -> None:
        for event_name in ("push", "schedule", "workflow_dispatch", "merge_group"):
            with self.subTest(event=event_name):
                decision = ci_changes.classify_changes(
                    [".spec/tasks/TASK-001.md"],
                    event_name=event_name,
                )
                self.assertFalse(decision.spec_only)
                self.assertTrue(decision.run_full)
                self.assertEqual(decision.event_name, event_name)

    def test_parse_raw_diff_z_rejects_malformed_payloads(self) -> None:
        malformed = [
            b":100644 100644 aaaa bbbb M\x00.spec/a.md",  # 末尾 NUL なし
            b":100644 100644 aaaa bbbb M\x00",  # 奇数トークン
            b"100644 100644 aaaa bbbb M\x00.spec/a.md\x00",  # 先頭 `:` なし
            b":100644 100644 aaaa M\x00.spec/a.md\x00",  # フィールド不足
            b":999999 100644 aaaa bbbb M\x00.spec/a.md\x00",  # 非 8 進モード
            b":100644 100644 aaaa bbbb R100\x00.spec/a.md\x00",  # 想定外リネームステータス
            b":100644 100644 aaaa bbbb M\x00\x00",  # 空パス
        ]
        for payload in malformed:
            with self.subTest(payload=payload):
                with self.assertRaises(ci_changes.GitError):
                    ci_changes.parse_raw_diff_z(payload)

    def test_format_github_summary_sanitizes_control_chars_and_markdown_injection(self) -> None:
        malicious_event = "pull_request\n## injected_heading\r\n```bash\nwhoami\n```\x1b[31m\x7f"
        malicious_paths = (
            ".spec/journal/a\n## injected_block.md",
            ".spec/journal/b\r\nc\t`code`\x00\x7f.md",
            "```markdown\n# heading\n```",
        )
        decision = ci_changes.ChangeDecision(
            spec_only=False,
            run_full=True,
            event_name=malicious_event,
            changed_paths=malicious_paths,
        )
        summary = ci_changes.format_github_summary(
            ci_changes.EvaluationResult(decision=decision, base_sha="a" * 40)
        )
        # 生の制御文字（\r, \t, \x1b, \x7f, \x00）が含まれないこと。
        for forbidden in ("\r", "\t", "\x1b", "\x7f", "\x00"):
            self.assertNotIn(forbidden, summary)
        # 注入を試みた Markdown 見出しやコードフェンスが行頭に現れないこと。
        for line in summary.splitlines():
            self.assertFalse(line.startswith("## injected_heading"), line)
            self.assertFalse(line.startswith("## injected_block"), line)
            self.assertFalse(line.startswith("```"), line)
            self.assertFalse(line.startswith("# heading"), line)
        # 改行・制御文字が \xNN 形式にエスケープされ、単一行のコードスパン内に収まっていること。
        self.assertIn("\\x0a## injected_heading\\x0d\\x0a", summary)
        self.assertIn("\\x0a## injected_block.md", summary)
        self.assertIn("\\x00\\x7f.md", summary)
        self.assertIn("- `.spec/journal/b\\x0d\\x0ac\\x09\\x60code\\x60\\x00\\x7f.md`\n", summary)
        self.assertIn("- `\\x60\\x60\\x60markdown\\x0a# heading\\x0a\\x60\\x60\\x60`\n", summary)

    def test_paths_stay_inside_one_code_span(self) -> None:
        """どんな文字の並びでも、パスは1つのコードスパンに収まり、囲みのほかのバッククォートが出ない。"""
        paths = tuple(f"a{'`' * count} <b>x</b> [l](https://example.invalid) {'`' * count}z" for count in (1, 2, 79, 80, 85, 200))
        paths += ("`", " ` ", "rtl\u202etxt", "line\u2028x", "nbsp\u00a0x", "bad\udcff", "tag\U000e0041x", "日本語/資料.md")
        decision = ci_changes.ChangeDecision(spec_only=False, run_full=True, event_name="pull_request", changed_paths=paths)
        summary = ci_changes.format_github_summary(ci_changes.EvaluationResult(decision=decision, base_sha="a" * 40))
        listed = summary.split("#### 変更パス一覧\n\n")[1].split("\n")[:-1]
        self.assertEqual(len(listed), len(paths))
        for line in listed:
            with self.subTest(line=line[:60]):
                self.assertTrue(line.startswith("- `") and line.endswith("`"))
                self.assertEqual(line.count("`"), 2)
                self.assertTrue(line.isprintable())
        self.assertIn("- `rtl\\u202etxt`", listed)
        self.assertIn("- `tag\\U000e0041x`", listed)
        self.assertIn("- `日本語/資料.md`", listed)

    def test_log_does_not_contain_runner_commands(self) -> None:
        """ログの JSON は値を保ち、`##[` と、印字できない文字をそのまま含まない。行の先頭が `::` にもならない。"""
        payload = {"changed_paths": ["##[error]x.md", "a\n::error::y.md", "rtl\u202etxt", "line\u2028x", "日本語.md", "\\##[x"]}
        log = ci_changes.format_log(payload)
        self.assertEqual(json.loads(log), payload)
        self.assertNotIn("##[", log)
        for line in log.split("\n"):
            self.assertTrue(line.isprintable() and not line.lstrip().startswith("::"), line)


class AuditToolPathTests(unittest.TestCase):
    """適合 fixture の監査が読む `.spec/` の置き場が、軽い経路の対象に入っていないこと（REQ-015 AC-07）。"""

    def test_audit_tools_do_not_read_light_route_paths(self) -> None:
        for tool in AUDIT_TOOLS:
            with self.subTest(tool=tool):
                paths = spec_paths_in_source((ROOT / tool).read_text(encoding="utf-8"))
                self.assertTrue(
                    paths,
                    f"{tool} に `.spec/` の置き場がない。道具の形が変わったなら、`AUDIT_TOOLS` か取出し方を直す",
                )
                self.assertEqual(
                    light_route_paths(paths),
                    [],
                    f"{tool} が、軽い経路の対象の置き場を読む。`ci_changes.py` の対象から外す（ADR-119）",
                )

    def test_light_route_path_added_to_a_tool_is_reported(self) -> None:
        """監査の道具のソースに、軽い経路の対象の置き場を書き足すと、違反になる。"""
        for tool in AUDIT_TOOLS:
            source = (ROOT / tool).read_text(encoding="utf-8")
            for added, expected in (
                ('EXTRA = ROOT / ".spec/requirements/REQ-001.md"', ".spec/requirements/REQ-001.md"),
                ('EXTRA = ROOT / ".spec/plans"', ".spec/plans"),
                ('EXTRA = sorted(ROOT.glob(".spec/glossary/*.yaml"))', ".spec/glossary/*.yaml"),
            ):
                with self.subTest(tool=tool, added=added):
                    paths = spec_paths_in_source(f"{source}\n{added}\n")
                    self.assertEqual(light_route_paths(paths), [expected])

    def test_spec_paths_in_source_extraction(self) -> None:
        cases = [
            ("X = 'docs/a.md'", []),
            ("# .spec/tasks\nX = 1", []),
            ('"""`.spec/tasks/` を読む。"""\ndef f():\n    """.spec/plans"""\n', []),
            ("X = '.spec-other/a.md', 'a.spec', '.specs/b', '.spec.yaml'", []),
            ("X = '.spec/technical/', '.spec/technical'", [".spec/technical"]),
            ("X = ('.spec/tech'\n     'nical/TECH-001.md')", [".spec/technical/TECH-001.md"]),
            ("X = '.spec/technical/../tasks/日本語.md'", [".spec/tasks/日本語.md"]),
            ("X = '`.spec/tasks/a.md` と .spec/plans/b.md がない'", [".spec/plans/b.md", ".spec/tasks/a.md"]),
            ("X = f'{root}/.spec/tasks/{name}.md'", [".spec/tasks"]),
            ("X = ROOT / '.spec' / 'tasks'", [".spec"]),
            ("X = '.spec/' + name", [".spec"]),
        ]
        for source, expected in cases:
            with self.subTest(source=source):
                self.assertEqual(spec_paths_in_source(source), expected)

    def test_light_route_paths_judges_files_and_directories(self) -> None:
        self.assertEqual(
            light_route_paths(
                [
                    ".spec",
                    ".spec/bitz.yaml",
                    ".spec/decisions",
                    ".spec/technical",
                    ".spec/technical/TECH-001.md",
                    ".spec/tasks",
                    ".spec/tasks/TASK-001.md",
                ]
            ),
            [".spec", ".spec/tasks", ".spec/tasks/TASK-001.md"],
        )


class GitIntegrationTests(unittest.TestCase):
    """一時 Git リポジトリを使った差分取得・判定・CLI 出力の統合試験。"""

    def _init_base_repo(self) -> GitRepoFixture:
        repo = GitRepoFixture(self)
        repo.write(".spec/bitz.yaml", "schemaVersion: '1.0'\n")
        repo.write(".spec/tasks/TASK-001.md", "# TASK-001\n")
        repo.write(".spec/tasks/TASK-002.md", "# TASK-002\n")
        repo.write("README.md", "# Repo\n")
        repo.commit(
            "初期コミット",
            ".spec/bitz.yaml",
            ".spec/tasks/TASK-001.md",
            ".spec/tasks/TASK-002.md",
            "README.md",
        )
        return repo

    def test_pr_merge_spec_only_add_modify_delete(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            repo.write(".spec/tasks/TASK-001.md", "# TASK-001 updated\n")
            repo.write(".spec/journal/TASK-001.md", "# 経過\n")
            repo.remove(".spec/tasks/TASK-002.md")
            repo.commit(
                ".spec の追加・更新・削除",
                ".spec/tasks/TASK-001.md",
                ".spec/journal/TASK-001.md",
                ".spec/tasks/TASK-002.md",
            )

        base_sha, _ = repo.make_pr_merge(apply_changes)
        output_file = repo.home / "github_output.txt"
        summary_file = repo.home / "github_summary.md"
        output_file.write_text("existing=1\n", encoding="utf-8")
        summary_file.write_text("既存の要約\n", encoding="utf-8")

        completed = repo.run_cli(
            "--event",
            "pull_request",
            "--github-output",
            str(output_file),
            "--github-summary",
            str(summary_file),
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)

        payload = json.loads(completed.stdout)
        self.assertTrue(payload["spec_only"])
        self.assertFalse(payload["run_full"])
        self.assertEqual(payload["base_sha"], base_sha)
        self.assertEqual(payload["changed_count"], 3)

        output_lines = output_file.read_text(encoding="utf-8").splitlines()
        self.assertEqual(
            output_lines,
            [
                "existing=1",
                "spec_only=true",
                "run_full=false",
                f"base_sha={base_sha}",
                "changed_count=3",
            ],
        )

        summary_text = summary_file.read_text(encoding="utf-8")
        self.assertTrue(summary_text.startswith("既存の要約\n"))
        self.assertIn("`pull_request`", summary_text)
        self.assertIn("軽量整合検査（`spec_only=true`、`run_full=false`）", summary_text)
        self.assertIn("変更ファイル数: 3 件", summary_text)
        self.assertIn("`.spec/journal/TASK-001.md`", summary_text)
        self.assertIn("`.spec/tasks/TASK-001.md`", summary_text)
        self.assertIn("`.spec/tasks/TASK-002.md`", summary_text)

    def test_pr_merge_japanese_filename_under_quotepath_true(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            repo.write(".spec/journal/日本語の記録.md", "# 日本語\n")
            repo.commit("日本語ファイルを追加", ".spec/journal/日本語の記録.md")

        repo.make_pr_merge(apply_changes)
        completed = repo.run_cli("--event", "pull_request")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["spec_only"])
        self.assertFalse(payload["run_full"])
        self.assertEqual(payload["changed_paths"], [".spec/journal/日本語の記録.md"])

    def test_pr_merge_rename_out_of_spec_triggers_full_run(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            repo.git("mv", ".spec/tasks/TASK-001.md", "docs_moved.md")
            repo.commit(".spec から外部へリネーム")

        repo.make_pr_merge(apply_changes)
        completed = repo.run_cli("--event", "pull_request")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertFalse(payload["spec_only"])
        self.assertTrue(payload["run_full"])
        # `--no-renames` により、移動元と移動先の両方が変更パスとして現れる。
        self.assertCountEqual(payload["changed_paths"], [".spec/tasks/TASK-001.md", "docs_moved.md"])

    def test_pr_merge_symlink_under_spec_triggers_full_run(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            link_path = repo.root / ".spec/journal/link.md"
            link_path.parent.mkdir(parents=True, exist_ok=True)
            os.symlink("../../README.md", link_path)
            repo.commit(".spec 配下にシンボリックリンクを追加", ".spec/journal/link.md")

        repo.make_pr_merge(apply_changes)
        completed = repo.run_cli("--event", "pull_request")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertFalse(payload["spec_only"])
        self.assertTrue(payload["run_full"])
        self.assertEqual(payload["changed_paths"], [".spec/journal/link.md"])

    def test_pr_merge_bitz_yaml_change_triggers_full_run(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            repo.write(".spec/bitz.yaml", "schemaVersion: '1.0'\n# updated\n")
            repo.commit(".spec/bitz.yaml を更新", ".spec/bitz.yaml")

        repo.make_pr_merge(apply_changes)
        completed = repo.run_cli("--event", "pull_request")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertFalse(payload["spec_only"])
        self.assertTrue(payload["run_full"])
        self.assertEqual(payload["changed_paths"], [".spec/bitz.yaml"])

    def test_pr_merge_technical_or_decisions_change_triggers_full_run(self) -> None:
        """追加、更新、削除、移動、生成文書との混在、ファイルへの置換えを、実 Git の差分で通常経路にする（ADR-119）。"""
        for heavy in (".spec/technical/TECH-001.md", ".spec/decisions/ADR-001.md"):
            directory = heavy.rsplit("/", 1)[0]
            added = f"{directory}/追加/日本語.md"
            moved = ".spec/notes/NOTE-001.md"
            generated = "docs/specs/" + heavy.rsplit("/", 1)[1]

            def add(repo: GitRepoFixture, target: str = added) -> None:
                repo.write(target, "# 追加\n")
                repo.commit("追加", target)

            def modify(repo: GitRepoFixture, target: str = heavy) -> None:
                repo.write(target, "# 更新\n")
                repo.commit("更新", target)

            def delete(repo: GitRepoFixture, target: str = heavy) -> None:
                repo.remove(target)
                repo.commit("削除", target)

            def move_out(repo: GitRepoFixture, source: str = heavy, target: str = moved) -> None:
                (repo.root / target).parent.mkdir(parents=True)
                repo.git("mv", source, target)
                repo.commit("ほかの置き場へ移動")

            def mix_with_generated(
                repo: GitRepoFixture, target: str = heavy, page: str = generated
            ) -> None:
                repo.write(target, "# 更新\n")
                repo.write(page, "# 生成\n")
                repo.write(".spec/tasks/TASK-001.md", "# 更新\n")
                repo.commit("生成文書と計画を含む変更", target, page, ".spec/tasks/TASK-001.md")

            def replace_directory(
                repo: GitRepoFixture, target: str = heavy, name: str = directory
            ) -> None:
                repo.git("rm", target)
                repo.write(name, "ディレクトリでなくファイル\n")
                repo.commit("置き場をファイルに置換え", name)

            for apply_changes, expected in (
                (add, [added]),
                (modify, [heavy]),
                (delete, [heavy]),
                (move_out, [heavy, moved]),
                (mix_with_generated, [heavy, generated, ".spec/tasks/TASK-001.md"]),
                (replace_directory, [directory, heavy]),
            ):
                with self.subTest(path=heavy, case=apply_changes.__name__):
                    repo = self._init_base_repo()
                    repo.write(heavy, "# 元の文書\n本文\n")
                    repo.commit("対象の文書を追加", heavy)
                    repo.make_pr_merge(lambda: apply_changes(repo))
                    completed = repo.run_cli("--event", "pull_request")
                    self.assertEqual(completed.returncode, 0, completed.stderr)
                    payload = json.loads(completed.stdout)
                    self.assertCountEqual(payload["changed_paths"], expected)
                    self.assertFalse(payload["spec_only"])
                    self.assertTrue(payload["run_full"])

    def test_pr_merge_empty_diff_triggers_full_run(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            repo.commit("空の変更", allow_empty=True)

        repo.make_pr_merge(apply_changes)
        summary_file = repo.home / "summary.md"
        completed = repo.run_cli("--event", "pull_request", "--github-summary", str(summary_file))
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertFalse(payload["spec_only"])
        self.assertTrue(payload["run_full"])
        self.assertEqual(payload["changed_count"], 0)
        self.assertIn("0 件", summary_file.read_text(encoding="utf-8"))

    def test_pr_merge_newline_filename_is_sanitized_in_summary_and_triggers_full_run(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            weird_name = ".spec/journal/evil\n## injected.md"
            repo.write(weird_name, "# weird\n")
            repo.commit("改行入りファイル名を追加", weird_name)

        repo.make_pr_merge(apply_changes)
        summary_file = repo.home / "summary.md"
        completed = repo.run_cli("--event", "pull_request", "--github-summary", str(summary_file))
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertFalse(payload["spec_only"])
        self.assertTrue(payload["run_full"])
        summary_text = summary_file.read_text(encoding="utf-8")
        for line in summary_text.splitlines():
            self.assertFalse(line.startswith("## injected"), line)
        self.assertIn("`.spec/journal/evil\\x0a## injected.md`", summary_text)

    def test_non_merge_two_commits_fail_on_default_pull_request_and_succeed_with_explicit_range(self) -> None:
        repo = self._init_base_repo()
        # 1 コミット目でコードを変更、2 コミット目で `.spec/` のみを変更（非マージ直線履歴）。
        repo.write("app.py", "print('code')\n")
        commit1 = repo.commit("コードを変更", "app.py")
        repo.write(".spec/tasks/TASK-001.md", "# updated on non-merge\n")
        repo.commit(".spec のみ変更", ".spec/tasks/TASK-001.md")

        # 既定の `--base HEAD^1 --head HEAD` では `HEAD^2` が無いため失敗しなければならない。
        completed_default = repo.run_cli("--event", "pull_request")
        self.assertNotEqual(completed_default.returncode, 0)
        self.assertIn("エラー:", completed_default.stderr)

        # 明示的な `--base` / `--head` を指定した場合は 2 親検証を要求せず判定できる。
        completed_explicit = repo.run_cli(
            "--event",
            "pull_request",
            "--base",
            commit1,
            "--head",
            "HEAD",
        )
        self.assertEqual(completed_explicit.returncode, 0, completed_explicit.stderr)
        payload = json.loads(completed_explicit.stdout)
        self.assertTrue(payload["spec_only"])
        self.assertFalse(payload["run_full"])

    def test_option_injection_in_base_and_head_is_rejected(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            repo.write(".spec/tasks/TASK-001.md", "# updated\n")
            repo.commit("TASK-001 を更新", ".spec/tasks/TASK-001.md")

        repo.make_pr_merge(apply_changes)
        injected_cases = [
            ("--head=--stat",),
            ("--base=--all",),
            ("--head=--output=/tmp/ci_changes_injected",),
            ("--base=-n",),
            ("--head=--no-index",),
        ]
        for extra_args in injected_cases:
            with self.subTest(args=extra_args):
                completed = repo.run_cli("--event", "pull_request", *extra_args)
                self.assertNotEqual(completed.returncode, 0)
                self.assertIn("エラー:", completed.stderr)

    def test_summary_truncates_path_list_at_20_entries(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            paths = []
            for idx in range(1, 26):
                rel = f".spec/journal/item-{idx:02d}.md"
                repo.write(rel, f"# item {idx}\n")
                paths.append(rel)
            repo.commit("25 件追加", *paths)

        repo.make_pr_merge(apply_changes)
        summary_file = repo.home / "summary.md"
        completed = repo.run_cli("--event", "pull_request", "--github-summary", str(summary_file))
        self.assertEqual(completed.returncode, 0, completed.stderr)
        summary_text = summary_file.read_text(encoding="utf-8")
        self.assertIn("変更ファイル数: 25 件", summary_text)
        self.assertIn("`.spec/journal/item-20.md`", summary_text)
        self.assertNotIn("`.spec/journal/item-21.md`", summary_text)
        self.assertIn("ほか 5 件", summary_text)

    def test_summary_write_failure_does_not_leave_partial_github_output(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            repo.write(".spec/tasks/TASK-001.md", "# updated\n")
            repo.commit("TASK-001 を更新", ".spec/tasks/TASK-001.md")

        repo.make_pr_merge(apply_changes)
        output_file = repo.home / "github_output.txt"
        output_file.write_text("existing=1\n", encoding="utf-8")
        unwritable_summary = repo.home / "nonexistent-dir" / "summary.md"

        completed = repo.run_cli(
            "--event",
            "pull_request",
            "--github-output",
            str(output_file),
            "--github-summary",
            str(unwritable_summary),
        )
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("エラー:", completed.stderr)
        self.assertEqual(output_file.read_text(encoding="utf-8"), "existing=1\n")

    def test_invalid_revision_exits_nonzero_with_stderr(self) -> None:
        repo = self._init_base_repo()
        # 単一コミットのみのため HEAD^1 は存在しない。
        completed = repo.run_cli("--event", "pull_request", "--base", "HEAD^1")
        self.assertNotEqual(completed.returncode, 0)
        self.assertIn("エラー:", completed.stderr)

        completed_missing = repo.run_cli("--event", "pull_request", "--base", "nonexistent-revision")
        self.assertNotEqual(completed_missing.returncode, 0)
        self.assertIn("エラー:", completed_missing.stderr)

    def test_non_pr_events_succeed_without_head_parent(self) -> None:
        # 単一コミットのみ（HEAD^1 が存在しない）でも push / schedule / workflow_dispatch は成功する。
        repo = self._init_base_repo()
        for event_name in ("push", "schedule", "workflow_dispatch"):
            with self.subTest(event=event_name):
                output_file = repo.home / f"output-{event_name}.txt"
                summary_file = repo.home / f"summary-{event_name}.md"
                completed = repo.run_cli(
                    "--event",
                    event_name,
                    "--github-output",
                    str(output_file),
                    "--github-summary",
                    str(summary_file),
                )
                self.assertEqual(completed.returncode, 0, completed.stderr)
                payload = json.loads(completed.stdout)
                self.assertFalse(payload["spec_only"])
                self.assertTrue(payload["run_full"])
                self.assertEqual(payload["base_sha"], "")
                self.assertEqual(payload["changed_count"], 0)
                self.assertEqual(
                    output_file.read_text(encoding="utf-8").splitlines(),
                    [
                        "spec_only=false",
                        "run_full=true",
                        "base_sha=",
                        "changed_count=0",
                    ],
                )
                self.assertIn(f"`{event_name}`", summary_file.read_text(encoding="utf-8"))

    def test_pr_merge_spec_and_doc_build_managed_paths_is_spec_only(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            paths = [
                ".spec/extensions/bitz-doc.yaml",
                "docs/.bitz-doc-manifest.json",
                "docs/README.md",
                "docs/glossary.md",
                "docs/traceability.md",
                "docs/roadmap.md",
                "docs/review-dashboard.md",
                "docs/book/core.md",
                "docs/specs/REQ-015.md",
                "docs/archive/TASK-001.md",
            ]
            for path in paths:
                repo.write(path, f"# {path}\n")
            repo.commit("spec と doc build 管理対象 9 種を追加", *paths)

        base_sha, _ = repo.make_pr_merge(apply_changes)
        completed = repo.run_cli("--event", "pull_request")
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["spec_only"])
        self.assertFalse(payload["run_full"])
        self.assertEqual(payload["base_sha"], base_sha)
        self.assertEqual(payload["changed_count"], 10)

    def test_pr_merge_handwritten_docs_or_unmanaged_docs_triggers_full_run(self) -> None:
        excluded_paths = [
            "docs/01.検討資料/note.md",
            "docs/02.設計書/design.md",
            "docs/03.詳細設計/unmanaged.md",
            "schemas/core/result.schema.json",
            "docs/04.提案資料/43.md",
            "docs/表記規則.md",
            "docs/用語集.md",
            "docs/unknown.md",
            "docs/book/sub/a.md",
            "docs/book/.md",
            "docs/specs/REQ-015.txt",
        ]
        for excluded in excluded_paths:
            with self.subTest(excluded=excluded):
                repo = self._init_base_repo()

                def apply_changes(target: str = excluded) -> None:
                    repo.write("docs/README.md", "# generated\n")
                    repo.write(target, "# handwritten or unmanaged\n")
                    repo.commit("docs 変更", "docs/README.md", target)

                repo.make_pr_merge(apply_changes)
                completed = repo.run_cli("--event", "pull_request")
                self.assertEqual(completed.returncode, 0, completed.stderr)
                payload = json.loads(completed.stdout)
                self.assertFalse(payload["spec_only"])
                self.assertTrue(payload["run_full"])

    def test_pr_merge_symlink_on_doc_build_managed_path_triggers_full_run(self) -> None:
        for managed in ("docs/README.md", "docs/book/core.md"):
            with self.subTest(managed=managed):
                repo = self._init_base_repo()

                def apply_changes(target: str = managed) -> None:
                    link_path = repo.root / target
                    link_path.parent.mkdir(parents=True, exist_ok=True)
                    os.symlink("../README.md", link_path)
                    repo.commit("doc build 管理対象パスへシンボリックリンクを追加", target)

                repo.make_pr_merge(apply_changes)
                completed = repo.run_cli("--event", "pull_request")
                self.assertEqual(completed.returncode, 0, completed.stderr)
                payload = json.loads(completed.stdout)
                self.assertFalse(payload["spec_only"])
                self.assertTrue(payload["run_full"])
                self.assertEqual(payload["changed_paths"], [managed])

    def test_external_diff_env_does_not_affect_result(self) -> None:
        repo = self._init_base_repo()

        def apply_changes() -> None:
            repo.write(".spec/tasks/TASK-001.md", "# updated\n")
            repo.commit("TASK-001 を更新", ".spec/tasks/TASK-001.md")

        repo.make_pr_merge(apply_changes)
        completed = repo.run_cli(
            "--event",
            "pull_request",
            extra_env={
                "GIT_EXTERNAL_DIFF": "/nonexistent/external-diff",
                "GIT_DIFF_OPTS": "--invalid-option",
            },
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        payload = json.loads(completed.stdout)
        self.assertTrue(payload["spec_only"])
        self.assertFalse(payload["run_full"])


if __name__ == "__main__":
    unittest.main()
