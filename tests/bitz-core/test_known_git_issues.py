"""ADR-084〜086の単体試験（適合fixtureの準備の処理で作れない条件）。

- `context`と`verify`の`revision`（ADR-084の決定3）: リポジトリのルート、`HEAD`、作業ツリーの状態を読めなければ`null`にし、診断を返さない。
- `doctor`のGitの読取り（ADR-084の決定4、`doctor` §6）: 単一ワークスペースは`SPEC-DOCTOR-GIT-001`（`warning`）、複合ワークスペースは
  `SPEC-MULTI-GIT-001`（`blocked`）。コミットのないリポジトリとリポジトリの外は失敗としない。
- submoduleとworktreeの一覧のUTF-8でない項目（ADR-086の決定3）: 診断を返さずに除く。
- UTF-8でないパスの表記と所有の判定（ADR-084の決定1、ADR-086の決定1）。
- SHA-256のコミットID（ADR-084の決定5）。

期待値は仕様のリテラルで、Coreの出力からは導かない。
"""

from __future__ import annotations

import contextlib
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from bitz import check as check_mod
from bitz import context as context_mod
from bitz import doctor as doctor_mod
from bitz import gitutil
from bitz import verify as verify_mod
from bitz.cliargs import parse_argv

_GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"}
CONFIG = 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n'
ROOT_CONFIG = CONFIG + "workspace:\n  id: platform\nmultiWorkspace:\n  members:\n    - id: web\n      path: apps/web\n"
DOCTOR_GIT_READ = {
    "code": "SPEC-DOCTOR-GIT-001",
    "severity": "warning",
    "resultStatus": "passed_with_warnings",
    "summary": "Gitからリポジトリの状態を読めません",
    "source": {"kind": "environment", "component": "git", "identifier": "git"},
    # ADR-087の決定2で利用者が承認した文言（出力の文字列はバッククォートを含まない）。
    "suggestedAction": "git statusを実行し、Gitが示す原因（所有者の確認、壊れた参照など）を解消してください",
}
MULTI_GIT = "SPEC-MULTI-GIT-001"


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=root, env={**os.environ, **_GIT_ENV}, check=check, capture_output=True)


def _write(root: Path, rel: str, content: str) -> None:
    full = root / rel
    full.parent.mkdir(parents=True, exist_ok=True)
    full.write_text(content, encoding="utf-8")


def _req(doc_id: str = "REQ-001") -> str:
    return (
        f"---\nid: {doc_id}\ntitle: 文書\nstatus: approved\n---\n\n# {doc_id} 文書\n\n## Intent\n\n意図。\n\n"
        f"## Acceptance Criteria\n\n- [{doc_id}:AC-01] [ACTOR:TargetSystem] [ALWAYS] [MUST] [CONSTRAINT] 秘密情報を出力しない。\n\n"
        "## Verification\n\n未証明。\n"
    )


class _Failing:
    """``gitutil._run``（と``_run_bytes``）を差し替え、``predicate``に当たる呼出しだけを終了コード128にする。"""

    def __init__(self, predicate):
        self.predicate = predicate
        self.real = gitutil._run
        self.real_bytes = gitutil._run_bytes
        self.hits = 0

    def __call__(self, argv, cwd, env):
        if self.predicate(argv):
            self.hits += 1
            return subprocess.CompletedProcess(argv, 128, stdout="", stderr="")
        return self.real(argv, cwd, env)

    def run_bytes(self, argv, cwd, env):
        if self.predicate(argv):
            self.hits += 1
            return subprocess.CompletedProcess(argv, 128, stdout=b"", stderr=b"")
        return self.real_bytes(argv, cwd, env)

    def patch(self):
        stack = contextlib.ExitStack()
        stack.enter_context(mock.patch.object(gitutil, "_run", self))
        stack.enter_context(mock.patch.object(gitutil, "_run_bytes", self.run_bytes))
        return stack


def _is_status(argv):
    return "status" in argv and "--porcelain" in argv


class _Repo(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.env = {**os.environ, **_GIT_ENV}

    def init(self, *extra: str) -> None:
        _git(self.root, "init", "-q", "--initial-branch=main", *extra)
        _git(self.root, "config", "user.email", "t@t")
        _git(self.root, "config", "user.name", "t")

    def commit(self) -> None:
        _git(self.root, "add", "--", ".")
        _git(self.root, "commit", "-q", "-m", "base")

    def run_op(self, module, *argv: str, cwd: Path | None = None) -> tuple[dict, int]:
        return module.run(parse_argv([*argv, "--format", "json"]), str(cwd or self.root), self.env)

    def break_head(self) -> None:
        (self.root / ".git/refs/heads/main").write_text("garbage\n")


class SingleWorkspaceTests(_Repo):
    def setUp(self):
        super().setUp()
        self.init()
        _write(self.root, ".spec/bitz.yaml", CONFIG)
        _write(self.root, ".spec/requirements/REQ-001.md", _req())
        self.commit()

    def context(self) -> tuple[dict, int]:
        return self.run_op(context_mod, "context", "REQ-001", "--purpose", "interpret")

    def verify(self) -> tuple[dict, int]:
        return self.run_op(verify_mod, "verify", "REQ-001")

    def test_context_and_verify_revision_null_on_read_failures(self):
        failures = {
            "status": lambda: _Failing(_is_status).patch(),
            "toplevel": lambda: mock.patch.object(
                gitutil, "repository_toplevel", side_effect=gitutil.GitToplevelError("読めない")
            ),
            "head": lambda: mock.patch.object(gitutil, "resolve_commit", lambda *a, **kw: None),
        }
        baseline_context, _ = self.context()
        baseline_verify, _ = self.verify()
        self.assertEqual(len(baseline_context["revision"]["commit"]), 40)
        for name, patch in failures.items():
            with self.subTest(read=name):
                with patch():
                    context_result, context_code = self.context()
                    verify_result, verify_code = self.verify()
                self.assertIsNone(context_result["revision"])
                self.assertIsNone(verify_result["revision"])
                # 操作は止めず、診断は返さない（`revision`のほかは変わらない）。
                self.assertEqual(context_result["diagnostics"], baseline_context["diagnostics"])
                self.assertEqual(context_result["status"], baseline_context["status"])
                self.assertEqual(context_code, 0)
                self.assertEqual(verify_result["diagnostics"], baseline_verify["diagnostics"])
                self.assertEqual(verify_code, self.verify()[1])

    def test_context_revision_null_on_broken_head(self):
        self.break_head()
        result, code = self.context()
        self.assertIsNone(result["revision"])
        self.assertEqual(code, 0)

    def test_doctor_git_read_failure_is_a_warning(self):
        for name, patch in (
            ("status", lambda: _Failing(_is_status).patch()),
            ("head", lambda: mock.patch.object(gitutil, "resolve_commit", lambda *a, **kw: None)),
        ):
            with self.subTest(read=name):
                with patch():
                    result, code = self.run_op(doctor_mod, "doctor")
                self.assertEqual({c["name"]: c for c in result["checks"]}["git"], {"name": "git", "status": "warning"})
                self.assertEqual([d for d in result["diagnostics"] if d["code"] == "SPEC-DOCTOR-GIT-001"], [DOCTOR_GIT_READ])
                self.assertEqual(result["status"], "passed_with_warnings")
                self.assertEqual(code, 0)

    def test_doctor_broken_head_is_a_warning(self):
        # 対照（ADR-087の決定3）: 単一ワークスペースの壊れた`HEAD`は、検査項目`git`の警告のまま。
        self.break_head()
        result, code = self.run_op(doctor_mod, "doctor")
        self.assertIn(DOCTOR_GIT_READ, result["diagnostics"])
        self.assertEqual({c["name"]: c for c in result["checks"]}["git"], {"name": "git", "status": "warning"})
        self.assertEqual(code, 0)

    def test_doctor_success_control(self):
        result, code = self.run_op(doctor_mod, "doctor")
        self.assertEqual({c["name"]: c for c in result["checks"]}["git"], {"name": "git", "status": "passed"})
        self.assertNotIn("SPEC-DOCTOR-GIT-001", [d["code"] for d in result["diagnostics"]])
        self.assertEqual(code, 0)


class CommitlessAndOutsideTests(_Repo):
    """対照: コミットのないリポジトリとリポジトリの外は、Gitの読取りの失敗としない。"""

    def setUp(self):
        super().setUp()
        _write(self.root, ".spec/bitz.yaml", CONFIG)
        _write(self.root, ".spec/requirements/REQ-001.md", _req())

    def assert_no_git_read_failure(self) -> None:
        doctor, _ = self.run_op(doctor_mod, "doctor")
        self.assertEqual({c["name"]: c for c in doctor["checks"]}["git"], {"name": "git", "status": "passed"})
        self.assertNotIn("SPEC-DOCTOR-GIT-001", [d["code"] for d in doctor["diagnostics"]])
        context, code = self.run_op(context_mod, "context", "REQ-001", "--purpose", "interpret")
        self.assertIsNone(context["revision"])
        self.assertEqual(code, 0)

    def test_commitless_repository(self):
        self.init()
        self.assert_no_git_read_failure()

    def test_outside_a_repository(self):
        self.assert_no_git_read_failure()

    def test_git_absent_control(self):
        env = {**self.env, "PATH": str(self.tmp / "no-git")}
        result, _code = doctor_mod.run(parse_argv(["doctor", "--format", "json"]), str(self.root), env)
        git_check = {c["name"]: c for c in result["checks"]}["git"]
        self.assertEqual(git_check["status"], "warning")
        self.assertIn("lostGuarantees", git_check)
        # Git不在の`DOCTOR-GIT-DEGRADED`の`suggestedAction`は変えない（ADR-087）。
        self.assertEqual(
            [(d["summary"], d["suggestedAction"]) for d in result["diagnostics"] if d["code"] == "SPEC-DOCTOR-GIT-001"],
            [("Git不在のため差分に依存する保証を提供できません",
              "Git 2.30以上をインストールし、ワークスペースをGitのリポジトリで管理してください")],
        )


class MultiWorkspaceTests(_Repo):
    def setUp(self):
        super().setUp()
        self.init()
        _write(self.root, ".spec/bitz.yaml", ROOT_CONFIG)
        _write(self.root, "apps/web/.spec/bitz.yaml", CONFIG + "workspace:\n  id: web\n")
        _write(self.root, "apps/web/.spec/requirements/REQ-010.md", _req("REQ-010"))
        self.commit()

    def assert_multi_git(self, result: dict, code: int, *, all_workspaces: bool) -> None:
        self.assertEqual([d["code"] for d in result["diagnostics"]], [MULTI_GIT])
        self.assertEqual(result["status"], "blocked")
        checks = {c["name"]: c["status"] for c in result["checks"]}
        # Git不在と同じ形（ADR-087の決定3）: 検査項目`git`は`blocked`、検査項目`catalog`を置かず、`workspaces: []`。
        self.assertEqual(checks.get("git"), "blocked")
        self.assertNotIn("catalog", checks)
        self.assertEqual(code, 2)
        if all_workspaces:
            self.assertEqual(result["workspaces"], [])

    def test_doctor_read_failure_is_multi_git(self):
        for name, patch in (
            ("status", lambda: _Failing(_is_status).patch()),
            ("head", lambda: mock.patch.object(gitutil, "resolve_commit", lambda *a, **kw: None)),
        ):
            for argv, cwd, all_ws in ((("doctor", "--all-workspaces"), self.root, True), (("doctor",), self.root / "apps/web", False)):
                with self.subTest(read=name, argv=argv):
                    with patch():
                        result, code = self.run_op(doctor_mod, *argv, cwd=cwd)
                    self.assert_multi_git(result, code, all_workspaces=all_ws)

    def test_doctor_success_control(self):
        result, code = self.run_op(doctor_mod, "doctor", "--all-workspaces")
        self.assertEqual([ws["id"] for ws in result["workspaces"]], ["platform", "web"])
        self.assertEqual(code, 0)
        result, code = self.run_op(doctor_mod, "doctor", cwd=self.root / "apps/web")
        self.assertEqual(result["status"], "passed")

    def test_context_and_verify_revision_null(self):
        with _Failing(_is_status).patch():
            context, code = self.run_op(context_mod, "context", "REQ-010", "--purpose", "interpret", cwd=self.root / "apps/web")
            verify, _ = self.run_op(verify_mod, "verify", "--all-workspaces")
        self.assertIsNone(context["revision"])
        self.assertEqual(code, 0)
        self.assertIsNone(verify["revision"])
        self.assertNotIn(MULTI_GIT, [d["code"] for d in verify["diagnostics"]])


class BrokenHeadMultiWorkspaceDoctorTests(_Repo):
    """実際に壊した`HEAD`の参照で、複合ワークスペースの`doctor`がGit不在と同じ形で止まる（`doctor` §6、ADR-087の決定3。指摘N-1）。

    `doctor`は`check`と同じGitの読取りを全体事前検査の前に確かめる。全体事前検査の`HEAD`の読取り（コミットのないリポジトリの判定）で
    先に止まると、ADR-083の形（`git: passed`、`catalog: blocked`）になってしまう。
    """

    def build(self, root_config: str = ROOT_CONFIG) -> None:
        self.init()
        _write(self.root, ".spec/bitz.yaml", root_config)
        _write(self.root, "apps/web/.spec/bitz.yaml", CONFIG + "workspace:\n  id: web\n")
        self.commit()

    def break_to(self, content: str) -> None:
        (self.root / ".git/refs/heads/main").write_text(content)

    def doctor(self, *argv: str, cwd: Path | None = None, env: dict[str, str] | None = None) -> tuple[dict, int]:
        result, code = doctor_mod.run(parse_argv(["doctor", *argv, "--format", "json"]), str(cwd or self.root), env or self.env)
        result.pop("durationMs", None)
        for ws in result.get("workspaces") or []:
            ws.pop("durationMs", None)
        return result, code

    def test_broken_head_stops_like_git_absent(self):
        self.build()
        for content in ("garbage\n", "1" * 40 + "\n"):
            self.break_to(content)
            for argv, cwd, workspace in (
                (("--all-workspaces",), self.root, None),
                ((), self.root, {"id": "platform", "path": "."}),
                ((), self.root / "apps/web", {"id": "web", "path": "apps/web"}),
            ):
                with self.subTest(ref=content.strip()[:8], argv=argv, cwd=cwd.name):
                    result, code = self.doctor(*argv, cwd=cwd)
                    self.assertEqual(result["checks"], [{"name": "core", "status": "passed"}, {"name": "git", "status": "blocked"}])
                    self.assertEqual([d["code"] for d in result["diagnostics"]], [MULTI_GIT])
                    self.assertEqual((result["status"], code), ("blocked", 2))
                    if workspace is None:
                        self.assertEqual(result["workspaces"], [])
                    else:
                        self.assertEqual(result["workspace"], workspace)

    def test_broken_head_output_equals_git_absent_at_the_root(self):
        # ルートでの出力は、Git不在の出力と一致する。ルートの設定の本文だけで判定できるカタログの不適合（ADR-070）も並べる。
        for name, config in (
            ("valid", ROOT_CONFIG),
            ("no-root-id", CONFIG + "multiWorkspace:\n  members:\n    - id: web\n      path: apps/web\n"),
        ):
            with self.subTest(config=name):
                self.root = self.tmp / name
                self.root.mkdir()
                self.build(config)
                for argv in (("--all-workspaces",), ()):
                    absent = self.doctor(*argv, env={**self.env, "PATH": str(self.tmp / "no-git")})
                    original = (self.root / ".git/refs/heads/main").read_text()
                    self.break_to("garbage\n")
                    broken = self.doctor(*argv)
                    self.break_to(original)
                    self.assertEqual(broken, absent)
                    if name == "no-root-id":
                        self.assertEqual([d["code"] for d in broken[0]["diagnostics"]], ["SPEC-MULTI-CONFIG-001", MULTI_GIT])
                        self.assertEqual({c["name"]: c["status"] for c in broken[0]["checks"]}.get("catalog"), "failed")

    def test_listing_failure_keeps_the_adr083_shape(self):
        # 対照: 全体事前検査の一覧（`worktree list`）の失敗は、Gitの読取りの成功した後の失敗なので、`git: passed`、`catalog: blocked`。
        self.build()
        with _Failing(lambda argv: "worktree" in argv and "list" in argv).patch():
            result, code = self.doctor("--all-workspaces")
        self.assertEqual({c["name"]: c["status"] for c in result["checks"]}, {"core": "passed", "git": "passed", "catalog": "blocked"})
        self.assertEqual([d["code"] for d in result["diagnostics"]], [MULTI_GIT])
        self.assertEqual(code, 2)

    def test_commitless_repository_is_not_a_failure(self):
        # 対照: コミットのないリポジトリは失敗としない（`doctor` §6）。
        self.init()
        _write(self.root, ".spec/bitz.yaml", ROOT_CONFIG)
        _write(self.root, "apps/web/.spec/bitz.yaml", CONFIG + "workspace:\n  id: web\n")
        result, code = self.doctor("--all-workspaces")
        self.assertEqual([ws["id"] for ws in result["workspaces"]], ["platform", "web"])
        self.assertEqual(code, 0)

    def test_check_all_workspaces_with_broken_head_is_unchanged(self):
        # 対照: `check --all-workspaces`の壊れた`HEAD`は、従来どおり`SPEC-MULTI-GIT-001`（`workspaces: []`）。
        self.build()
        self.break_to("garbage\n")
        result, code = check_mod.run(parse_argv(["check", "--all-workspaces", "--format", "json"]), str(self.root), self.env)
        self.assertEqual([d["code"] for d in result["diagnostics"]], [MULTI_GIT])
        self.assertEqual((result["workspaces"], code), ([], 2))


class NonUtf8ListingTests(_Repo):
    """submoduleとworktreeの一覧の、名前をUTF-8として読めない項目は、診断を返さずに除く（ADR-086の決定3）。"""

    def setUp(self):
        super().setUp()
        self.init()
        _write(self.root, ".spec/bitz.yaml", ROOT_CONFIG)
        _write(self.root, "apps/web/.spec/bitz.yaml", CONFIG + "workspace:\n  id: web\n")
        self.commit()
        self.head = _git(self.root, "rev-parse", "HEAD").stdout.decode().strip()

    def doctor(self) -> tuple[dict, int]:
        return self.run_op(doctor_mod, "doctor", "--all-workspaces")

    def test_non_utf8_gitlink_is_excluded_without_diagnostic(self):
        # インデックスに、名前がUTF-8でない`gitlink`（モード160000）を置く。
        _git(self.root, "update-index", "--add", "--cacheinfo", f"160000,{self.head},lib/x")
        subprocess.run(
            ["git", "update-index", "--add", "--cacheinfo", f"160000,{self.head}," + os.fsdecode(b"vendor/\xff")],
            cwd=self.root, env=self.env, check=True, capture_output=True,
        )
        listed = _git(self.root, "ls-files", "-z", "--stage").stdout
        self.assertIn(b"vendor/\xff", listed)
        self.assertEqual(gitutil.list_submodule_paths("git", str(self.root), self.env), {"lib/x"})
        result, code = self.doctor()
        self.assertEqual(result["diagnostics"], [])
        self.assertEqual(code, 0)

    def test_non_utf8_worktree_is_excluded_without_diagnostic(self):
        target = os.fsencode(self.tmp) + b"/wt-\xff"
        subprocess.run(["git", "worktree", "add", "-q", "--detach", os.fsdecode(target), "HEAD"],
                       cwd=self.root, env=self.env, check=True, capture_output=True)
        listed = _git(self.root, "worktree", "list", "--porcelain").stdout
        self.assertIn(b"wt-\xff", listed)
        self.assertEqual(gitutil.list_worktree_paths("git", str(self.root), self.env), {str(self.root)})
        result, code = self.doctor()
        self.assertEqual(result["diagnostics"], [])
        self.assertEqual(code, 0)


class PathRepresentationTests(unittest.TestCase):
    """UTF-8でないパスの表記と、所有の判定（ADR-084の決定1、ADR-086の決定1）。"""

    def test_display_path_escapes_only_undecodable_bytes_and_normalizes_the_rest(self):
        self.assertEqual(gitutil.display_path(b"notes/\xff.txt"), "notes/\\xff.txt")
        self.assertEqual(gitutil.display_path(b"notes/caf\xc3\xa9\xff.txt"), "notes/caf\u00e9\\xff.txt")
        # 復号できる部分はNFCにする（NFDの`e`+結合アキュートは`é`になる）。
        self.assertEqual(gitutil.display_path(b"e\xcc\x81\xfe"), "\u00e9\\xfe")
        # 不完全な多バイト列は、各バイトを表す。
        self.assertEqual(gitutil.display_path(b"a\xe3\x81"), "a\\xe3\\x81")
        # `\xNN`の文字とは合成しない（`\xfe`の`e`に後続の結合文字を合成しない）。
        self.assertEqual(gitutil.display_path(b"\xfe\xcc\x81"), "\\xfe\u0301")

    def test_undecodable_segment_matches_no_member(self):
        changed = [
            gitutil.ChangedPath(status="A", path="apps/\\xff/x.txt", raw=b"apps/\xff/x.txt"),
            gitutil.ChangedPath(status="A", path="apps/web/\\xff.txt", raw=b"apps/web/\xff.txt"),
        ]
        # メンバーの名前が`\xff`の文字列でも、復号できないセグメントとは一致しない。
        kept = check_mod._exclude_member_paths(changed, ["apps/web", "apps/\\xff"])
        self.assertEqual([c.raw for c in kept], [b"apps/\xff/x.txt"])

    def test_changed_selection_counts_undecodable_paths_as_unowned(self):
        from bitz import basecompare

        changed = [
            gitutil.ChangedPath(status="A", path=".spec/requirements/\\xff.md", raw=b".spec/requirements/\xff.md"),
            gitutil.ChangedPath(status="M", path=".spec/requirements/\\xff.md", raw=b".spec/requirements/\xff.md"),
        ]
        owning, count, excluded = basecompare.changed_selection(changed, {}, {}, {}, {})
        self.assertEqual((owning, count, excluded), (set(), 1, 1))


class Sha256Tests(_Repo):
    """SHA-256のリポジトリのコミットID（ADR-084の決定5）。"""

    def test_sha256_commit_ids(self):
        proc = _git(self.root, "init", "-q", "--object-format=sha256", "--initial-branch=main", check=False)
        if proc.returncode != 0:
            self.skipTest("このGitはSHA-256のリポジトリを作れない")
        _git(self.root, "config", "user.email", "t@t")
        _git(self.root, "config", "user.name", "t")
        _write(self.root, ".spec/bitz.yaml", CONFIG)
        _write(self.root, ".spec/requirements/REQ-001.md", _req())
        self.commit()
        head = gitutil.resolve_commit("git", str(self.root), self.env, "HEAD")
        self.assertIsNotNone(head)
        self.assertEqual(len(head), 64)
        self.assertTrue(gitutil.is_commit_id(head))
        result, code = self.run_op(check_mod, "check", "--full", "--base", "HEAD")
        self.assertEqual((result["revision"]["base"], result["revision"]["commit"]), (head, head))
        self.assertEqual(code, 0)
        context, _ = self.run_op(context_mod, "context", "REQ-001", "--purpose", "interpret")
        self.assertEqual(context["revision"]["commit"], head)

    def test_commit_id_lexicon(self):
        self.assertTrue(gitutil.is_commit_id("a" * 40))
        self.assertTrue(gitutil.is_commit_id("0" * 64))
        self.assertFalse(gitutil.is_commit_id("A" * 40))
        self.assertFalse(gitutil.is_commit_id("a" * 41))


if __name__ == "__main__":
    unittest.main()
