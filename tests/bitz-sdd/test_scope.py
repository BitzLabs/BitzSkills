"""`bitz-sdd scope` の、実際の Git のリポジトリを使う試験（spec/14_scope.md、REQ-027 の AC-07、AC-08、Git からの入力）。

Core は偽の実行体に替え、Core の `check` が先に止める入力と、道具で fixture にできない状態（取り出せないオブジェクト、読めないディレクトリ、
UTF-8 でないパス、利用者の Git の設定、環境変数）を確かめる。分け方の規則は tests/unit/bitz-sdd/test_scope_rules.py で確かめる。
"""

from __future__ import annotations

import json
import os
import shutil
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from bitz_sdd import cli, gitutil
from bitz_sdd.changes import UNSTAGED
from bitz_sdd.schemas import default_schemas

from sddtestlib import BITZ_YAML, TempWorkspace, codes, make_fake_core, run_cli

SCHEMAS = default_schemas()
CONFIG = ".spec/extensions/bitz-doc.yaml"
MANIFEST = "docs/.bitz-doc-manifest.json"
IS_ROOT = os.geteuid() == 0


def task_text(number: int, status: str = "open", *, changes: str = "[src/]", requires: str = "[]") -> str:
    return f"---\nid: TASK-{number:03d}\nstatus: {status}\nchanges: {changes}\nrelations:\n  requires: {requires}\n---\n\n# 作業\n"


def task_path(number: int) -> str:
    return f".spec/tasks/TASK-{number:03d}.md"


def manifest_text(*files: str) -> str:
    return json.dumps({"schemaVersion": "1.0", "generator": "bitz-sdd", "files": list(files)})


class ScopeCase(unittest.TestCase):
    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        self.root = self.ws.root
        self.record = self.ws.tmp / "core.jsonl"
        self.fake = make_fake_core(self.ws.tmp, record=self.record)
        # 利用者の設定によらない結果を見る（設定の影響は、試験ごとに self.config で加える）
        self.user_config = self.ws.tmp / "gitconfig"
        self.user_config.write_text("", encoding="utf-8")
        isolated = {"GIT_CONFIG_GLOBAL": str(self.user_config), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CEILING_DIRECTORIES": str(self.ws.tmp)}
        patched = mock.patch.dict(os.environ, isolated)
        patched.start()
        self.addCleanup(patched.stop)

    def start(self) -> str:
        """TASK-001（open、src/）と src/a.txt のある最初のコミットを作り、その ID を返す。"""
        self.ws.git("init", "-q", "-b", "main")
        self.ws.write(task_path(1), task_text(1))
        self.ws.write("src/a.txt", "1\n")
        return self.commit()

    def commit(self) -> str:
        self.ws.commit_all("c")
        return self.ws.git("rev-parse", "HEAD").strip()

    def scope(self, base: str, *ids: str, cwd: Path | None = None) -> tuple[int, dict[str, Any]]:
        code, out, err = run_cli(["scope", *ids, "--base", base, "--format", "json"], cwd or self.root, self.fake)
        self.assertTrue(out, err)
        result = json.loads(out)
        SCHEMAS.scope_result_validator.validate(result)
        self.assertEqual(code, {"passed": 0, "failed": 1, "error": 3}[result["status"]])
        return code, result

    def assert_error(self, base: str, *expected: tuple[str, str | None], ids: tuple[str, ...] = ()) -> dict[str, Any]:
        code, result = self.scope(base, *ids)
        self.assertEqual((code, [(c, p) for c, p, _ in codes(result)]), (3, list(expected)))
        return result


class Tasks(ScopeCase):
    """手順3（§3）。"""

    def test_waiting_uses_only_the_statuses_of_now(self) -> None:
        """基準版で done だった相手を open に戻せば、待っている TASK は比べない（TASK-057 の diff-review の F-35）。"""
        self.ws.git("init", "-q")
        self.ws.write(task_path(1), task_text(1, "done", changes="[a/]"))
        self.ws.write(task_path(2), task_text(2, requires="[TASK-001]"))
        self.ws.write("src/a.txt", "1\n")
        base = self.commit()
        self.ws.write(task_path(1), task_text(1, changes="[a/]"))
        self.ws.write("src/a.txt", "2\n")
        self.commit()
        _, result = self.scope(base)
        self.assertEqual((result["status"], result["outside"], result["inside"]), ("failed", ["src/a.txt"], []))
        self.assertEqual(result["compared"], [{"id": "TASK-001", "path": task_path(1)}])
        self.assertEqual(result["waiting"], [{"id": "TASK-002", "path": task_path(2), "requires": ["TASK-001"]}])
        self.assertEqual((result["added"], result["excluded"]["taskDocuments"]), ([], [task_path(1)]))

    def test_waiting_for_a_task_that_was_deleted(self) -> None:
        self.ws.git("init", "-q")
        self.ws.write(task_path(1), task_text(1, requires="[TASK-002]"))
        self.ws.write(task_path(2), task_text(2, "done"))
        base = self.commit()
        (self.root / task_path(2)).unlink()
        _, result = self.scope(base)
        self.assertEqual(result["waiting"], [{"id": "TASK-001", "path": task_path(1), "requires": ["TASK-002"]}])
        self.assertEqual((result["compared"], result["outside"]), ([], [task_path(2)]))

    def test_spec_is_a_link_now(self) -> None:
        base = self.start()
        (self.root / ".spec").rename(self.root / "real")
        (self.root / ".spec").symlink_to("real")
        self.assert_error(base, ("SCOPE-TASK-UNREADABLE", ".spec"))

    def test_size_limits_in_both_versions(self) -> None:
        limit, frontmatter_limit = SCHEMAS.document_max_bytes, SCHEMAS.frontmatter_max_bytes
        text = task_text(2)
        exact = text + "x" * (limit - len(text.encode("utf-8")))
        head = "---\nid: TASK-003\nstatus: open\nx: "
        wide = "y" * (frontmatter_limit - len(head) + len("---\n") - 1)
        self.start()
        self.ws.write(task_path(2), exact)
        self.ws.write(task_path(3), f"{head}{wide}\n---\n")
        fits = self.commit()
        self.assertEqual(self.scope(fits)[1]["status"], "passed")
        self.ws.write(task_path(2), exact + "x")
        self.ws.write(task_path(3), f"{head}{wide}y\n---\n")
        expected = (("SCOPE-TASK-UNREADABLE", task_path(2)), ("SCOPE-TASK-UNREADABLE", task_path(3)))
        self.assert_error(fits, *expected)
        over = self.commit()
        self.ws.write(task_path(2), exact)
        self.ws.write(task_path(3), task_text(3))
        self.assert_error(over, *expected)

    @unittest.skipIf(IS_ROOT, "root は読めないファイルを読める")
    def test_unreadable_file(self) -> None:
        base = self.start()
        place = self.root / task_path(1)
        place.chmod(0)
        self.addCleanup(place.chmod, 0o644)
        self.assert_error(base, ("SCOPE-TASK-UNREADABLE", task_path(1)))

    @unittest.skipIf(IS_ROOT, "root は読めないディレクトリを読める")
    def test_unreadable_task_directories(self) -> None:
        """中の文書がないものとせず、そのディレクトリを返して、残りの場所の調べを続ける。"""
        base = self.start()
        self.ws.git("update-index", "--add", "--cacheinfo", f"160000,{base},.spec/tasks/deep/module")
        self.ws.write(".spec/tasks/deep/TASK-002.md", task_text(2))
        self.ws.write(".spec/tasks/z.md", "壊れた文書")
        place = self.root / ".spec/tasks/deep"
        self.addCleanup(place.chmod, 0o755)
        places = (".spec/tasks/deep", ".spec/tasks/deep/module", ".spec/tasks/z.md")
        for mode in (0o000, 0o300, 0o600):  # 何もできない、一覧を取れない、一覧は取れるが中を調べられない
            with self.subTest(mode=oct(mode)):
                place.chmod(mode)
                self.assert_error(base, *(("SCOPE-TASK-UNREADABLE", path) for path in places))

    @unittest.skipIf(IS_ROOT, "root は読めないディレクトリを読める")
    def test_unreadable_task_root(self) -> None:
        """今の版の置き場を調べられなくても、基準版は調べる。"""
        self.start()
        self.ws.write(".spec/tasks/bad.md", "壊れた文書")
        base = self.commit()
        place = self.root / ".spec/tasks"
        self.addCleanup(place.chmod, 0o755)
        for mode in (0o000, 0o300, 0o600):
            with self.subTest(mode=oct(mode)):
                place.chmod(mode)
                expected = [("SCOPE-TASK-UNREADABLE", ".spec/tasks"), ("SCOPE-TASK-UNREADABLE", ".spec/tasks/bad.md")]
                self.assert_error(base, *expected)

    def test_not_a_regular_file(self) -> None:
        base = self.start()
        os.mkfifo(self.root / ".spec/tasks/pipe.md")
        os.mkfifo(self.root / ".spec/tasks/pipe")  # 名前が .md で終わらなければ対象にしない
        self.assert_error(base, ("SCOPE-TASK-UNREADABLE", ".spec/tasks/pipe.md"))

    def test_only_the_outermost_repository_is_returned(self) -> None:
        """インデックスにだけ残るサブモジュールも返し、別のリポジトリの中のものは返さない。"""
        base = self.start()
        for place in ("absent", "outer/inner", "file.md"):
            self.ws.git("update-index", "--add", "--cacheinfo", f"160000,{base},.spec/tasks/{place}")
        self.ws.write(".spec/tasks/outer/.git", "x")
        self.ws.write(".spec/tasks/outer/bad.md", "読まない")
        self.ws.write(".spec/tasks/file.md", task_text(2))
        places = (".spec/tasks/absent", ".spec/tasks/file.md", ".spec/tasks/outer")
        self.assert_error(base, *(("SCOPE-TASK-UNREADABLE", place) for place in places))

    def test_task_root_that_is_only_in_the_index(self) -> None:
        self.ws.git("init", "-q")
        base = self.commit()
        self.ws.git("update-index", "--add", "--cacheinfo", f"160000,{base},.spec/tasks")
        self.assert_error(base, ("SCOPE-TASK-UNREADABLE", ".spec/tasks"))

    def test_index_that_cannot_be_read(self) -> None:
        base = self.start()
        (self.root / ".git/index").write_bytes(b"broken")
        self.assert_error(base, ("EXT-GIT-UNAVAILABLE", None))

    def test_message_tells_the_version(self) -> None:
        self.ws.git("init", "-q")
        self.ws.write(task_path(1), "壊れた文書\n")
        base = self.commit()
        message = self.assert_error(base, ("SCOPE-TASK-UNREADABLE", task_path(1)))["diagnostics"][0]["message"]
        self.assertTrue("今の版" in message and "基準版" in message, message)

    def test_deep_directories_and_japanese_names(self) -> None:
        self.ws.git("init", "-q")
        place = ".spec/tasks/深い/a.md/TASK-001 題.md"
        self.ws.write(place, task_text(1, changes="[資料/]"))
        base = self.commit()
        self.ws.write("資料/図 1.txt", "x")
        self.assertEqual(self.scope(base)[1]["inside"], [{"path": "資料/図 1.txt", "tasks": ["TASK-001"]}])
        self.assertEqual(self.scope(base)[1]["compared"], [{"id": "TASK-001", "path": place}])


class Base(ScopeCase):
    """手順2（§2）と、基準版の内容の取り出し。"""

    def lose(self, revision: str) -> None:
        """オブジェクトを1つ消す。"""
        oid = self.ws.git("rev-parse", revision).strip()
        (self.root / ".git/objects" / oid[:2] / oid[2:]).unlink()

    def test_lost_objects(self) -> None:
        self.ws.write(CONFIG, 'schemaVersion: "1.0"\n')
        self.ws.write(MANIFEST, manifest_text("README.md"))
        self.ws.write(".spec/tasks/deep/TASK-002.md", task_text(2))
        base = self.start()
        for path in (task_path(1), ".spec/tasks/deep/TASK-002.md", CONFIG, MANIFEST):
            self.ws.write(path, (self.root / path).read_text(encoding="utf-8") + "\n")
        self.ws.write("docs/new.md", "x")
        self.commit()
        self.assertEqual(self.scope(base)[0], 1)
        for revision in (f"{base}:{task_path(1)}", f"{base}:.spec/tasks/deep", f"{base}:{CONFIG}", f"{base}:{MANIFEST}"):
            with self.subTest(revision=revision):
                oid = self.ws.git("rev-parse", revision).strip()
                place = self.root / ".git/objects" / oid[:2] / oid[2:]
                data = place.read_bytes()
                place.unlink()
                self.assert_error(base, ("EXT-BASE-UNAVAILABLE", None))
                place.write_bytes(data)
                self.assertEqual(self.scope(base)[0], 1)

    def test_lost_object_that_the_changed_files_need(self) -> None:
        """基準版の内容でも、変えたファイルの一覧（手順4）に要る木がなければ、EXT-GIT-UNAVAILABLE で止まる。"""
        base = self.start()
        self.ws.write("src/a.txt", "2\n")
        self.commit()
        self.lose(f"{base}:src")
        self.assert_error(base, ("EXT-GIT-UNAVAILABLE", None))

    def test_lost_object_does_not_hide_other_problems(self) -> None:
        """取り出せないものがあっても、両方の版の残りを調べ、指定した TASK がないことは判定しない。"""
        self.ws.git("init", "-q")
        for name in ("a.md", "b.md", "c.md"):
            self.ws.write(f".spec/tasks/{name}", f"{name} の壊れた文書\n")
        base = self.commit()
        for name in ("a.md", "b.md", "c.md"):
            (self.root / ".spec/tasks" / name).unlink()
        self.ws.write(".spec/tasks/now.md", "壊れた文書\n")
        self.commit()
        self.lose(f"{base}:.spec/tasks/b.md")
        places = [".spec/tasks/a.md", ".spec/tasks/c.md", ".spec/tasks/now.md"]
        expected = [("EXT-BASE-UNAVAILABLE", None), *(("SCOPE-TASK-UNREADABLE", place) for place in places)]
        result = self.assert_error(base, *expected, ids=("TASK-009",))
        self.assertEqual([d["severity"] for d in result["diagnostics"]], ["warning", "error", "error", "error"])

    def test_partial_clone_does_not_fetch(self) -> None:
        base = self.start()
        self.ws.write(task_path(1), task_text(1, changes="[src/, lib/]"))
        self.commit()
        for name in ("uploadpack.allowFilter", "uploadpack.allowAnySHA1InWant"):
            self.ws.git("config", name, "true")
        clone = self.ws.tmp / "clone"
        self.ws.git("clone", "-q", "--filter=blob:none", f"file://{self.root}", str(clone))

        def missing() -> list[str]:
            lines = self.ws.git("-C", str(clone), "rev-list", "--objects", "--all", "--missing=print").splitlines()
            return [line for line in lines if line.startswith("?")]

        before = missing()
        self.assertTrue(before)
        _, result = self.scope(base, cwd=clone)
        self.assertEqual((result["status"], codes(result)), ("error", [("EXT-BASE-UNAVAILABLE", None, None)]))
        self.assertEqual(missing(), before)

    def test_shallow_clone_without_the_base(self) -> None:
        base = self.start()
        self.ws.write("src/a.txt", "2\n")
        self.commit()
        clone = self.ws.tmp / "clone"
        self.ws.git("clone", "-q", "--depth", "1", f"file://{self.root}", str(clone))
        self.assertEqual(codes(self.scope(base, cwd=clone)[1]), [("EXT-BASE-UNAVAILABLE", None, None)])
        self.assertEqual(self.scope("HEAD", cwd=clone)[1]["status"], "passed")

    def test_values_that_are_not_commits(self) -> None:
        base = self.start()
        self.ws.git("tag", "-a", "-m", "t", "v1", base)
        self.assertEqual(self.scope("v1")[1]["base"], base)
        for value in ("", "-x", f"HEAD:{task_path(1)}", "f" * 40):
            with self.subTest(value=value):
                self.assert_error(value, ("EXT-BASE-UNAVAILABLE", None))

    def test_git_cannot_be_started(self) -> None:
        base = self.start()
        empty = self.ws.tmp / "empty"
        empty.mkdir()
        with mock.patch.dict(os.environ, {"PATH": str(empty)}):
            self.assert_error(base, ("EXT-BASE-UNAVAILABLE", None))


class Changed(ScopeCase):
    """手順4（§4）。"""

    @unittest.skipIf(IS_ROOT, "root は読めないディレクトリを読める")
    def test_unreadable_directory(self) -> None:
        """Git は警告だけで正常に終わり、中のファイルが一覧から抜ける。ワークスペースの外でも同じ。"""
        self.make_below_root()
        for name in ("app/src/closed", "closed"):
            with self.subTest(name=name):
                place = self.root / name
                place.mkdir(parents=True)
                place.chmod(0)
                try:
                    self.assertEqual(codes(self.scope("HEAD", cwd=self.app)[1]), [("EXT-GIT-UNAVAILABLE", None, None)])
                finally:
                    place.chmod(0o755)
                    place.rmdir()

    @unittest.skipIf(IS_ROOT, "root は中を調べられる")
    def test_changed_file_that_git_cannot_inspect(self) -> None:
        """`git diff` は警告だけを書いて正常に終わり、中の変えたファイルを一覧から抜く。範囲の外の変更を隠さない。"""
        self.make_below_root()
        for name in ("app/other", "other"):
            self.ws.write(f"{name}/a.txt", "1\n")
        self.commit()
        for name in ("app/other", "other"):
            with self.subTest(name=name):
                self.ws.write(f"{name}/a.txt", "2 行目\n")
                self.assertEqual(self.scope("HEAD", cwd=self.app)[0], 1)
                place = self.root / name
                place.chmod(0o600)
                try:
                    code, result = self.scope("HEAD", cwd=self.app)
                finally:
                    place.chmod(0o755)
                self.assertEqual((code, codes(result)), (3, [("EXT-GIT-UNAVAILABLE", None, None)]))
                self.ws.write(f"{name}/a.txt", "1\n")

    def test_warning_of_the_committed_difference(self) -> None:
        """基準版の ID と同じ名前の参照があると、`git diff --cached` だけが警告を書く。"""
        base = self.start()
        self.ws.git("update-ref", f"refs/heads/{base}", base)
        self.assert_error(base, ("EXT-GIT-UNAVAILABLE", None))

    def test_newline_conversion_does_not_stop(self) -> None:
        """改行コードの変換の設定があっても、LF のファイルの変更で止まらない。"""
        cases = {
            "autocrlf": ("[core]\n\tautocrlf = true\n", ""),
            "eol": ("", "*.txt text eol=crlf\n"),
            "safecrlf": ("[core]\n\tautocrlf = true\n\tsafecrlf = true\n", ""),
            "safecrlf と eol": ("[core]\n\tsafecrlf = true\n", "*.txt text eol=crlf\n"),
            "autocrlf input": ("[core]\n\tautocrlf = input\n\tsafecrlf = true\n", ""),
        }
        self.start()
        self.ws.write("src/b.txt", "1\n")
        for name, (config, attributes) in cases.items():
            with self.subTest(name=name):
                self.user_config.write_text("", encoding="utf-8")
                self.ws.write(".gitattributes", attributes)
                self.ws.write("src/a.txt", "1\n")
                self.ws.write("src/b.txt", "1\n")
                base = self.commit()
                self.user_config.write_text(config, encoding="utf-8")
                self.ws.write("src/a.txt", "2\n")
                self.ws.write("src/b.txt", "2\r\n" if "input" in name else "1\n")
                os.utime(self.root / "src/b.txt", (1, 1))  # 日時が違えば、Git は内容を変換して比べる
                messages = self.newline_warnings()
                result = self.scope(base)[1]
                expected = ["src/a.txt", "src/b.txt"] if "input" in name else ["src/a.txt"]
                self.assertEqual((result["status"], [i["path"] for i in result["inside"]]), ("passed", expected))
                self.assertTrue(messages, "警告が出ない入力では、確かめたことにならない")

    def newline_warnings(self) -> str:
        """`core.safecrlf=false` を付けない同じ `git diff` の標準エラー出力（対照）。失敗すれば、その理由。"""
        try:
            return gitutil.run_git_with_messages(self.root, *UNSTAGED)[1]
        except gitutil.GitFailed as error:
            return str(error)

    @unittest.skipIf(sys.platform == "darwin", "macOS は UTF-8 でない名前を作れない")
    def test_path_that_is_not_utf8(self) -> None:
        base = self.start()
        with open(os.fsencode(self.root) + b"/src/\xff.txt", "wb"):
            pass
        self.assert_error(base, ("EXT-GIT-UNAVAILABLE", None))

    def make_below_root(self) -> None:
        """リポジトリの中の下のディレクトリ app を、ワークスペースにする。"""
        self.app = self.root / "app"
        shutil.rmtree(self.root / ".spec")
        self.ws.git("init", "-q")
        self.ws.write("app/.spec/bitz.yaml", BITZ_YAML)
        self.ws.write(f"app/{task_path(1)}", task_text(1))
        self.ws.write("app/src/a.txt", "1\n")
        self.ws.write("old.txt", "動かす内容\n")
        self.commit()

    def change_everything(self) -> dict[str, list[str]]:
        """外と中で、ステージした名前の変更、作業ツリーの変更、未追跡のファイルを作る。"""
        self.ws.git("mv", "old.txt", "app/src/moved.txt")
        self.ws.write("app/src/a.txt", "2\n")
        self.ws.write("app/src/資料 1.txt", "x")
        self.ws.write("app/other.txt", "x")
        self.ws.write("untracked.txt", "x")
        return {
            "inside": ["src/a.txt", "src/moved.txt", "src/資料 1.txt"],
            "outside": ["other.txt"],
            "outsideWorkspace": ["old.txt", "untracked.txt"],
        }

    def found(self) -> dict[str, list[str]]:
        result = self.scope("HEAD", cwd=self.app)[1]
        return {
            "inside": [item["path"] for item in result["inside"]],
            "outside": result["outside"],
            "outsideWorkspace": result["outsideWorkspace"],
        }

    def test_pathspec_environment(self) -> None:
        """パスの指定の解釈を変える環境変数で、結果が変わらない。"""
        self.make_below_root()
        expected = self.change_everything()
        self.assertEqual(self.found(), expected)
        for name in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
            with self.subTest(name=name), mock.patch.dict(os.environ, {name: "1"}):
                self.assertEqual(self.found(), expected)

    def test_user_settings(self) -> None:
        self.make_below_root()
        expected = self.change_everything()
        settings = (
            "[diff]\n\trelative = true\n\trenames = copies\n\tignoreSubmodules = all\n\tnoprefix = true\n\tmnemonicPrefix = true\n"
            "\tautoRefreshIndex = false\n"
            "[status]\n\tshowUntrackedFiles = no\n\trelativePaths = true\n"
            "[core]\n\tquotePath = true\n"
            "[color]\n\tui = always\n"
        )
        self.user_config.write_text(settings, encoding="utf-8")
        self.assertEqual(self.found(), expected)

    def test_touched_file_is_not_changed(self) -> None:
        """日時だけが変わったファイルは、利用者の設定によらず、変えたファイルにしない。"""
        base = self.start()
        self.user_config.write_text("[diff]\n\tautoRefreshIndex = false\n", encoding="utf-8")
        os.utime(self.root / "src/a.txt", (1, 1))
        result = self.scope(base)[1]
        self.assertEqual((result["status"], result["inside"]), ("passed", []))

    def test_start_below_the_workspace(self) -> None:
        self.make_below_root()
        expected = self.change_everything()
        self.assertEqual(self.found(), expected)
        self.app = self.app / "src"
        self.assertEqual(self.found(), expected)

    def test_dirty_submodule(self) -> None:
        """中に未追跡のファイルがあるサブモジュールは、ignore の設定によらず、その場所の1つのパスになる。"""
        base = self.start()
        self.ws.git("init", "-q", "src/module")
        self.ws.git("-C", "src/module", "commit", "-q", "--allow-empty", "-m", "m")
        commit = self.ws.git("-C", "src/module", "rev-parse", "HEAD").strip()
        self.ws.git("update-index", "--add", "--cacheinfo", f"160000,{commit},src/module")
        self.ws.write(".gitmodules", '[submodule "m"]\n\tpath = src/module\n\turl = ./m\n\tignore = all\n')
        self.ws.git("add", "--", ".gitmodules")
        self.ws.git("commit", "-q", "-m", "s")
        head = self.ws.git("rev-parse", "HEAD").strip()
        self.assertEqual(self.scope(head)[1]["inside"], [])
        self.ws.write("src/module/new.txt", "x")
        self.assertEqual(self.scope(head)[1]["inside"], [{"path": "src/module", "tasks": ["TASK-001"]}])
        self.assertEqual(self.scope(base)[1]["outside"], [".gitmodules"])


class Generated(ScopeCase):
    """手順5（§5.1）。"""

    def test_base_manifest_is_a_directory(self) -> None:
        self.ws.write(f"{MANIFEST}/x.txt", "x")
        base = self.start()
        shutil.rmtree(self.root / "docs")
        self.commit()
        self.assert_error(base, ("DOC-MANIFEST-INVALID", MANIFEST))

    def test_current_manifest_that_cannot_be_used(self) -> None:
        base = self.start()
        place = self.root / MANIFEST
        for content in (b"\xff", b"\xef\xbb\xbf" + manifest_text().encode(), b"[]", b"[" * 100000, manifest_text("../a").encode()):
            with self.subTest(content=content[:10]):
                self.ws.write(MANIFEST, content)
                self.assert_error(base, ("DOC-MANIFEST-INVALID", MANIFEST))
        place.unlink()
        place.mkdir()
        self.assert_error(base, ("DOC-MANIFEST-INVALID", MANIFEST))

    @unittest.skipIf(IS_ROOT, "root は読めないファイルを読める")
    def test_unreadable_manifest_and_config(self) -> None:
        self.ws.write(MANIFEST, manifest_text())
        self.ws.write(CONFIG, 'schemaVersion: "1.0"\n')
        base = self.start()
        for path, code in ((MANIFEST, "DOC-MANIFEST-INVALID"), (CONFIG, "DOC-CONFIG-SCHEMA")):
            place = self.root / path
            place.chmod(0)
            with self.subTest(path=path):
                self.assert_error(base, (code, path))
            place.chmod(0o644)

    def test_places_that_hold_no_manifest(self) -> None:
        """outputDir か拡張の設定の置き場が通常のファイルなら、管理マニフェストはない。"""
        base = self.start()
        self.ws.write("docs", "x")
        self.ws.write(".spec/extensions", "x")
        _, result = self.scope(base)
        self.assertEqual((result["outside"], result["excluded"]["generated"]), ([".spec/extensions", "docs"], []))

    def test_dangling_link_of_the_config_directory(self) -> None:
        """先に章立てマニフェストがなくても、出力先が決まらない。"""
        base = self.start()
        (self.root / ".spec/extensions").symlink_to("nowhere")
        self.assert_error(base, ("DOC-CONFIG-SCHEMA", CONFIG))
        linked = self.commit()
        (self.root / ".spec/extensions").unlink()
        self.assert_error(linked, ("DOC-CONFIG-SCHEMA", CONFIG))

    def test_base_config_that_is_not_a_file(self) -> None:
        self.ws.write(f"{CONFIG}/x", "x")
        base = self.start()
        shutil.rmtree(self.root / ".spec/extensions")
        self.assert_error(base, ("DOC-CONFIG-SCHEMA", CONFIG))

    def test_files_of_the_base_that_are_gone(self) -> None:
        """基準版の一覧は、今の版にないものだけを使う。親がファイルに替わったものも、ないものに数える。"""
        names = ("gone.md", "kept.md", "link.md", "sub/a.md", "a\0b.md")
        self.ws.write(MANIFEST, manifest_text(*names))
        for name in names[:4]:
            self.ws.write(f"docs/{name}", "1\n")
        base = self.start()
        shutil.rmtree(self.root / "docs")
        self.ws.write("docs/kept.md", "2\n")
        self.ws.write("docs/sub", "x")
        (self.root / "docs/link.md").symlink_to("nowhere")
        _, result = self.scope(base)
        self.assertEqual(result["excluded"]["generated"], [MANIFEST, "docs/gone.md", "docs/sub/a.md"])
        self.assertEqual(result["outside"], ["docs/kept.md", "docs/link.md", "docs/sub"])

    @unittest.skipIf(IS_ROOT, "root は中を調べられる")
    def test_file_whose_presence_is_unknown_is_compared(self) -> None:
        """一覧にあるファイルの有無を調べられなければ、生成物とせず、範囲の外として示す。"""
        self.ws.write("old/.bitz-doc-manifest.json", manifest_text("sub/a.md"))
        self.ws.write("old/sub/a.md", "1\n")
        self.ws.write(CONFIG, 'schemaVersion: "1.0"\noutputDir: old\n')
        base = self.start()
        self.ws.write(CONFIG, 'schemaVersion: "1.0"\n')
        self.ws.git("rm", "-q", "--cached", "old/sub/a.md")
        place = self.root / "old/sub"
        (place / "a.md").unlink()
        place.chmod(0o600)  # 中のファイルの有無が分からない。インデックスにもないので、Git は警告しない
        self.addCleanup(place.chmod, 0o755)
        _, result = self.scope(base)
        self.assertEqual(result["excluded"]["generated"], [])
        self.assertIn("old/sub/a.md", result["outside"])


class LeavesNoTrace(ScopeCase):
    """REQ-027:AC-08。ワークスペースのファイル、Git の参照、ステージした内容を変えない。"""

    def state(self) -> dict[str, Any]:
        files: dict[str, Any] = {}
        for path in sorted(self.root.rglob("*")):
            relative = path.relative_to(self.root)
            if relative.parts[0] == ".git" and relative.as_posix() != ".git/HEAD":
                continue
            info = path.lstat()
            content = os.readlink(path) if path.is_symlink() else path.read_bytes() if path.is_file() else None
            files[relative.as_posix()] = (info.st_mode, info.st_mtime_ns, content)
        return {
            "files": files,
            "references": self.ws.git("for-each-ref", "--format=%(refname) %(objectname)"),
            "reflog": self.ws.git("reflog", "--all"),
            "stage": self.ws.git("ls-files", "--stage", "-z"),
            "objects": self.ws.git("count-objects", "-v"),
            "stash": self.ws.git("stash", "list"),
        }

    def test_every_status(self) -> None:
        self.ws.write(MANIFEST, manifest_text("README.md"))
        base = self.start()
        self.ws.write("src/a.txt", "2\n")
        self.ws.git("add", "--", "src/a.txt")
        self.ws.write("src/a.txt", "3\n")
        self.ws.write("src/new.txt", "x")
        before = self.state()
        self.assertEqual(self.scope(base)[1]["status"], "passed")
        self.assertEqual(self.state(), before)
        self.ws.write("other.txt", "x")
        before = self.state()
        self.assertEqual(self.scope(base)[1]["status"], "failed")
        self.assertEqual(self.state(), before)
        self.assert_error("no-such-revision", ("EXT-BASE-UNAVAILABLE", None))
        self.assertEqual(self.state(), before)
        result = self.assert_error(base, ("EXT-TARGET-UNAVAILABLE", None), ids=("TASK-009", "TASK-001", "TASK-008"))
        message = result["diagnostics"][0]["message"]
        self.assertTrue("TASK-008" in message and "TASK-009" in message and "TASK-001" not in message, message)
        self.assertEqual(self.state(), before)
        self.ws.write(MANIFEST, "壊れた内容")
        before = self.state()
        self.assertEqual(self.scope(base)[1]["status"], "error")
        self.assertEqual(self.state(), before)


class CommandLine(ScopeCase):
    def test_core_is_called_without_the_base(self) -> None:
        base = self.start()
        self.scope(base)
        calls = [json.loads(line) for line in self.record.read_text(encoding="utf-8").splitlines()]
        self.assertEqual([call["argv"][0] for call in calls], ["doctor", "check"])
        self.assertEqual(calls[1], {"argv": ["check", "--full", "--format", "json"], "cwd": str(self.root.resolve())})

    def test_core_check_that_does_not_pass(self) -> None:
        base = self.start()
        for check in ({"status": "failed"}, {"status": "error"}, {}):
            with self.subTest(check=check):
                self.fake = make_fake_core(self.ws.tmp, check=check)
                self.assert_error(base, ("EXT-CORE-CHECK-FAILED", None))
        self.fake = make_fake_core(self.ws.tmp, check={"status": "passed_with_warnings"})
        self.assertEqual(self.scope(base)[0], 0)

    def test_arguments(self) -> None:
        for arguments in (["TASK-001"], ["--base", "HEAD", "--check"], ["--base", "--format"], ["REQ-001", "--base", "HEAD"], ["--base", "HEAD", "--format", "xml"]):
            with self.subTest(arguments=arguments):
                code, out, err = run_cli(["scope", *arguments], self.ws.tmp, self.fake)
                self.assertEqual((code, out), (4, ""))
                self.assertIn("引数の誤り", err)
        parsed = cli.parse_arguments(["scope", "TASK-002", "--base", "-x", "TASK-001"], SCHEMAS)
        self.assertEqual((parsed.command, parsed.task_ids, parsed.options), ("scope", ["TASK-002", "TASK-001"], {"--base": "-x"}))

    def test_help(self) -> None:
        self.assertIn("bitz-sdd scope [<TASK-ID>...] --base <リビジョン>", run_cli(["--help"], self.ws.tmp, self.fake)[1])


class TextForm(ScopeCase):
    def text(self, *arguments: str) -> tuple[int, str]:
        code, out, _ = run_cli(["scope", *arguments], self.root, self.fake)
        return code, out

    def test_order_and_contents(self) -> None:
        base = self.start()
        self.ws.write(task_path(2), task_text(2, changes="[lib/]", requires="[TASK-001]"))
        self.ws.write(task_path(3), task_text(3, changes="[]"))
        self.ws.write(MANIFEST, manifest_text())
        for path in ("src/b.txt", "lib/a.txt", ".spec/journal/TASK-001.md", ".spec/plans/PLAN-001.md"):
            self.ws.write(path, "x")
        self.ws.write(".spec/extensions/e/TASK-001/a.json", "x")
        self.ws.write(".spec/extensions/e/TASK-002/a.json", "x")
        code, out = self.text("--base", base)
        self.assertEqual(code, 1)
        lines = out.splitlines()
        expected = [
            "bitz-sdd scope: failed",
            f"基準版: {base}",
            "範囲の外のファイル: 1 件",
            "  lib/a.txt",
            "ワークスペースの外のファイル（リポジトリのルートからのパス）: 0 件",
            "比べた TASK: 2 件",
            f"  TASK-001 {task_path(1)}",
            f"  TASK-003 {task_path(3)}",
            "待っている TASK（比べていない）: 1 件",
            f"  TASK-002 {task_path(2)}（待っている相手: TASK-001）",
            "変更範囲に加えた項目: 2 件",
            "  TASK-002（基準版にない TASK）: lib/",
            "  TASK-003（基準版にない TASK）: 項目なし",
            "比べる TASK のものでない記録: 1 件",
            "  .spec/extensions/e/TASK-002/a.json（TASK-002）",
            "範囲の中のファイル: 1 件",
            "  src/b.txt（TASK-001）",
            "ほかの比べないファイル: 6 件",
        ]
        self.assertEqual(lines[: len(expected)], expected)
        self.assertEqual(
            [line.split(": ")[1] for line in lines[len(expected) :]],
            [".spec/journal/TASK-001.md", ".spec/plans/PLAN-001.md", ".spec/extensions/e/TASK-001/a.json", task_path(2), task_path(3), MANIFEST],
        )

    def test_no_compared_task(self) -> None:
        self.ws.git("init", "-q")
        base = self.commit()
        code, out = self.text("--base", base)
        self.assertEqual(code, 0)
        self.assertIn("比べる TASK がない", out)

    def test_control_characters_are_replaced(self) -> None:
        base = self.start()
        self.ws.write(task_path(2), task_text(2, changes='["x\\u2028\\e[0m"]'))
        self.ws.write("a\n\x1b[31m\u2029.txt", "x")
        self.ws.write(".spec/extensions/e/\x07.json", "x")
        _, out = self.text("--base", base)
        for shown in ("  a\ufffd\ufffd[31m\ufffd.txt\n", "x\ufffd\ufffd[0m\n", ".spec/extensions/e/\ufffd.json"):
            self.assertIn(shown, out)
        self.ws.write(".spec/tasks/b\x1b.md", "壊れた文書")
        _, out = self.text("--base", base)
        self.assertIn(".spec/tasks/b\ufffd.md", out)
        self.assertNotIn("\x1b", out)

    def test_error(self) -> None:
        self.start()
        code, out = self.text("TASK-001", "--base", "no-such-revision")
        self.assertEqual(code, 3)
        self.assertIn("比べていない（指定した TASK: TASK-001）", out)
        self.assertIn("EXT-BASE-UNAVAILABLE", out)
        self.assertNotIn("範囲の外のファイル", out)


if __name__ == "__main__":
    unittest.main()
