"""PLAN の通過の条件の評価（spec/08_plan_status.md）の、fixture に現れにくい部分の単体試験。

期待値は規範から決める。Git に関わるものは、実際のリポジトリを作って確かめる。
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from typing import Any
from unittest import mock

from bitz_sdd import gitutil, plan_status
from bitz_sdd.basever import BaseUnavailable, load_base
from bitz_sdd.changes import UNSTAGED, ChangeSets
from bitz_sdd.coreversion import CommitVersions, DocumentParser
from bitz_sdd.paths import RealPaths, RealPosition, RelatedPaths, overlaps
from bitz_sdd.plan_next_text import GUIDES
from bitz_sdd.records import RecordInvalid, RecordMissing, RecordReader, read_json_record
from bitz_sdd.schemas import SCHEMA_FILES, Schemas, default_quality_schema_dir

from sddtestlib import BITZ_YAML, GIT_IDENTITY, REPO, SCHEMA_DIR, TempWorkspace, codes, make_fake_core, note_text, run_cli

SCHEMAS = Schemas.load()
QUALITY_SCHEMA_DIR = REPO / "plugins" / "bitz-quality" / "schemas"
ZERO_SHA = "0" * 64
IS_ROOT = os.geteuid() == 0


def git(cwd: Path, *args: str) -> str:
    env = {**os.environ, **GIT_IDENTITY, "GIT_AUTHOR_DATE": "2026-01-01T00:00:00+00:00", "GIT_COMMITTER_DATE": "2026-01-01T00:00:00+00:00"}
    return subprocess.run(["git", *args], cwd=cwd, env=env, capture_output=True, text=True, check=True).stdout.strip()


def put(root: Path, relative: str, content: str | bytes) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
    return path


def commit(root: Path, *paths: str) -> str:
    # 新しい Git（2.56.1 で確認）の `git add` は、`ignore = all` のサブモジュールを、`--force` がなければ黙って飛ばす
    git(root, "add", "--force", "--", *paths)
    git(root, "commit", "-q", "--no-verify", "-m", "c")
    return git(root, "rev-parse", "HEAD")


def observation(commit_id: str, task_id: str = "TASK-001", status: str | None = "passed", **changes: Any) -> dict[str, Any]:
    value: dict[str, Any] = {
        "operation": "verify",
        "status": status,
        "exitCode": 0,
        "source": "stdout",
        "sha256": ZERO_SHA,
        "subjectCommit": commit_id,
        "role": "current_gate",
        "roleReason": "試験",
        "argv": ["bitz", "verify", task_id],
        "cwd": ".",
        "rawResult": {"operation": "verify", "status": status, "revision": {"commit": commit_id, "dirty": False}},
        "stderr": "",
    }
    value.update(changes)
    return value


def record_path(commit_id: str, task_id: str = "TASK-001") -> str:
    return f".spec/extensions/bitz-sdd/{task_id}/observations/verify-{commit_id}.json"


def quality_plan(*evidence: tuple[str, str]) -> dict[str, Any]:
    area = {"minimumBand": None, "rationale": "r", "openQuestions": []}
    names = ("function", "data", "security", "compatibility", "reliability", "performance", "supply-chain", "operations")
    return {
        "schemaVersion": "1.0",
        "kind": "quality-plan",
        "advisory": True,
        "planningStatus": "proposed",
        "subjectCommit": None,
        "originIds": [],
        "goal": "g",
        "risk": {"band": "Q2", "rationale": "r", "areas": {name: area for name in names}, "downgradeApproval": None},
        "flow": None,
        "independentReviewPlanned": True,
        "evidencePlan": [
            {
                "evidenceId": identifier,
                "priority": priority,
                "reason": "r",
                "checksCondition": "c",
                "method": "m",
                "command": None,
                "cwd": None,
                "safetyPrerequisites": [],
                "owner": None,
            }
            for identifier, priority in evidence
        ],
        "coreResults": [],
        "notRun": [],
        "openQuestions": [],
        "stopConditions": ["s"],
        "humanDecisionPending": True,
    }


def quality_review(collected: list[dict[str, Any]], decision: str = "ready") -> dict[str, Any]:
    return {
        "schemaVersion": "1.0",
        "kind": "quality-review",
        "advisory": True,
        "decision": decision,
        "subjectCommit": None,
        "riskBand": "Q2",
        "riskAssessment": {"minimumBand": None, "rationale": "r"},
        "qualityPlanPresent": True,
        "independence": {
            "independent": True,
            "implementationRunId": "a",
            "reviewRunId": "b",
            "freshContext": True,
            "implementationPrivateHistoryInherited": False,
            "leadingConclusionProvided": False,
            "directChecks": ["d"],
        },
        "requiredEvidenceIds": ["E1"],
        "collectedEvidence": collected,
        "missingEvidenceIds": [],
        "coreResults": [],
        "findings": [],
        "conditions": [],
        "notRerun": [],
        "humanDecisionPending": True,
    }


def plan_text(exit_lines: str, *, plan_id: str = "PLAN-001", status: str = "active", passed: bool = False) -> str:
    record = f"    passed: {{commit: {'a' * 40}, at: '2026-01-01', by: hide}}\n" if passed else ""
    return (
        f"---\nid: {plan_id}\ntitle: 計画\nstatus: {status}\nphases:\n  - id: P1\n    title: 一\n    exit:\n"
        f"{exit_lines}{record}---\n\n# {plan_id} 計画\n"
    )


def task_text(task_id: str = "TASK-001", *, changes: str = "[src/]", extra: str = "", plan_id: str = "PLAN-001") -> str:
    return (
        f"---\nid: {task_id}\nstatus: open\nchanges: {changes}\nx-plan: {plan_id}\nx-phase: P1\nx-risk: Q1\n{extra}---\n\n# {task_id}\n"
    )


VERIFY = "      - verify: {scope: phase}\n"


class PathHits(unittest.TestCase):
    """パスの当たり（08 §2.4）。"""

    def test_hits(self) -> None:
        cases = [
            ("src/a.py", "src/", True),
            ("src/a.py", "src", True),
            ("src", "src/", True),
            ("src2/a.py", "src/", False),
            # 変えたパスが親の場合（シンボリックリンク、サブモジュールなど）は、中のどれが変わったか分からないので当たる
            ("src", "src/a.py", True),
            ("src/", "src/a.py", True),
            ("src", "src/lib/a.py", True),
            ("src/lib", "src/liba.py", False),
            ("sr", "src/a.py", False),
            ("src/vendor/", "src/", True),
            ("src/vendor/", "src/vendor2/", False),
            ("日本/語.py", "日本/", True),
            ("SRC/a.py", "src/", False),
        ]
        for changed, related, expected in cases:
            with self.subTest(changed=changed, related=related):
                self.assertEqual(RelatedPaths([related]).hit(changed), expected)
                self.assertEqual(overlaps(changed, related), expected)  # 07 §6.1 の重なりと同じ


class GitCase(unittest.TestCase):
    """リポジトリのルートの下にワークスペース `作業/ws` を置く。"""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="bitz-sdd-unit-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.top = self.tmp / "top"
        self.root = self.top / "作業" / "ws"
        self.root.mkdir(parents=True)
        git(self.top, "init", "-q")
        put(self.root, ".spec/bitz.yaml", BITZ_YAML)
        put(self.root, "src/試験.py", "1\n")
        put(self.root, "src/b.py", "1\n")
        put(self.top, "src/outside.py", "1\n")
        self.first = commit(self.top, "作業/ws", "src/outside.py")

    def since(self, commit_id: str | None = None) -> tuple[str, ...] | None:
        found = ChangeSets(self.root, SCHEMAS).since(self.first if commit_id is None else commit_id)
        return None if found is None else found.paths


class ChangeSetGit(GitCase):
    def test_user_git_settings_do_not_hide_changes(self) -> None:
        put(self.root, "src/試験.py", "2\n")  # 変更したファイル
        put(self.root, "新しい.txt", "x")  # 未追跡
        put(self.top, "src/outside.py", "2\n")
        (self.root / "src" / "b.py").unlink()
        expected = ("src/b.py", "src/試験.py", "新しい.txt")
        self.assertEqual(self.since(), expected)
        for key, value in (
            ("diff.relative", "true"),
            ("core.quotePath", "true"),
            ("diff.noprefix", "true"),
            ("diff.renames", "copies"),
            ("diff.external", "/bin/false"),
            ("color.ui", "always"),
            ("status.showUntrackedFiles", "no"),
        ):
            with self.subTest(key=key):
                git(self.top, "config", key, value)
                self.assertEqual(self.since(), expected)
                git(self.top, "config", "--unset", key)

    def test_touched_files_without_content_changes_are_not_changes(self) -> None:
        for number, value in enumerate(("true", "false"), start=1):
            with self.subTest(value=value):
                git(self.top, "config", "diff.autoRefreshIndex", value)
                os.utime(self.root / "src" / "b.py", (number, number))
                self.assertEqual(self.since(), ())

    def submodule(self) -> tuple[Path, str]:
        """`ignore = all` を書いたサブモジュール `lib` を加えてコミットする。"""
        inner = self.root / "lib"
        inner.mkdir()
        git(inner, "init", "-q")
        put(inner, "x.py", "1")
        put(inner, ".gitignore", "*.o\n")
        commit(inner, "x.py", ".gitignore")
        put(self.top, ".gitmodules", '[submodule "lib"]\n\tpath = 作業/ws/lib\n\turl = ./lib\n\tignore = all\n')
        return inner, commit(self.top, "作業/ws/lib", ".gitmodules")

    def test_submodule_changes_are_not_hidden_by_settings(self) -> None:
        inner, second = self.submodule()
        git(self.top, "config", "diff.ignoreSubmodules", "all")
        git(inner, "config", "status.showUntrackedFiles", "no")  # 利用者の設定と同じく、中で動く Git に効く
        self.assertEqual(self.since(second), ())
        put(inner, "build.o", "生成物")  # サブモジュールの中で無視される生成物は、変更でない
        self.assertEqual(self.since(second), ())
        put(inner, "new.py", "x")  # 中の未追跡のファイル
        self.assertEqual(self.since(second), ("lib",))
        (inner / "new.py").unlink()
        self.assertEqual(self.since(second), ())
        put(inner, "x.py", "2")  # 中の変更
        self.assertEqual(self.since(second), ("lib",))
        commit(inner, "x.py")  # サブモジュールのコミットだけを進めた
        self.assertEqual(self.since(second), ("lib",))
        third = commit(self.top, "作業/ws/lib")  # 親のリポジトリにもコミットした
        self.assertEqual(self.since(second), ("lib",))
        self.assertEqual(self.since(third), ())

    def test_nested_workspace_in_a_submodule_is_not_excluded(self) -> None:
        """サブモジュールの中の設定は、コミットの木に見えないので、両方にあることを確かめられない。"""
        inner, second = self.submodule()
        put(inner, ".spec/bitz.yaml", BITZ_YAML)
        self.assertEqual(self.since(second), ("lib",))

    def test_nested_workspace_root_itself_is_excluded(self) -> None:
        put(self.root, "sandbox/x/.spec/bitz.yaml", BITZ_YAML)
        second = commit(self.top, "作業/ws/sandbox")
        git(self.top, "rm", "-q", "--cached", "作業/ws/sandbox/x/.spec/bitz.yaml")
        git(self.root / "sandbox" / "x", "init", "-q")
        put(self.root, "sandbox/x/a", "1")
        found = ChangeSets(self.root, SCHEMAS).since(second)
        assert found is not None
        self.assertEqual(found.paths, ())
        self.assertEqual(found.nested, (("sandbox/x/", "sandbox/x"), ("sandbox/x/.spec/bitz.yaml", "sandbox/x")))

    def test_unreadable_directory_is_not_no_change(self) -> None:
        directory = self.root / "src" / "秘密"
        put(directory, "x.py", "1")
        directory.chmod(0)
        self.addCleanup(directory.chmod, 0o755)
        if os.access(directory, os.R_OK):
            self.skipTest("権限の検査が効かない利用者で実行している")
        self.assertIsNone(self.since())

    @unittest.skipIf(IS_ROOT, "root は中を調べられる")
    def test_unreadable_tracked_directory_is_not_no_change(self) -> None:
        """追跡中のファイルを含むディレクトリの中を調べられないとき、`git diff` の警告により None を返す。"""
        put(self.root, "src/d/f.py", "1\n")
        second = commit(self.top, "作業/ws/src/d/f.py")
        put(self.root, "src/d/f.py", "2\n")
        directory = self.root / "src" / "d"
        directory.chmod(0o600)
        try:
            self.assertIsNone(self.since(second))
        finally:
            directory.chmod(0o755)
        self.assertEqual(self.since(second), ("src/d/f.py",))

    def test_warning_of_the_committed_difference_returns_none(self) -> None:
        """基準版の ID と同じ名前のブランチがあると、`git diff --cached` だけが警告を書く。"""
        git(self.top, "update-ref", f"refs/heads/{self.first}", self.first)
        self.assertIsNone(self.since())

    def test_newline_conversion_does_not_fail(self) -> None:
        """改行コードの変換の設定があっても、`-c core.safecrlf=false` により差分を求められる。"""
        cases = {
            "autocrlf": ("[core]\n\tautocrlf = true\n", ""),
            "eol": ("", "*.txt text eol=crlf\n"),
            "safecrlf": ("[core]\n\tautocrlf = true\n\tsafecrlf = true\n", ""),
            "safecrlf と eol": ("[core]\n\tsafecrlf = true\n", "*.txt text eol=crlf\n"),
            "autocrlf input": ("[core]\n\tautocrlf = input\n\tsafecrlf = true\n", ""),
        }
        user_config = self.tmp / "gitconfig"
        user_config.write_text("", encoding="utf-8")
        with mock.patch.dict(os.environ, {"GIT_CONFIG_GLOBAL": str(user_config), "GIT_CONFIG_NOSYSTEM": "1"}):
            for name, (config, attributes) in cases.items():
                with self.subTest(name=name):
                    user_config.write_text("", encoding="utf-8")
                    put(self.top, ".gitattributes", attributes)
                    put(self.root, "src/a.txt", "1\n")
                    put(self.root, "src/b.txt", "1\n")
                    base = commit(self.top, ".gitattributes", "作業/ws/src/a.txt", "作業/ws/src/b.txt")
                    user_config.write_text(config, encoding="utf-8")
                    put(self.root, "src/a.txt", "2\n")
                    put(self.root, "src/b.txt", "2\r\n" if "input" in name else "1\n")
                    os.utime(self.root / "src/b.txt", (1, 1))
                    try:
                        messages = gitutil.run_git_with_messages(self.root, *UNSTAGED)[1]
                    except gitutil.GitFailed as error:
                        messages = str(error)
                    self.assertTrue(messages, "警告が出ない入力では、確かめたことにならない")
                    expected = ("src/a.txt", "src/b.txt") if "input" in name else ("src/a.txt",)
                    self.assertEqual(self.since(base), expected)

    def test_untracked_directory_with_another_repository(self) -> None:
        inner = self.root / "src" / "vendor"
        inner.mkdir()
        git(inner, "init", "-q")
        put(inner, "x.py", "1")
        self.assertEqual(self.since(), ("src/vendor/",))
        # 後から置いた設定では、入れ子のワークスペースとして除かない
        put(inner, ".spec/bitz.yaml", BITZ_YAML)
        self.assertEqual(self.since(), ("src/vendor/",))

    def test_nested_workspace_must_be_in_both_versions(self) -> None:
        config = put(self.root, "sandbox/x/.spec/bitz.yaml", BITZ_YAML)
        put(self.root, "sandbox/x/in/.spec/bitz.yaml", BITZ_YAML)
        put(self.root, "sandbox/x/a.py", "1\n")
        second = commit(self.top, "作業/ws/sandbox")
        put(self.root, "sandbox/x/a.py", "2\n")
        put(self.root, "sandbox/x/in/b.py", "1\n")
        found = ChangeSets(self.root, SCHEMAS).since(second)
        assert found is not None
        self.assertEqual(found.paths, ())
        # 除いたパスは、最も内側のルートと合わせて残す
        self.assertEqual(found.nested, (("sandbox/x/a.py", "sandbox/x"), ("sandbox/x/in/b.py", "sandbox/x/in")))
        # 作業ツリーにだけある（その前のコミットから見る）場合と、コミットの木にだけある場合は、除かない
        self.assertIn("sandbox/x/a.py", self.since(self.first) or ())
        config.unlink()
        self.assertEqual(self.since(second), ("sandbox/x/.spec/bitz.yaml", "sandbox/x/a.py"))

    def test_nested_workspace_through_a_symbolic_link_is_not_excluded(self) -> None:
        put(self.tmp, "elsewhere/.spec/bitz.yaml", BITZ_YAML)
        os.symlink(self.tmp / "elsewhere", self.root / "link")
        self.assertEqual(self.since(), ("link",))

    def test_unresolvable_commits(self) -> None:
        tree = git(self.top, "rev-parse", f"{self.first}^{{tree}}")
        for value in ("f" * 40, "f" * 64, tree, "HEAD", "", "--output=x", self.first + "\n", self.first[:12]):
            with self.subTest(value=value):
                self.assertIsNone(self.since(value))

    def test_shallow_clone(self) -> None:
        put(self.root, "src/b.py", "2\n")
        second = commit(self.top, "作業/ws/src/b.py")
        clone = self.tmp / "clone"
        git(self.tmp, "clone", "-q", "--depth", "1", f"file://{self.top}", str(clone))
        changes = ChangeSets(clone / "作業" / "ws", SCHEMAS)
        self.assertIsNone(changes.since(self.first))
        found = changes.since(second)
        self.assertEqual(found.paths if found is not None else None, ())
        versions = CommitVersions(clone / "作業" / "ws", DocumentParser())
        self.assertIsNone(versions.at(self.first))
        self.assertIsNotNone(versions.at(second))

    def partial_clone(self, blob_filter: str) -> Path:
        git(self.top, "config", "uploadpack.allowFilter", "true")
        git(self.top, "config", "uploadpack.allowAnySHA1InWant", "true")
        clone = self.tmp / "partial"
        git(self.tmp, "clone", "-q", "--no-checkout", f"--filter={blob_filter}", f"file://{self.top}", str(clone))
        return clone

    def missing(self, clone: Path) -> list[str]:
        lines = git(clone, "rev-list", "--objects", "--all", "--missing=print").splitlines()
        return sorted(line for line in lines if line.startswith("?"))

    def test_blobless_clone_needs_no_fetch(self) -> None:
        put(self.root, "src/b.py", "1つ目のコミットだけにある内容\n")
        first = commit(self.top, "作業/ws/src/b.py")
        put(self.root, "src/b.py", "2\n")
        second = commit(self.top, "作業/ws/src/b.py")
        clone = self.partial_clone("blob:none")
        git(clone, "checkout", "-q")
        before = self.missing(clone)
        self.assertTrue(before)  # first の src/b.py の内容は欠けている
        put(clone, "作業/ws/src/試験.py", "2\n")
        changes = ChangeSets(clone / "作業" / "ws", SCHEMAS)
        # 内容を読まないので、欠けたブロブがあっても求められる
        for commit_id, expected in ((first, ("src/b.py", "src/試験.py")), (second, ("src/試験.py",))):
            found = changes.since(commit_id)
            self.assertEqual(found.paths if found is not None else None, expected)
        self.assertEqual(self.missing(clone), before)

    def test_treeless_clone_does_not_fetch(self) -> None:
        put(self.root, "src/b.py", "2\n")
        commit(self.top, "作業/ws/src/b.py")
        clone = self.partial_clone("tree:0")
        git(clone, "checkout", "-q")
        before = self.missing(clone)
        self.assertTrue(before)
        # 1つ目のコミットの木を取りに行く必要があるので、求められない
        self.assertIsNone(ChangeSets(clone / "作業" / "ws", SCHEMAS).since(self.first))
        self.assertEqual(self.missing(clone), before)
        # 取得を禁じなければ、同じ Git のコマンドは取りに行く（対照）
        git(clone, "diff", "--cached", "--name-only", self.first, "--")
        self.assertNotEqual(self.missing(clone), before)

    def test_outside_a_repository(self) -> None:
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(self.tmp)}):
            put(self.tmp, "plain/a", "x")
            self.assertIsNone(ChangeSets(self.tmp / "plain", SCHEMAS).since(self.first))

    def test_worktree_side_is_computed_once(self) -> None:
        put(self.root, "src/b.py", "2\n")
        second = commit(self.top, "作業/ws/src/b.py")
        calls: list[str] = []
        original = gitutil.run_git_with_messages

        def counted(cwd: Path, *args: str, stdin: bytes | None = None) -> tuple[bytes, str]:
            calls.append(" ".join(arg for arg in args if arg in ("diff", "--cached", "ls-files", "ls-tree", "--show-prefix")))
            return original(cwd, *args, stdin=stdin)

        with mock.patch.object(gitutil, "run_git_with_messages", counted):
            changes = ChangeSets(self.root, SCHEMAS)
            for _ in range(3):
                changes.since(self.first)
                changes.since(second)
        self.assertEqual(
            calls,
            [
                "diff",
                "ls-files",
                "--show-prefix",
                "diff --cached",
                "diff --cached",  # 入れ子のワークスペースの候補がなければ、木の一覧を読まない
            ],
        )


class Records(unittest.TestCase):
    """記録の JSON の読み方（08 §3）。"""

    COMMIT = "0123456789abcdef0123456789abcdef01234567"

    def setUp(self) -> None:
        self.root = Path(tempfile.mkdtemp(prefix="bitz-sdd-unit-"))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)

    def read(self, limit: int = SCHEMAS.record_max_bytes) -> dict[str, Any]:
        return read_json_record(self.root, ("a", "r.json"), limit)

    def test_size_limit(self) -> None:
        limit = SCHEMAS.record_max_bytes
        self.assertEqual(limit, 1024 * 1024)
        body = b'{"a": 1}'
        put(self.root, "a/r.json", body + b" " * (limit - len(body)))
        self.assertEqual(self.read(), {"a": 1})
        put(self.root, "a/r.json", body + b" " * (limit - len(body) + 1))
        with self.assertRaises(RecordInvalid):
            self.read()

    def test_invalid_json(self) -> None:
        cases = {
            "BOM": b"\xef\xbb\xbf{}",
            "UTF-8 でない": b'{"a": "\xff"}',
            "UTF-16": '{"a": 1}'.encode("utf-16"),
            "重複したキー": b'{"a": 1, "a": 1}',
            "入れ子の重複したキー": b'{"x": [{"a": 1, "\\u0061": 2}]}',
            "配列": b"[]",
            "NaN": b'{"a": NaN}',
            "Infinity": b'{"a": -Infinity}',
            "後に続く文字": b"{} {}",
            "空": b"",
            "深い入れ子": b'{"a": ' + b"[" * 200_000 + b"]" * 200_000 + b"}",
            "桁の多い整数": b'{"a": ' + b"9" * 10_000 + b"}",
        }
        for name, data in cases.items():
            with self.subTest(name=name):
                put(self.root, "a/r.json", data)
                with self.assertRaises(RecordInvalid):
                    self.read()

    def test_file_kinds(self) -> None:
        with self.assertRaises(RecordMissing):
            self.read()
        put(self.root, "real/r.json", "{}")
        os.symlink("real", self.root / "a")  # 途中のシンボリックリンク
        with self.assertRaises(RecordInvalid):
            self.read()
        (self.root / "a").unlink()
        (self.root / "a").mkdir()
        os.symlink("../real/r.json", self.root / "a/r.json")
        with self.assertRaises(RecordInvalid):
            self.read()
        (self.root / "a/r.json").unlink()
        os.mkfifo(self.root / "a/r.json")  # 開いても止まらない
        with self.assertRaises(RecordInvalid):
            self.read()
        (self.root / "a/r.json").unlink()
        (self.root / "a/r.json").mkdir()
        with self.assertRaises(RecordInvalid):
            self.read()

    def test_evidence_sources_never_raise(self) -> None:
        put(self.root, "e/証拠.txt", "x")
        put(self.root, "a%20b#c?d", "x")
        os.symlink("e", self.root / "link")
        digest = hashlib.sha256(b"x").hexdigest()
        reader = RecordReader(self.root, SCHEMAS)
        for source, expected in (
            ("e/証拠.txt", True),
            ("./e/../e//証拠.txt", True),
            ("a%20b#c?d", True),
            ("a b#c?d", False),
            ("e", False),
            (".", False),
            ("..", False),
            (f"../{self.root.name}/e/証拠.txt", False),
            ("link/証拠.txt", False),
            ("/etc/hostname", False),
            ("file:e/証拠.txt", False),
            ("e\0", False),
            ("e/証拠.txt\0", False),
            ("\ud800", False),
            ("x" * 5000, False),
            ("e/証拠.txt/x", False),
        ):
            with self.subTest(source=source):
                self.assertEqual(reader.evidence_file_matches(source, digest), expected)
        self.assertFalse(reader.evidence_file_matches("e/証拠.txt", digest + "\n"))

    def test_verify_record_conditions(self) -> None:
        good = observation(self.COMMIT)
        raw = good["rawResult"]
        cases: dict[str, tuple[dict[str, Any], tuple[bool, bool] | None]] = {
            "通過": (good, (True, True)),
            "警告つきの通過": (observation(self.COMMIT, status="passed_with_warnings"), (True, True)),
            "状態が null": (observation(self.COMMIT, status=None), (True, False)),
            "rawResult の status がない": (
                {**observation(self.COMMIT, status=None), "rawResult": {k: v for k, v in raw.items() if k != "status"}},
                None,
            ),
            "dirty": ({**good, "rawResult": {**raw, "revision": {"commit": self.COMMIT, "dirty": True}}}, (False, True)),
            "dirty が数": ({**good, "rawResult": {**raw, "revision": {"commit": self.COMMIT, "dirty": 0}}}, None),
            "revision の余分なキー": (
                {**good, "rawResult": {**raw, "revision": {"commit": self.COMMIT, "dirty": False, "base": None}}},
                None,
            ),
            "revision が別のコミット": ({**good, "rawResult": {**raw, "revision": {"commit": "a" * 40, "dirty": False}}}, None),
            "rawResult が null": ({**good, "rawResult": None}, None),
            "通過なのに exitCode が1": ({**good, "exitCode": 1}, None),
            "失敗で exitCode が1": ({**observation(self.COMMIT, status="failed"), "exitCode": 1}, (True, False)),
            "失敗で exitCode が0": (observation(self.COMMIT, status="failed"), (True, False)),
            "argv の部分一致": ({**good, "argv": ["bitz", "verify", "TASK-0011"]}, None),
            "subjectCommit が null": ({**good, "subjectCommit": None}, None),
            "余分なキー": ({**good, "extra": 1}, None),
        }
        for name, (value, expected) in cases.items():
            with self.subTest(name=name):
                put(self.root, record_path(self.COMMIT), json.dumps(value))
                found = RecordReader(self.root, SCHEMAS).verify_records("TASK-001")
                actual = [(record.accepted, record.passed) for record in found.records]
                self.assertEqual(actual, [expected] if expected is not None else [])
                self.assertEqual(len(found.problems), 0 if expected is not None else 1)
                if expected is None:
                    self.assertIn(record_path(self.COMMIT), found.problems[0])

    def test_other_roles_are_ignored_only_when_valid(self) -> None:
        for change, problems in (({}, 0), ({"exitCode": 1}, 1), ({"argv": ["x"]}, 1)):
            with self.subTest(change=change):
                put(self.root, record_path(self.COMMIT), json.dumps(observation(self.COMMIT, role="expected_negative", **change)))
                found = RecordReader(self.root, SCHEMAS).verify_records("TASK-001")
                self.assertEqual((found.records, len(found.problems)), ([], problems))

    def test_other_names_are_ignored_silently(self) -> None:
        for name in (f"verify-{self.COMMIT[:39]}.json", f"verify-{self.COMMIT.upper()}.json", "README.md", f"verify-{self.COMMIT}.json.bak"):
            put(self.root, f".spec/extensions/bitz-sdd/TASK-001/observations/{name}", "{")
        found = RecordReader(self.root, SCHEMAS).verify_records("TASK-001")
        self.assertEqual((found.records, found.problems), ([], []))


class PlanCase(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        self.fake = make_fake_core(self.ws.tmp)
        self.ws.git("init", "-q")
        self.ws.write("src/a.py", "1\n")

    def commit(self) -> str:
        self.ws.commit_all("c")
        return self.ws.git("rev-parse", "HEAD").strip()

    def status(self, plan_id: str = "PLAN-001", schemas: Schemas | None = None, command: str = "status") -> dict[str, Any]:
        code, out, err = run_cli(["plan", command, plan_id, "--format", "json"], self.ws.root, self.fake, schemas)
        self.assertEqual(code, 0, out + err)
        result = json.loads(out)
        validator = SCHEMAS.plan_status_validator if command == "status" else SCHEMAS.plan_next_validator
        self.assertEqual([error.message for error in validator.iter_errors(result)], [])
        return result

    def results(self, **options: Any) -> list[str]:
        return [item["result"] for item in self.status(**options)["phases"][0]["conditions"]]

    def lint_codes(self, schemas: Schemas | None = None) -> list[str]:
        _, out, _ = run_cli(["lint", "--format", "json"], self.ws.root, self.fake, schemas)
        return [code for code, _, _ in codes(json.loads(out))]


class PlanCommand(PlanCase):
    def test_untracked_repository_under_the_changes_makes_a_record_stale(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[src/vendor/x.py]"))
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first)))
        self.assertEqual(self.results(), ["passed"])
        inner = self.ws.root / "src" / "vendor"
        inner.mkdir()
        git(inner, "init", "-q")
        put(inner, "y.py", "1")
        self.assertEqual(self.results(), ["stale"])

    @unittest.skipIf(IS_ROOT, "root は中を調べられる")
    def test_unreadable_tracked_directory_makes_verify_unknown_and_check_changes_null(self) -> None:
        """追跡中の変更を含むディレクトリの中を調べられないとき、verify は unknown、checkChanges は null になる。"""
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[src/]"))
        self.ws.write("src/d/f.py", "1\n")
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first)))
        before = self.status()["phases"][0]
        self.assertEqual(before["conditions"][0]["result"], "passed")
        self.assertEqual(before["checkChanges"], [])

        self.ws.write("src/d/f.py", "2\n")
        directory = self.ws.root / "src" / "d"
        directory.chmod(0o600)
        try:
            self.assertIsNone(ChangeSets(self.ws.root, SCHEMAS).since(first))
            unreadable = self.status()["phases"][0]
            self.assertEqual(unreadable["conditions"][0]["result"], "unknown")
            self.assertIsNone(unreadable["checkChanges"])
        finally:
            directory.chmod(0o755)

        restored_changes = ChangeSets(self.ws.root, SCHEMAS).since(first)
        assert restored_changes is not None
        self.assertEqual(restored_changes.paths, ("src/d/f.py",))
        restored = self.status()["phases"][0]
        self.assertEqual(restored["conditions"][0]["result"], "stale")
        self.assertEqual(restored["checkChanges"], [])

    def test_oversized_record_is_ignored_with_a_reason(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/tasks/TASK-001.md", task_text())
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first, stderr="x" * SCHEMAS.record_max_bytes)))
        condition = self.status()["phases"][0]["conditions"][0]
        self.assertEqual(condition["result"], "unknown")
        self.assertTrue(any(record_path(first) in reason for reason in condition["reasons"]), condition["reasons"])

    def test_untracked_protected_directory_is_a_check_change(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[.github/workflows/ci.yml]"))
        self.commit()
        inner = self.ws.root / ".github"
        inner.mkdir()
        git(inner, "init", "-q")
        put(inner, "workflows/ci.yml", "x")
        self.assertEqual(self.status()["phases"][0]["checkChanges"], [{"task": "TASK-001", "path": ".github/"}])
        self.assertIn("PLAN-CHECK-CHANGED", self.lint_codes())

    def test_check_changes_include_the_document_of_the_task_itself(self) -> None:
        """記録の古さは TASK 自身の文書を数えないが、検査の変更では除かない（08 §2.2、§6.2）。"""
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/extensions/bitz-sdd.yaml", 'schemaVersion: "1.0"\nprotectedChecks: {paths: [.spec/tasks/]}\n')
        path = ".spec/tasks/TASK-001.md"
        self.ws.write(path, task_text(changes="[.spec/tasks/]"))
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first)))
        self.ws.write(path, task_text(changes="[.spec/tasks/]") + "追記\n")
        phase = self.status()["phases"][0]
        self.assertEqual(phase["conditions"][0]["result"], "passed")
        self.assertEqual(phase["checkChanges"], [{"task": "TASK-001", "path": path}])

    def write_quality_records(self, first: str) -> dict[str, Any]:
        self.ws.write(record_path(first), json.dumps(observation(first)))
        base = ".spec/extensions/bitz-quality/TASK-001"
        self.ws.write(f"{base}/plan.json", json.dumps(quality_plan(("E1", "required"))))
        evidence = {"evidenceId": "E1", "source": "src/a.py", "sha256": hashlib.sha256(b"1\n").hexdigest(), "subjectCommit": first}
        review = quality_review([evidence])
        self.ws.write(f"{base}/review.json", json.dumps(review))
        return review

    def test_quality_review_requires_a_different_run(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - quality: {scope: phase}\n"))
        self.ws.write(".spec/tasks/TASK-001.md", task_text().replace("x-risk: Q1", "x-risk: Q2"))
        review = self.write_quality_records(self.commit())
        self.assertEqual(self.results(), ["passed"])
        review["independence"]["reviewRunId"] = review["independence"]["implementationRunId"]
        self.ws.write(".spec/extensions/bitz-quality/TASK-001/review.json", json.dumps(review))
        self.assertEqual(self.results(), ["failed"])

    def test_addresses_change_invalidates_verify_and_quality_evidence(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY + "      - quality: {scope: phase}\n"))
        path = ".spec/tasks/TASK-001.md"
        task = task_text(extra="relations: {addresses: [REQ-001:AC-01, REQ-001:AC-02]}\n").replace("x-risk: Q1", "x-risk: Q2")
        self.ws.write(path, task)
        self.write_quality_records(self.commit())
        for addresses, expected in (
            ("REQ-001:AC-02, REQ-001:AC-01", "passed"),
            ("REQ-001:AC-01", "stale"),
            ("REQ-001:AC-01, REQ-001:AC-03", "stale"),
            ("REQ-001:AC-01, REQ-001:AC-02, REQ-001:AC-03", "stale"),
        ):
            with self.subTest(addresses=addresses):
                self.ws.write(path, task.replace("REQ-001:AC-01, REQ-001:AC-02", addresses))
                self.assertEqual(self.results(), [expected, expected])
        # verify を採り直しても、古い検証対象のままの品質の証拠は使えない。
        second = self.commit()
        self.ws.write(record_path(second), json.dumps(observation(second)))
        self.assertEqual(self.results(), ["passed", "stale"])

    def test_evidence_with_strange_sources(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - quality: {scope: phase}\n"))
        self.ws.write(".spec/tasks/TASK-001.md", task_text().replace("x-risk: Q1", "x-risk: Q2"))
        self.ws.write("e.txt", "x")
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first)))
        base = ".spec/extensions/bitz-quality/TASK-001"
        digest = hashlib.sha256(b"x").hexdigest()
        self.ws.write(f"{base}/plan.json", json.dumps(quality_plan(("E1", "required"), ("E2", "recommended"))))
        bad = [
            {"evidenceId": "E1", "source": source, "sha256": digest, "subjectCommit": first}
            for source in ("e.txt\0", "\ud800", "../e.txt", "C:e.txt", "x" * 9000)
        ]
        self.ws.write(f"{base}/review.json", json.dumps(quality_review(bad)))
        self.assertEqual(self.results(), ["failed"])
        good = {"evidenceId": "E1", "source": "./e.txt", "sha256": digest, "subjectCommit": first}
        self.ws.write(f"{base}/review.json", json.dumps(quality_review([*bad, good])))
        self.assertEqual(self.results(), ["passed"])

    def test_core_and_lint_run_once_in_one_process(self) -> None:
        """lint は plan status から自分の実行体を起動し直さない。check と doctor も1回ずつである。"""
        record = self.ws.tmp / "calls.jsonl"
        self.fake = make_fake_core(self.ws.tmp, record=record)
        self.ws.write(
            ".spec/plans/PLAN-001.md",
            plan_text("      - check: clean\n      - lint: clean\n" + VERIFY + "      - quality: {scope: phase}\n", passed=True),
        )
        self.ws.write(".spec/tasks/TASK-001.md", task_text())
        started: list[str] = []
        original = subprocess.run

        def traced(argv: list[str], *args: Any, **kwargs: Any) -> Any:
            started.append(Path(argv[0]).name)
            return original(argv, *args, **kwargs)

        with mock.patch("subprocess.run", traced):
            self.assertEqual(self.results(), ["passed", "passed", "unknown", "unknown"])
        commands = [json.loads(line)["argv"][0] for line in record.read_text(encoding="utf-8").splitlines()]
        self.assertEqual(commands, ["doctor", "check"])
        self.assertEqual(set(started), {Path(sys.executable).name, "git"})

    def test_git_launches_do_not_grow_with_tasks_on_the_same_commit(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        for number in range(1, 31):
            self.ws.write(f".spec/tasks/TASK-{number:03d}.md", task_text(f"TASK-{number:03d}", changes=f"[src/{number}.py]"))
        first = self.commit()

        def launches() -> int:
            calls: list[tuple[str, ...]] = []
            original = gitutil.run_git_with_messages

            def counted(cwd: Path, *args: str, stdin: bytes | None = None) -> tuple[bytes, str]:
                calls.append(args)
                return original(cwd, *args, stdin=stdin)

            with mock.patch.object(gitutil, "run_git_with_messages", counted):
                self.assertEqual(self.results(), ["unknown" if not written else "passed"])
            return len(calls)

        written: list[int] = []
        without = launches()
        for number in range(1, 31):
            task_id = f"TASK-{number:03d}"
            self.ws.write(record_path(first, task_id), json.dumps(observation(first, task_id)))
            written.append(number)
        self.assertLessEqual(launches() - without, 6)

    def test_regression_in_lint_does_not_need_check_or_lint_results(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - tasks: done\n      - check: clean\n      - lint: clean\n", passed=True))
        self.ws.write(".spec/tasks/TASK-001.md", task_text())
        self.assertIn("PLAN-REGRESSION", self.lint_codes())

    def test_results_do_not_depend_on_hash_seed(self) -> None:
        tasks = [f"TASK-{number:03d}" for number in range(1, 9)]
        addresses = "relations:\n  addresses: [REQ-002:AC-01, REQ-001]\n"
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY + "      - quality: {scope: phase}\n      - review: {scope: phase}\n"))
        for task_id in tasks:
            self.ws.write(f".spec/tasks/{task_id}.md", task_text(task_id, changes="[tests/, src/, .github/]", extra=addresses))
        for number in (1, 2):
            self.ws.write(
                f".spec/requirements/REQ-00{number}.md",
                f"---\nid: REQ-00{number}\nstatus: approved\nimplements: [src/]\ntests:\n  - {{path: tests/t{number}.py}}\n  - {{path: tests/u{number}.py}}\n---\n",
            )
        first = self.commit()
        for task_id in tasks:
            self.ws.write(record_path(first, task_id), json.dumps(observation(first, task_id)))
            self.ws.write(record_path("b" * 40, task_id), "{")
        for number in (1, 2):
            self.ws.write(f"tests/t{number}.py", "x")
            self.ws.write(f"tests/u{number}.py", "x")
        self.ws.write(".github/workflows/z.yml", "x")
        self.ws.write(".github/workflows/a.yml", "x")
        outputs = set()
        for seed in ("0", "1", "12345", "random"):
            for command in ("status", "next"):
                env = {**os.environ, "PYTHONHASHSEED": seed, "BITZ_SDD_CORE": self.fake}
                done = subprocess.run(
                    [sys.executable, "-m", "bitz_sdd", "plan", command, "PLAN-001", "--format", "json"],
                    cwd=self.ws.root,
                    env=env,
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(done.returncode, 0, done.stderr.decode())
                outputs.add((command, done.stdout))
        self.assertEqual(len(outputs), 2)
        phase = json.loads(next(out for command, out in outputs if command == "status"))["phases"][0]
        self.assertEqual([item["result"] for item in phase["conditions"]], ["stale", "stale", "passed"])
        paths = [".github/workflows/a.yml", ".github/workflows/z.yml", "tests/t1.py", "tests/t2.py", "tests/u1.py", "tests/u2.py"]
        self.assertEqual(phase["checkChanges"], [{"task": task, "path": path} for task in tasks for path in paths])

    def test_text_format(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY + "      - review: {scope: phase}\n"))
        self.ws.write(".spec/tasks/TASK-001.md", task_text())
        code, out, _ = run_cli(["plan", "status", "PLAN-001"], self.ws.root, self.fake)
        self.assertEqual(code, 0)
        for part in ("PLAN-001（active）", "今の段階: P1", "TASK TASK-001: 未着手", "条件 verify: unknown", "着手できる TASK: TASK-001"):
            self.assertIn(part, out)
        code, out, _ = run_cli(["plan", "next", "PLAN-009"], self.ws.root, self.fake)
        self.assertEqual(code, 3)
        self.assertIn("EXT-PLAN-UNAVAILABLE", out)


class NextTasks(PlanCase):
    """着手できる TASK がない理由と、次に行うこと（08 §8.2）。"""

    EXIT = "      - tasks: done\n"

    def setUp(self) -> None:
        super().setUp()
        self.plan()

    def plan(self, **options: Any) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(self.EXIT, **options))

    def task(self, number: int, status: str = "open", *requires: str, place: str = "x-phase: P1") -> None:
        relations = f"relations:\n  requires: [{', '.join(requires)}]\n" if requires else ""
        text = task_text(f"TASK-{number:03d}", extra=relations).replace("status: open", f"status: {status}").replace("x-phase: P1", place)
        self.ws.write(f".spec/tasks/TASK-{number:03d}.md", text)

    def next(self, *, code: int = 0) -> tuple[dict[str, Any], str]:
        """JSON の結果と、text の形。"""
        argv = ["plan", "next", "PLAN-001"]
        found, out, err = run_cli([*argv, "--format", "json"], self.ws.root, self.fake)
        self.assertEqual(found, code, out + err)
        result = json.loads(out)
        self.assertEqual([error.message for error in SCHEMAS.plan_next_validator.iter_errors(result)], [])
        found, text, _ = run_cli(argv, self.ws.root, self.fake)
        self.assertEqual(found, code)
        return result, text

    def rows(self, result: dict[str, Any]) -> list[tuple[str, str, list[tuple[str, str | None]]]]:
        return [(row["id"], row["reason"], [(item["id"], item["status"]) for item in row["requires"]]) for row in result["otherTasks"]]

    def test_the_schema_lists_the_reasons(self) -> None:
        """理由の値と並びは、スキーマの一覧と同じである。"""
        properties = SCHEMAS.plan_status["$defs"]["planNext"]["properties"]
        reasons = [
            plan_status.CORE_CHECK_FAILED,
            plan_status.PLAN_NOT_ACTIVE,
            plan_status.ALL_PHASES_PASSED,
            plan_status.NO_TASKS,
            plan_status.TASKS_DONE,
            plan_status.TASKS_CLOSED,
            plan_status.TASKS_WAITING,
        ]
        self.assertEqual([*reasons, None], properties["nextTasksReason"]["enum"])
        self.assertEqual(list(GUIDES), reasons)
        others = [plan_status.INVALID_EXTENSION, plan_status.PHASE_UNKNOWN, *SCHEMAS.closed_task_statuses, plan_status.REQUIRES_OPEN]
        self.assertEqual(set(others), set(properties["otherTasks"]["items"]["properties"]["reason"]["enum"]))

    def test_first_three_reasons_hide_the_tasks(self) -> None:
        """先の理由に当たれば、後の理由に当たっても、それを返す。"""
        self.task(1, "done")
        self.plan(status="draft", passed=True)
        make_fake_core(self.ws.tmp, check={"status": "failed"})
        result, text = self.next(code=1)
        self.assertEqual((result["status"], result["nextTasksReason"], result["otherTasks"]), ("failed", "core-check-failed", []))
        self.assertIn("check --full の診断を直す", text)
        self.assertIn("--base", text)
        make_fake_core(self.ws.tmp)
        result, text = self.next()
        self.assertEqual((result["nextTasksReason"], result["otherTasks"]), ("plan-not-active", []))
        self.assertIn("PLAN の status が draft である", text)
        self.plan(passed=True)
        result, text = self.next()
        self.assertEqual((result["nextTasksReason"], result["currentPhase"], result["otherTasks"]), ("all-phases-passed", None, []))
        self.assertIn("すべての段階の通過を記録した", text)

    def test_no_tasks(self) -> None:
        result, text = self.next()
        self.assertEqual((result["nextTasksReason"], self.rows(result)), ("no-tasks", []))
        self.assertIn("今の段階の TASK がない", text)
        # 段階に結び付けられない TASK だけでは、段階の TASK は0件のまま
        self.task(1, place="x-phase: P9")
        self.task(2, "done", place="x-phase: 1")
        result, text = self.next()
        self.assertEqual((result["nextTasksReason"], self.rows(result)), ("no-tasks", [("TASK-001", "phase-unknown", []), ("TASK-002", "invalid-extension", [])]))
        self.assertIn("x-phase の段階が PLAN にない", text)
        self.assertIn("TASK-EXT-INVALID", text)

    def test_tasks_done(self) -> None:
        self.task(1, "done")
        self.task(2, "done")
        result, text = self.next()
        self.assertEqual((result["nextTasksReason"], self.rows(result)), ("tasks-done", [("TASK-001", "done", []), ("TASK-002", "done", [])]))
        self.assertLess(text.index("plan status PLAN-001 で条件を見て"), text.index("plan pass PLAN-001 P1 の下見"))

    def test_tasks_closed(self) -> None:
        self.task(1, "done")
        for name, arguments, expected in (
            ("取りやめた TASK", {"status": "cancelled"}, "cancelled"),
            ("誤りのある TASK", {"place": "x-phase: P1\nx-risk-downgrade: x"}, "invalid-extension"),
            ("段階のない TASK", {"status": "cancelled", "place": "x-phase: P9"}, "phase-unknown"),
        ):
            with self.subTest(name=name):
                self.task(2, **arguments)
                result, text = self.next()
                self.assertEqual((result["nextTasksReason"], self.rows(result)), ("tasks-closed", [("TASK-001", "done", []), ("TASK-002", expected, [])]))
                self.assertIn("取りやめた TASK は x-plan と x-phase を消して段階から外し", text)
                self.assertIn("結び付けられない TASK は直す", text)

    def test_tasks_waiting(self) -> None:
        """先行する TASK は、終わったといえないものだけを、重複なしで ID の順に示す。"""
        self.task(1, "open", "TASK-010", "REQ-001", "TASK-009", "TASK-008", "TASK-007", "TASK-010")
        outside = "---\nid: TASK-{}\nstatus: {}\n---\n\n# TASK-{}\n"
        for identifier, status in (("010", "open"), ("008", "cancelled"), ("007", "done")):
            self.ws.write(f".spec/tasks/TASK-{identifier}.md", outside.format(identifier, status, identifier))
        result, text = self.next()
        pending = [("TASK-008", "cancelled"), ("TASK-009", None), ("TASK-010", "open")]
        self.assertEqual((result["nextTasksReason"], self.rows(result)), ("tasks-waiting", [("TASK-001", "requires-open", pending)]))
        self.assertIn("TASK-008（cancelled）、TASK-009（文書が決まらない）、TASK-010（open）", text)
        self.assertIn("取りやめた TASK は待っても終わらないので、relations.requires を見直す", text)
        self.assertIn("文書がちょうど1つに決まらない TASK は待っても終わらないので", text)
        self.task(1, "open", "TASK-010")
        self.assertNotIn("待っても終わらない", self.next()[1])

    def test_other_tasks_beside_the_next_tasks(self) -> None:
        self.task(1, "done")
        self.task(2, "open", "TASK-001")
        self.task(3, "open", "TASK-002")
        self.task(4, "cancelled")
        self.task(5, place="x-phase: P9")
        result, text = self.next()
        self.assertEqual(result["nextTasks"], [{"id": "TASK-002", "path": ".spec/tasks/TASK-002.md"}])
        self.assertIsNone(result["nextTasksReason"])
        rows = [("TASK-001", "done", []), ("TASK-003", "requires-open", [("TASK-002", "open")]), ("TASK-004", "cancelled", []), ("TASK-005", "phase-unknown", [])]
        self.assertEqual(self.rows(result), rows)
        self.assertNotIn("理由:", text)
        self.assertIn("先行する TASK が終わっていない: TASK-002（open）", text)

    def test_core_check_failure_is_the_only_reason_to_fail(self) -> None:
        """lint のほかの error では、終了コードを1にしない。"""
        self.task(1, place="x-phase: 1")
        for check, code in (({"status": "passed_with_warnings"}, 0), ({"status": "blocked"}, 1)):
            with self.subTest(check=check):
                make_fake_core(self.ws.tmp, check=check)
                self.next(code=code)
                found, out, _ = run_cli(["plan", "status", "PLAN-001", "--format", "json"], self.ws.root, self.fake)
                result = json.loads(out)
                self.assertEqual([error.message for error in SCHEMAS.plan_status_validator.iter_errors(result)], [])
                self.assertEqual((found, result["status"]), (code, "failed" if code else "passed"))
                self.assertIn("error", [item["severity"] for item in result["diagnostics"]])
                self.assertEqual(len(result["phases"]), 1)  # 評価できた内容は出す
                _, text, _ = run_cli(["plan", "status", "PLAN-001"], self.ws.root, self.fake)
                self.assertEqual("評価が欠けている" in text, bool(code))


class UnreadableBase(PlanCase):
    """リビジョンは解決できるが、基準版の一覧か文書の内容を読めない部分クローン（01 §9、08 §6.2）。"""

    def setUp(self) -> None:
        super().setUp()
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - tasks: done\n"))
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[.github/]"))
        self.ws.write(".spec/notes/NOTE-001.md", note_text(status="abandoned", extra_frontmatter="abandoned_reason: r\n"))
        self.ws.write(".github/workflows/ci.yml", "1\n")
        self.first = self.commit()
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - tasks: done\n      - lint: clean\n"))
        self.ws.write(".spec/notes/NOTE-001.md", note_text())
        self.ws.write(".github/workflows/ci.yml", "2\n")
        self.commit()
        self.ws.git("config", "uploadpack.allowFilter", "true")
        self.ws.git("config", "uploadpack.allowAnySHA1InWant", "true")

    def clone(self, *options: str) -> Path:
        """2つ目のコミットを取り出した後に、HEAD だけを1つ目のコミットへ戻したクローン（既定の基準版が1つ目になる）。"""
        target = self.ws.tmp / "clone"
        git(self.ws.tmp, "clone", "-q", *options, f"file://{self.ws.root}", str(target))
        git(target, "update-ref", "HEAD", self.first)
        return target

    def missing(self, clone: Path) -> list[str]:
        lines = git(clone, "rev-list", "--objects", "--all", "--missing=print").splitlines()
        return sorted(line for line in lines if line.startswith("?"))

    def run_both(self, clone: Path, *base: str) -> tuple[list[tuple[str, str | None, int | None]], dict[str, Any]]:
        _, out, _ = run_cli(["lint", "--format", "json", *base], clone, self.fake)
        code, status, _ = run_cli(["plan", "status", "PLAN-001", "--format", "json", *base], clone, self.fake)
        self.assertEqual(code, 0)
        return codes(json.loads(out)), json.loads(status)

    BASE_CODES = {"NOTE-TRANSITION", "PLAN-CHECK-CHANGED", "EXT-BASE-UNAVAILABLE"}

    def test_full_clone_is_the_control(self) -> None:
        clone = self.clone()
        for base in ((), ("--base", self.first)):
            with self.subTest(base=base):
                found, status = self.run_both(clone, *base)
                self.assertEqual({code for code, _, _ in found} & self.BASE_CODES, {"NOTE-TRANSITION", "PLAN-CHECK-CHANGED"})
                phase = status["phases"][0]
                self.assertEqual(phase["checkChanges"], [{"task": "TASK-001", "path": ".github/workflows/ci.yml"}])
                self.assertTrue(phase["exitChanged"])

    def test_partial_clones(self) -> None:
        for blob_filter in ("blob:none", "tree:0"):  # 文書の内容が欠けたクローンと、一覧の木が欠けたクローン
            clone = self.clone(f"--filter={blob_filter}")
            before = self.missing(clone)
            self.assertTrue(before)
            for base in ((), ("--base", self.first)):
                with self.subTest(blob_filter=blob_filter, base=base):
                    found, status = self.run_both(clone, *base)
                    self.assertEqual([item for item in found if item[0] in self.BASE_CODES], [("EXT-BASE-UNAVAILABLE", None, None)])
                    self.assertIn(("EXT-BASE-UNAVAILABLE", None, None), codes(status))
                    severity = [d["severity"] for d in status["diagnostics"] if d["code"] == "EXT-BASE-UNAVAILABLE"]
                    self.assertEqual(severity, ["warning"])
                    # 判定できないことを「ない」とせず、条件がすべて passed でも通過できない
                    phase = status["phases"][0]
                    self.assertIsNone(phase["checkChanges"])
                    self.assertIsNone(phase["exitChanged"])
                    self.assertFalse(phase["passable"])
            self.assertEqual(self.missing(clone), before)  # 取りに行かない
            shutil.rmtree(clone)


class BaseStates(PlanCase):
    """「基準版が空」と「基準版を使えない」を取り違えない（01 §9、08 §4.1、§6.2）。"""

    def setUp(self) -> None:
        super().setUp()
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - phase: {plan: PLAN-002, phase: P1}\n"))
        self.ws.write(".spec/plans/PLAN-002.md", plan_text("      - lint: clean\n", plan_id="PLAN-002", passed=True))

    def phase(self) -> tuple[Any, Any, bool, bool]:
        result = self.status()
        phase = result["phases"][0]
        unavailable = any(item["code"] == "EXT-BASE-UNAVAILABLE" for item in result["diagnostics"])
        return phase["checkChanges"], phase["exitChanged"], phase["passable"], unavailable

    EMPTY = ([], False, True, False)
    UNUSABLE = (None, None, False, True)

    def test_empty_bases_do_not_stop(self) -> None:
        self.assertEqual(self.phase(), self.EMPTY)  # コミットのないリポジトリ
        shutil.rmtree(self.ws.root / ".git")
        with mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(self.ws.tmp)}):
            self.assertEqual(self.phase(), self.EMPTY)  # リポジトリの外

    def test_git_cannot_be_started(self) -> None:
        """Git を起動できないとき、`.git` がどこかにあれば基準版を使えず、どこにもなければ空である（01 §9）。"""
        with mock.patch.dict(os.environ, {"PATH": str(self.ws.tmp / "none")}):
            self.assertEqual(self.phase(), self.UNUSABLE)  # ワークスペースのルートにある
            (self.ws.root / ".git").rename(self.ws.tmp / ".git")
            self.assertEqual(self.phase(), self.UNUSABLE)  # 親にある
            (self.ws.tmp / ".git").rename(self.ws.tmp / "git")
            self.assertEqual(self.phase(), self.EMPTY)  # どこにもない
            os.symlink("/nonexistent/place", self.ws.root / ".git")
            self.assertEqual(self.phase(), self.UNUSABLE)  # 先のないリンクも、ある

    def test_ordinary_base_does_not_stop(self) -> None:
        self.commit()
        self.assertEqual(self.phase(), self.EMPTY)
        git(self.ws.root, "checkout", "-q", "--detach")
        self.assertEqual(self.phase(), self.EMPTY)

    def test_unborn_branch_after_commits_is_empty(self) -> None:
        self.commit()
        git(self.ws.root, "symbolic-ref", "HEAD", "refs/heads/新しい")
        self.assertEqual(self.phase(), self.EMPTY)

    def test_broken_head(self) -> None:
        head = self.commit()
        reference = self.ws.root / ".git" / git(self.ws.root, "symbolic-ref", "HEAD")
        for value in ("f" * 40, "broken", ""):
            with self.subTest(value=value):
                reference.write_text(value + "\n", encoding="utf-8")
                self.assertEqual(self.phase(), self.UNUSABLE)
        reference.unlink()
        put(self.ws.root, ".git/packed-refs", f"{'f' * 40} {git(self.ws.root, 'symbolic-ref', 'HEAD')}\n")
        self.assertEqual(self.phase(), self.UNUSABLE)
        put(self.ws.root, ".git/HEAD", "f" * 40 + "\n")
        self.assertEqual(self.phase(), self.UNUSABLE)
        put(self.ws.root, ".git/HEAD", head + "\n")
        self.assertEqual(self.phase(), self.EMPTY)

    def test_repository_refused_by_the_owner_check(self) -> None:
        self.commit()
        # 利用者か機械の設定に `safe.directory = *` があると（CI の機械など）、検査が働かず拒まれないので、設定を切る
        isolated = {"GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
        with mock.patch.dict(os.environ, {**isolated, "GIT_TEST_ASSUME_DIFFERENT_OWNER": "1", "LANG": "ja_JP.UTF-8"}):
            self.assertEqual(self.phase(), self.UNUSABLE)

    def test_git_file_that_points_nowhere(self) -> None:
        shutil.rmtree(self.ws.root / ".git")
        self.ws.write(".git", "gitdir: /nonexistent/place\n")
        self.assertEqual(self.phase(), self.UNUSABLE)

    def test_each_kind_of_missing_content_is_detected(self) -> None:
        """基準版で読むファイルのどれか1つの内容だけが欠けても、基準版を使えない。"""
        paths = (
            ".spec/extensions/bitz-sdd.yaml",
            ".spec/requirements/REQ-001.md",
            ".spec/technical/TECH-001.md",
            ".spec/tasks/深い/TASK-001.md",
            ".spec/plans/PLAN-001.md",
        )
        contents = {path: f"# {path} だけの内容\n" for path in paths[1:4]}
        contents[paths[0]] = 'schemaVersion: "1.0"\n# 設定\n'
        for path, text in contents.items():
            self.ws.write(path, text)
        head = self.commit()
        self.assertIsNotNone(load_base(self.ws.root, None, SCHEMAS).commit)
        for path in paths:
            with self.subTest(path=path):
                oid = git(self.ws.root, "rev-parse", f"{head}:{path}")
                blob = self.ws.root / ".git" / "objects" / oid[:2] / oid[2:]
                data = blob.read_bytes()
                blob.unlink()
                with self.assertRaises(BaseUnavailable):
                    load_base(self.ws.root, None, SCHEMAS)
                blob.write_bytes(data)
        # 検査に使わないファイルの内容が欠けても、止めない
        oid = git(self.ws.root, "rev-parse", f"{head}:src/a.py")
        (self.ws.root / ".git" / "objects" / oid[:2] / oid[2:]).unlink()
        self.assertIsNotNone(load_base(self.ws.root, None, SCHEMAS).commit)


class RecordVersions(PlanCase):
    """記録のコミットの版の範囲（08 §2.2）。"""

    def setUp(self) -> None:
        super().setUp()
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[src/, lib/]"))
        self.ws.write(".spec/requirements/REQ-001.md", "---\nid: REQ-001\nstatus: draft\n---\n1つ目\n")
        self.first = self.commit()
        self.ws.write(record_path(self.first), json.dumps(observation(self.first)))

    def reasons(self, root: Path | None = None) -> tuple[str, list[str]]:
        _, out, _ = run_cli(["plan", "status", "PLAN-001", "--format", "json"], root or self.ws.root, self.fake)
        condition = json.loads(out)["phases"][0]["conditions"][0]
        return condition["result"], condition["reasons"]

    def test_narrowing_the_range_does_not_revive_a_record(self) -> None:
        self.assertEqual(self.reasons(), ("passed", []))
        self.ws.write("lib/new.py", "x")
        self.assertEqual(self.reasons()[0], "stale")
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[src/]"))
        self.assertEqual(self.reasons()[0], "stale")
        # 対照: 関係のないパスの変更と、TASK 自身の文書の変更だけでは古くならない
        (self.ws.root / "lib" / "new.py").unlink()
        self.ws.write("other.py", "x")
        self.assertEqual(self.reasons()[0], "passed")

    def test_broken_documents_and_missing_objects_are_different(self) -> None:
        self.ws.write(".spec/requirements/REQ-002.md", "\xff 壊れた文書".encode("latin-1", "replace"))
        second = self.commit()
        (self.ws.root / record_path(self.first)).unlink()
        self.ws.write(record_path(second), json.dumps(observation(second)))
        self.assertEqual(self.reasons()[0], "passed")  # 読めない文書は、ないものとする
        oid = git(self.ws.root, "rev-parse", f"{second}:.spec/requirements/REQ-002.md")
        (self.ws.root / ".git" / "objects" / oid[:2] / oid[2:]).unlink()
        result, reasons = self.reasons()  # 取り出せない文書が1つでもあれば、判定できない
        self.assertEqual(result, "unknown")
        self.assertTrue(any("取り出せない" in reason for reason in reasons), reasons)

    def test_partial_and_shallow_clones(self) -> None:
        self.ws.write(".spec/requirements/REQ-001.md", "---\nid: REQ-001\nstatus: draft\n---\n2つ目\n")
        second = self.commit()
        self.ws.git("config", "uploadpack.allowFilter", "true")
        for options in (["--filter=blob:none"], ["--filter=tree:0"], ["--depth", "1"], []):
            with self.subTest(options=options):
                clone = self.ws.tmp / "clone"
                git(self.ws.tmp, "clone", "-q", *options, f"file://{self.ws.root}", str(clone))
                missing = git(clone, "rev-list", "--objects", "--all", "--missing=print").count("\n?")
                put(clone, record_path(self.first), json.dumps(observation(self.first)))
                # 1つ目のコミットの木の文書が欠けていれば判定できない。完全なクローンなら判定できる（対照）
                self.assertEqual(self.reasons(clone)[0], "unknown" if options else "passed")
                (clone / record_path(self.first)).unlink()
                # 手元にあるコミットの記録は、どのクローンでも判定できる（正しい運用を止めない）
                put(clone, record_path(second), json.dumps(observation(second)))
                self.assertEqual(self.reasons(clone)[0], "passed")
                self.assertEqual(git(clone, "rev-list", "--objects", "--all", "--missing=print").count("\n?"), missing)
                shutil.rmtree(clone)

    def test_submodule_with_ignore_all(self) -> None:
        inner = self.ws.root / "lib"
        inner.mkdir()
        git(inner, "init", "-q")
        put(inner, ".gitignore", "*.o\n")
        put(inner, "core.py", "1")
        commit(inner, ".gitignore", "core.py")
        self.ws.write(".gitmodules", '[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n\tignore = all\n')
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[lib/core.py]"))
        self.ws.git("add", "--", "lib", ".gitmodules", ".spec/tasks/TASK-001.md")
        self.ws.git("commit", "-qm", "c")
        second = self.ws.git("rev-parse", "HEAD").strip()
        (self.ws.root / record_path(self.first)).unlink()
        self.ws.write(record_path(second), json.dumps(observation(second)))
        put(inner, "core.o", "生成物")
        self.assertEqual(self.reasons()[0], "passed")
        put(inner, "core.py", "2")
        self.assertEqual(self.reasons()[0], "stale")

    def test_excluded_nested_workspace_is_written_in_the_reasons(self) -> None:
        self.ws.write("src/入れ子/.spec/bitz.yaml", BITZ_YAML)
        self.ws.write("other/.spec/bitz.yaml", BITZ_YAML)
        second = self.commit()
        (self.ws.root / record_path(self.first)).unlink()
        self.ws.write(record_path(second), json.dumps(observation(second)))
        self.assertEqual(self.reasons(), ("passed", []))
        self.ws.write("src/入れ子/a.py", "x")
        self.ws.write("other/a.py", "x")  # 関係するパスに当たらないものは書かない
        result, reasons = self.reasons()
        self.assertEqual(result, "passed")
        self.assertEqual(len(reasons), 1)
        self.assertIn("src/入れ子", reasons[0])

    def test_broken_record_stops_a_pass_until_it_is_removed(self) -> None:
        broken = self.ws.write(record_path("b" * 40), "{")
        result, reasons = self.reasons()
        self.assertEqual(result, "unknown")
        self.assertTrue(any("b" * 40 in reason for reason in reasons), reasons)
        broken.unlink()
        self.ws.write(record_path("b" * 40) + ".bak", "{")  # 名前の形が合わないファイルは妨げない
        self.assertEqual(self.reasons(), ("passed", []))

    def test_unreadable_places_are_execution_errors(self) -> None:
        """一覧を取れない置き場を「中に何もない」とみなさない（01 §10）。空の置き場は妨げない。"""
        places = (
            ".spec/tasks/隠れた",
            ".spec/plans",
            ".spec/journal",
            ".spec/notes",
            ".spec/notes/NOTE-001",
            ".spec/extensions/bitz-sdd/TASK-001/observations",
        )
        for place in places:
            with self.subTest(place=place):
                directory = self.ws.root / place
                directory.mkdir(parents=True, exist_ok=True)
                code, out, _ = run_cli(["plan", "status", "PLAN-001", "--format", "json"], self.ws.root, self.fake)
                self.assertEqual(code, 0, out)
                directory.chmod(0)
                try:
                    if os.access(directory, os.R_OK):
                        self.skipTest("権限の検査が効かない利用者で実行している")
                    for argv in (["plan", "status", "PLAN-001"], ["plan", "next", "PLAN-001"], ["lint"]):
                        if argv == ["lint"] and "observations" in place:
                            continue  # この PLAN では、lint は記録を読まない
                        code, out, err = run_cli([*argv, "--format", "json"], self.ws.root, self.fake)
                        if argv[:2] == ["plan", "next"] and "observations" in place:
                            self.assertEqual(code, 0)  # plan next は条件の記録を読まない
                            continue
                        self.assertEqual((code, out), (3, ""), argv)
                        self.assertIn("実行の誤り", err)
                finally:
                    directory.chmod(0o755)


class RealPositions(unittest.TestCase):
    """シンボリックリンクをたどった先の位置（08 §2.4）。"""

    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="bitz-sdd-unit-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.root = self.tmp / "ws"
        put(self.root, "real/core/x.py", "1")
        put(self.tmp, "ws2/x.py", "1")
        for target, name in (
            ("real", "link"),
            ("link", "chain"),
            (str(self.root / "real"), "absolute"),
            ("../real/core/x.py", "dir/file"),
            ("real/まだない/y", "future"),
            (".", "self"),
            (str(self.root), "dir/top"),
            ("../ws2", "sibling"),
            ("/etc", "outside"),
            ("loop2", "loop1"),
            ("loop1", "loop2"),
        ):
            (self.root / name).parent.mkdir(exist_ok=True)
            os.symlink(target, self.root / name)
        self.real = RealPaths(self.root)

    def test_positions(self) -> None:
        none, top, unknown = RealPosition(), RealPosition(is_root=True), RealPosition(unresolved=True)
        for path, expected in {
            # 通ったリンク自身の位置は test_links_on_the_way で見る
            "real/core/": none,
            "real/core/x.py": none,
            "ない/x": none,
            "link": RealPosition("real"),
            "link/": RealPosition("real"),
            "link/core/x.py": RealPosition("real/core/x.py"),
            "link/ない/z": RealPosition("real/ない/z"),
            "chain/core/": RealPosition("real/core"),
            "absolute/core": RealPosition("real/core"),
            "dir/file": RealPosition("real/core/x.py"),
            "future": RealPosition("real/まだない/y"),
            "self": top,
            "self/real": RealPosition("real"),
            "dir/top/": top,
            "sibling/x.py": unknown,  # 名前の前の部分がルートと同じだけの、外のディレクトリ
            "outside": unknown,
            "loop1": unknown,
            "loop1/x": unknown,
        }.items():
            with self.subTest(path=path):
                self.assertEqual(replace(self.real.position(path), links=()), expected)

    def test_links_on_the_way(self) -> None:
        """途中で通ったリンク自身の、ルートからの相対の位置。"""
        os.symlink("../dir/hop", self.root / "real/deep")
        os.symlink("../real/core", self.root / "dir/hop")
        os.symlink("../外/戻る", self.root / "via")
        (self.tmp / "外").mkdir()
        os.symlink("../ws/real", self.tmp / "外/戻る")
        os.symlink("../ws/real", self.root / "around")
        for path, links, final, unresolved in (
            ("real/core", (), None, False),
            ("link/core/x.py", ("link",), "real/core/x.py", False),
            ("chain/core", ("chain", "link"), "real/core", False),
            ("link/deep/x.py", ("link", "real/deep", "dir/hop"), "real/core/x.py", False),  # ディレクトリの要素の途中
            ("via/core", ("via",), "real/core", True),  # 外のリンクを通って戻る。外のリンクの付け替えは Git に見えない
            ("around/core", ("around",), "real/core", False),  # 外のリンクは通らない
            ("outside/x", ("outside",), None, True),
        ):
            with self.subTest(path=path):
                found = self.real.position(path)
                self.assertEqual((found.links, found.path, found.unresolved), (links, final, unresolved))
        self.assertTrue(self.real.position("loop1").unresolved)

    def test_scope(self) -> None:
        scope = self.real.scope(["link/core/", "outside/x", "docs/"])
        self.assertEqual(scope.related.elements, {"link/core", "link", "real/core", "outside/x", "outside", "docs"})
        self.assertEqual(scope.unresolved, ("outside/x",))
        self.assertFalse(scope.related.everything)
        # 先がルート自身なら、どのパスとも重なる。同じ形の、ルートでないリンクはそうならない
        self.assertTrue(self.real.scope(["self"]).related.hit("どこでも/x"))
        self.assertFalse(self.real.scope(["link"]).related.hit("どこでも/x"))


class LinkedRanges(PlanCase):
    def result(self) -> tuple[str, list[str]]:
        condition = self.status()["phases"][0]["conditions"][0]
        return condition["result"], condition["reasons"]

    def prepare(self, changes: str, target: str) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes=changes))
        self.ws.write("other/b.py", "1\n")
        self.ws.write(".github/workflows/ci.yml", "1\n")
        os.symlink(target, self.ws.root / "link")
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first)))

    def test_link_to_the_root_itself_hits_everything(self) -> None:
        self.prepare("[link]", ".")
        self.assertEqual(self.result()[0], "passed")  # 何も変わっていなければ通る
        self.ws.write("other/b.py", "2\n")
        self.assertEqual(self.result()[0], "stale")
        self.ws.write("other/b.py", "1\n")
        self.ws.write(".github/workflows/ci.yml", "2\n")
        self.assertEqual(self.status()["phases"][0]["checkChanges"], [{"task": "TASK-001", "path": ".github/workflows/ci.yml"}])

    def test_link_to_a_directory_hits_only_that_directory(self) -> None:
        self.prepare("[link/a.py]", "src")
        self.ws.write("other/b.py", "2\n")
        self.ws.write(".github/workflows/ci.yml", "2\n")
        self.assertEqual(self.result()[0], "passed")
        self.assertEqual(self.status()["phases"][0]["checkChanges"], [])
        self.ws.write("src/a.py", "2\n")
        self.assertEqual(self.result()[0], "stale")

    def relink(self, name: str, target: str) -> None:
        (self.ws.root / name).unlink()
        os.symlink(target, self.ws.root / name)

    def chained(self, changes: str) -> None:
        for version in ("v1", "v2"):
            self.ws.write(f"{version}/y/a.py", version)
        (self.ws.root / "x").mkdir()
        os.symlink("../b", self.ws.root / "x/link")
        os.symlink("v1", self.ws.root / "b")
        os.symlink("v1", self.ws.root / "unrelated")
        self.prepare(changes, "src")

    def test_retargeting_a_link_on_the_way(self) -> None:
        for changes in ("[x/link]", "[x/link/y/a.py]"):  # パス自身がリンクの場合と、ディレクトリの要素がリンクの場合
            with self.subTest(changes=changes):
                self.chained(changes)
                self.assertEqual(self.result(), ("passed", []))
                self.relink("unrelated", "v2")  # 関係のないリンクは止めない
                self.assertEqual(self.result(), ("passed", []))
                self.relink("b", "v2")
                self.assertEqual(self.result()[0], "stale")
                self.ws.cleanup()
                self.setUp()

    def test_retargeting_a_link_on_the_way_to_a_protected_path(self) -> None:
        """保護するパスと、TASK の changes のどちらがリンクを通っても、途中のリンクの付け替えを検出する。"""
        self.ws.write(".spec/extensions/bitz-sdd.yaml", 'schemaVersion: "1.0"\nprotectedChecks: {paths: [x/link]}\n')
        self.chained("[x/link/y/a.py]")
        self.relink("unrelated", "v2")
        self.assertEqual(self.status()["phases"][0]["checkChanges"], [])
        self.relink("b", "v2")
        self.assertEqual(self.status()["phases"][0]["checkChanges"], [{"task": "TASK-001", "path": "b"}])

    def test_way_through_the_outside_cannot_be_judged(self) -> None:
        outside = self.ws.tmp / "外"
        outside.mkdir()
        os.symlink(self.ws.root.resolve() / "src", outside / "戻る")
        self.prepare("[link/a.py]", "../外/戻る")
        result, reasons = self.result()
        self.assertEqual(result, "unknown")
        self.assertTrue(any("link/a.py" in reason for reason in reasons), reasons)
        self.ws.write("src/a.py", "2\n")
        self.assertEqual(self.result()[0], "stale")

    def test_link_outside_cannot_be_judged_unless_something_hits(self) -> None:
        self.prepare("[link/x, src/]", "/etc")
        result, reasons = self.result()
        self.assertEqual(result, "unknown")
        self.assertTrue(any("link/x" in reason for reason in reasons), reasons)
        self.ws.write("src/a.py", "2\n")
        self.assertEqual(self.result()[0], "stale")

    def test_link_into_excluded_places_gives_no_range(self) -> None:
        """たどった先も、link 自身も数える。link は変わりうるので、範囲はある。先だけが除かれる場所なら範囲はない。"""
        self.prepare("[link]", ".spec/journal")
        self.assertEqual(self.result()[0], "passed")
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[.spec/journal/, .spec/plans/PLAN-001.md]"))
        self.ws.write("note.txt", "x")
        head = self.commit()
        for path in (self.ws.root / record_path(head)).parent.iterdir():
            path.unlink()
        self.ws.write(record_path(head), json.dumps(observation(head)))
        self.assertEqual(self.result()[0], "unknown")

    def test_ranges_that_can_never_hit(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/extensions/place/x", "1")
        self.ws.write(".spec/extensions/plain", "1")
        os.symlink("place", self.ws.root / ".spec/extensions/linked")
        for changes, expected in (
            ("[]", "unknown"),
            ("[.spec/journal]", "unknown"),
            ("[.spec/extensions/place]", "unknown"),
            ("[.spec/extensions/まだない]", "unknown"),
            ("[.spec/extensions/linked]", "unknown"),  # 通常のファイルでない
            ("[.spec/extensions/x.yaml/]", "unknown"),  # 末尾に / があれば、名前によらず置き場
            ("[.spec/extensions/x.yaml]", "passed"),
            ("[.spec/tasks/TASK-001.md]", "unknown"),
            ("[.spec/extensions/]", "passed"),
            ("[.spec/extensions/bitz-sdd.yaml]", "passed"),
            ("[.spec/extensions/plain]", "passed"),
            ("[.spec/journals/]", "passed"),
            ("[.spec/tasks/]", "passed"),
            ("[.spec/journal, src/]", "passed"),
        ):
            with self.subTest(changes=changes):
                self.ws.write(".spec/tasks/TASK-001.md", task_text(changes=changes))
                head = self.commit()
                place = self.ws.root / ".spec/extensions/bitz-sdd/TASK-001/observations"
                if place.is_dir():
                    for path in place.iterdir():
                        path.unlink()
                self.ws.write(record_path(head), json.dumps(observation(head)))
                result, reasons = self.result()
                self.assertEqual(result, expected)
                self.assertEqual(any("判定に使える範囲がない" in reason for reason in reasons), expected == "unknown")


class CheckChangesOfOwnedRequirements(PlanCase):
    """TASK が満たす REQ の試験の変更は、`changes` に書き忘れていても、TASK に当たる（08 §6.2）。"""

    def requirement(self, number: int, status: str = "approved", tests: str | None = None) -> None:
        path = tests if tests is not None else f"tests/t{number}.py"
        self.ws.write(
            f".spec/requirements/REQ-00{number}.md",
            f"---\nid: REQ-00{number}\nstatus: {status}\nimplements: [lib{number}/]\ntests:\n  - {{path: {path}}}\n---\n",
        )

    def task(self, addresses: str) -> None:
        extra = f"relations:\n  addresses: {addresses}\n" if addresses else ""
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[src/]", extra=extra).replace("x-risk: Q1", "x-risk: Q2"))

    def setUp(self) -> None:
        super().setUp()
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - quality: {scope: phase}\n"))
        self.task("[REQ-001:AC-01]")
        for number, status in ((1, "approved"), (2, "approved"), (3, "draft")):
            self.requirement(number, status)
            self.ws.write(f"tests/t{number}.py", "1\n")
            self.ws.write(f"lib{number}/ci.sh", "1\n")
        self.commit()

    def changed(self) -> list[str]:
        changes = self.status()["phases"][0]["checkChanges"]
        self.assertEqual("PLAN-CHECK-CHANGED" in self.lint_codes(), bool(changes))
        return [item["path"] for item in changes]

    def test_forgotten_test_is_detected(self) -> None:
        self.assertEqual(self.changed(), [])
        self.ws.write("tests/t1.py", "2\n")
        self.assertEqual(self.changed(), ["tests/t1.py"])

    def test_requirements_not_addressed_and_drafts_are_not(self) -> None:
        self.ws.write("tests/t2.py", "2\n")  # 持っていない、承認済みの REQ の試験
        self.assertEqual(self.changed(), [])
        self.task("[REQ-001, REQ-003]")  # 持っているが、draft の REQ の試験
        self.ws.write("tests/t3.py", "2\n")
        self.assertEqual(self.changed(), [])

    def test_dropping_the_address_in_the_same_change(self) -> None:
        self.ws.write("tests/t1.py", "2\n")
        for addresses in ("", "[REQ-002]"):
            with self.subTest(addresses=addresses):
                self.task(addresses)
                self.assertEqual(self.changed(), ["tests/t1.py"])
        # 基準版でも持っていなければ、当たらない
        self.task("")
        self.ws.write("tests/t1.py", "1\n")
        self.ws.write("tests/t2.py", "2\n")
        self.assertEqual(self.changed(), [])

    def test_base_documents_decide_the_base_range(self) -> None:
        """REQ の tests を付け替えても、基準版の REQ の試験が基準版の範囲として当たる。"""
        self.requirement(1, tests="tests/new.py")
        self.ws.write("tests/t1.py", "2\n")
        self.ws.write("tests/new.py", "x")
        self.assertEqual(self.changed(), ["tests/new.py", "tests/t1.py"])

    def test_implements_and_linked_tests(self) -> None:
        self.ws.write(
            ".spec/extensions/bitz-sdd.yaml", 'schemaVersion: "1.0"\nprotectedChecks: {paths: [lib1/ci.sh, lib2/ci.sh]}\n'
        )
        os.symlink("real", self.ws.root / "linked")
        self.ws.write("real/t.py", "1\n")
        self.requirement(1, tests="linked/t.py")
        self.commit()
        self.ws.write("lib1/ci.sh", "2\n")  # 範囲の文書の implements
        self.ws.write("lib2/ci.sh", "2\n")  # 持っていない REQ の implements
        self.ws.write("real/t.py", "2\n")  # リンク越しの試験の、実の位置
        self.assertEqual(self.changed(), ["lib1/ci.sh", "real/t.py"])


class ReasonTexts(PlanCase):
    """判定できない理由に、原因が分かる文言を添える。"""

    def reasons(self) -> str:
        return "\n".join(self.status()["phases"][0]["conditions"][0]["reasons"])

    def test_messages_of_git_are_written(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY))
        self.ws.write(".spec/tasks/TASK-001.md", task_text())
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first)))
        self.assertEqual(self.reasons(), "")
        with mock.patch.dict(os.environ, {"GIT_TRACE": "1"}):
            self.assertIn("trace: built-in: git diff", self.reasons())
        directory = self.ws.root / "読めない"
        directory.mkdir()
        directory.chmod(0)
        self.addCleanup(directory.chmod, 0o755)
        if not os.access(directory, os.R_OK):
            self.assertIn("could not open directory", self.reasons())
        directory.chmod(0o755)
        home = self.ws.tmp / "home"
        put(home, ".gitconfig", "[壊れた\n")
        with mock.patch.dict(os.environ, {"HOME": str(home), "GIT_CONFIG_NOSYSTEM": "1"}):
            os.environ.pop("GIT_CONFIG_GLOBAL", None)
            self.assertIn(".gitconfig", gitutil.summary(self.failure()))
        (self.ws.root / record_path(first)).unlink()
        self.ws.write(record_path("f" * 40), json.dumps(observation("f" * 40)))
        reasons = self.reasons()
        self.assertIn("f" * 40, reasons)
        self.assertEqual(reasons.count("\n"), 1)  # 理由の1件は1行である

    def failure(self) -> str:
        with self.assertRaises(gitutil.GitFailed) as caught:
            gitutil.run_git(self.ws.root, "status")
        return str(caught.exception)

    def test_missing_bands_are_written_in_japanese(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - quality: {scope: phase}\n"))
        self.ws.write(".spec/tasks/TASK-001.md", task_text().replace("x-risk: Q1", "x-risk: Q2"))
        self.commit()
        base = ".spec/extensions/bitz-quality/TASK-001"
        plan = quality_plan(("E1", "required"))
        self.ws.write(f"{base}/plan.json", json.dumps({**plan, "risk": {**plan["risk"], "band": None}}))
        self.ws.write(f"{base}/review.json", json.dumps({**quality_review([]), "riskBand": None}))
        reasons = self.reasons()
        self.assertNotIn("None", reasons)
        self.assertIn("品質計画に帯の記入がない", reasons)
        self.assertIn("レビューに帯の記入がない", reasons)


class PlanBehaviourFollowsSchema(PlanCase):
    """スキーマの定数を変えた写しで、挙動が変わる（記録の形は bitz-quality のスキーマ）。"""

    def modified(self, change: Any, quality_change: Any = None) -> Schemas:
        documents = {name: json.loads((SCHEMA_DIR / name).read_text(encoding="utf-8")) for name in SCHEMA_FILES}
        rules = documents["plan-status.schema.json"]["$defs"]["rules"]["const"]
        change(rules)
        quality = {path.name: json.loads(path.read_text(encoding="utf-8")) for path in QUALITY_SCHEMA_DIR.glob("*.json")}
        if quality_change is not None:
            quality_change(quality)
        return Schemas(documents, quality)

    def test_constants(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text(VERIFY, passed=True))
        self.ws.write(".spec/tasks/TASK-001.md", task_text(changes="[src/, custom/]"))
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first, status="failed")))
        self.ws.write("custom/check.sh", "x")
        self.assertEqual(self.results(), ["stale"])
        self.assertIn("PLAN-REGRESSION", self.lint_codes())
        self.assertNotIn("PLAN-CHECK-CHANGED", self.lint_codes())

        excluded = self.modified(lambda rules: rules["excludedChangePrefixes"].append("custom"))
        self.assertEqual(self.results(schemas=excluded), ["failed"])

        def passing(rules: dict[str, Any]) -> None:
            rules["excludedChangePrefixes"].append("custom")
            rules["passingStatuses"].append("failed")

        self.assertEqual(self.results(schemas=self.modified(passing)), ["passed"])
        small = self.modified(lambda rules: rules.update(recordMaxBytes=10))
        self.assertEqual(self.results(schemas=small), ["unknown"])
        role = self.modified(lambda rules: rules.update(verifyRole="historical"))
        self.assertEqual(self.results(schemas=role), ["unknown"])
        statuses = self.modified(lambda rules: rules.update(regressionPlanStatuses=["done"]))
        self.assertNotIn("PLAN-REGRESSION", self.lint_codes(statuses))
        protected = self.modified(lambda rules: rules["defaultProtectedPaths"].append("custom/"))
        self.assertIn("PLAN-CHECK-CHANGED", self.lint_codes(protected))

        def stricter(quality: dict[str, Any]) -> None:
            quality["core-observation.schema.json"]["properties"]["stderr"]["minLength"] = 1

        self.assertEqual(self.results(schemas=self.modified(lambda rules: None, stricter)), ["unknown"])

    def test_ready_planning_statuses(self) -> None:
        self.ws.write(".spec/plans/PLAN-001.md", plan_text("      - quality: {scope: phase}\n"))
        self.ws.write(".spec/tasks/TASK-001.md", task_text().replace("x-risk: Q1", "x-risk: Q2"))
        first = self.commit()
        self.ws.write(record_path(first), json.dumps(observation(first)))
        base = ".spec/extensions/bitz-quality/TASK-001"
        evidence = {"evidenceId": "E1", "source": "src/a.py", "sha256": hashlib.sha256(b"1\n").hexdigest(), "subjectCommit": first}
        self.ws.write(f"{base}/plan.json", json.dumps({**quality_plan(("E1", "required")), "planningStatus": "blocked"}))
        self.ws.write(f"{base}/review.json", json.dumps(quality_review([evidence])))
        self.assertEqual(self.results(), ["unknown"])
        ready = self.modified(lambda rules: rules.update(readyPlanningStatuses=["blocked"]))
        self.assertEqual(self.results(schemas=ready), ["passed"])


class QualitySchemaLocation(unittest.TestCase):
    def test_development_run_reads_the_repository_files(self) -> None:
        directory = Path(str(default_quality_schema_dir("quality-plan.schema.json")))
        self.assertEqual(directory.resolve(), QUALITY_SCHEMA_DIR.resolve())

    def test_repository_has_no_copies(self) -> None:
        names = set(SCHEMAS.plan_status_rules["qualitySchemas"].values())
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "plugins/bitz-sdd"], cwd=REPO, capture_output=True, check=True
        ).stdout.decode("utf-8")
        self.assertEqual([path for path in listed.split("\0") if path.rsplit("/", 1)[-1] in names], [])


if __name__ == "__main__":
    unittest.main()
