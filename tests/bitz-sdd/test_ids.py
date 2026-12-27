"""`bitz-sdd ids next` と `ids check` の、実際の Git のリポジトリを使う試験（spec/17_ids.md、REQ-034）。

受入れの fixture は1本の履歴しか作れないので、ブランチ、追跡参照、ほかのワークツリー、読めない場合をここで確かめる。
番号と重なりの判定の細かな場合は tests/unit/bitz-sdd/test_ids_rules.py で確かめる。
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from bitz_sdd import cli, gitutil
from bitz_sdd.schemas import default_schemas

from sddtestlib import BITZ_YAML, GIT_IDENTITY, TempWorkspace, codes, make_fake_core, run_cli

SCHEMAS = default_schemas()
IS_ROOT = os.geteuid() == 0
GIT_UNAVAILABLE = [("EXT-GIT-UNAVAILABLE", None, None)]
BASE_UNAVAILABLE = [("EXT-BASE-UNAVAILABLE", None, None)]


def task_path(name: str) -> str:
    return f".spec/tasks/{name}.md"


class IdsCase(unittest.TestCase):
    """TASK-001 のある最初のコミットを main に置いたリポジトリ。"""

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        self.tmp = Path(os.path.realpath(self.ws.tmp))
        self.root = self.tmp / "ws"
        self.record = self.tmp / "core.jsonl"
        self.core = make_fake_core(self.tmp, record=self.record)
        self.user_config = self.tmp / "gitconfig"
        self.user_config.write_text("", encoding="utf-8")
        isolated = {"GIT_CONFIG_GLOBAL": str(self.user_config), "GIT_CONFIG_NOSYSTEM": "1", "GIT_CEILING_DIRECTORIES": str(self.tmp)}
        patched = mock.patch.dict(os.environ, isolated)
        patched.start()
        self.addCleanup(patched.stop)
        self.git(self.root, "init", "-q", "-b", "main")
        self.first = self.commit(self.root, "TASK-001", ".spec/bitz.yaml")

    def git(self, place: Path, *args: str) -> str:
        environment = {**os.environ, **GIT_IDENTITY, "GIT_CONFIG_GLOBAL": os.devnull}
        done = subprocess.run(["git", "-C", str(place), *args], env=environment, capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, f"git {args}: {done.stderr}")
        return done.stdout.strip()

    def write(self, place: Path, name: str, content: str | bytes = "x\n") -> str:
        """文書を書き、ワークスペースのルートからのパスを返す。name に / があれば、そのままパスとする。"""
        path = name if "/" in name else task_path(name)
        target = place / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content if isinstance(content, bytes) else content.encode("utf-8"))
        return path

    def commit(self, place: Path, *names: str) -> str:
        """文書を加えてコミットし、その ID を返す。すでにあるファイルは中身を変えない。"""
        for name in names:
            path = name if "/" in name else task_path(name)
            if not os.path.lexists(place / path):
                self.write(place, name)
            self.git(place, "add", "--", path)
        self.git(place, "commit", "-q", "--allow-empty", "-m", "c")
        return self.git(place, "rev-parse", "HEAD")

    def worktree(self, name: str, *options: str) -> Path:
        """ワークスペースの外に、ワークツリーを加える。既定は、main から分かれた同じ名前のブランチとする。"""
        place = self.tmp / name
        self.git(self.root, "worktree", "add", "-q", *(options or ("-b", name, str(place), "main")))
        return place

    def run_json(self, place: Path, *arguments: str) -> dict[str, Any]:
        code, out, err = run_cli(["ids", *arguments, "--format", "json"], place, self.core)
        self.assertTrue(out, err)
        result = json.loads(out)
        SCHEMAS.ids_result_validator.validate(result)
        self.assertEqual(code, {"passed": 0, "failed": 1, "error": 3}[result["status"]])
        # 絶対パスを出さない。Git の文言をそのまま引く理由（リポジトリを開けない場合など）だけを除く
        reasons = [item["message"] for item in result["diagnostics"] if "fatal:" not in item["message"]]
        shown = json.dumps([{**result, "diagnostics": []}, reasons], ensure_ascii=False)
        self.assertNotIn(str(self.tmp), shown)
        self.assertFalse(self.record.exists(), "Core を呼び出した")
        return result

    def next(self, kind: str = "TASK", *, at: Path | None = None) -> dict[str, Any]:
        return self.run_json(at or self.root, "next", kind)

    def check(self, base: str = "main", *, at: Path | None = None) -> dict[str, Any]:
        return self.run_json(at or self.root, "check", "--base", base)

    def assert_both(self, expected: list[tuple[str, str | None, int | None]], *, at: Path | None = None, base: str = "main") -> None:
        """どちらのコマンドも、同じ1件の診断で止まる。"""
        self.assertEqual((codes(self.next(at=at)), codes(self.check(base, at=at))), (expected, expected))

    def places(self, result: dict[str, Any]) -> list[tuple[str, str, str, str | None, str, bool | None]]:
        """重なりの ID と場所。"""
        return [
            (item["id"], found["place"]["kind"], found["place"]["name"], found["place"]["worktree"], found["path"], found["same"])
            for item in result["overlaps"]
            for found in item["found"]
        ]

    def added(self, result: dict[str, Any]) -> list[str]:
        return [item["id"] for item in result["added"]]

    def lose(self, revision: str) -> Path:
        """オブジェクトを1つ消し、その場所を返す。"""
        object_id = self.git(self.root, "rev-parse", revision)
        place = self.root / ".git/objects" / object_id[:2] / object_id[2:]
        place.unlink()
        return place


class SameNumber(IdsCase):
    """同じ番号を、別の文書に使った場面（REQ-034:AC-04）。"""

    def test_two_worktrees_use_the_same_number(self) -> None:
        """TASK-074 の場面。どちらもコミットしていない時、片方だけの時、どちらもコミットした後の、どこでも見つける。"""
        other = self.worktree("other")
        ours, theirs = self.write(self.root, "TASK-074-a", "a\n"), self.write(other, "TASK-074-b", "b\n")
        files = ("TASK-074", "worktree-files", "other", "../other", theirs, False)
        both = [
            ("TASK-074", "branch", "other", None, theirs, False),
            files,
            ("TASK-074", "worktree-head", "other", "../other", theirs, False),
        ]
        for name, change, expected in (
            ("uncommitted", None, [files]),
            ("theirs", other, both),
            ("both", self.root, both),
        ):
            with self.subTest(name=name):
                if change is not None:
                    self.commit(change, "TASK-074-b" if change == other else "TASK-074-a")
                result = self.check(self.first)
                self.assertEqual((result["status"], self.places(result)), ("failed", expected))
                self.assertEqual(result["overlaps"][0]["paths"], [ours])
                self.assertEqual(result["added"], [{"id": "TASK-074", "paths": [ours]}])
        mirrored = self.check(self.first, at=other)
        self.assertEqual({(k, n, w, p) for _, k, n, w, p, _ in self.places(mirrored)}, {
            ("branch", "main", None, ours),
            ("worktree-files", "main", ".", ours),
            ("worktree-head", "main", ".", ours),
        })
        self.assertEqual(self.next()["ids"], ["TASK-075"])
        self.assertEqual(self.next(at=other)["ids"], ["TASK-075"])

    def test_only_ours_is_committed(self) -> None:
        other = self.worktree("other")
        self.write(other, "TASK-074-b")
        self.commit(self.root, "TASK-074-a")
        result = self.check(self.first)
        self.assertEqual([place[1:4] for place in self.places(result)], [("worktree-files", "other", "../other")])

    def test_the_number_was_merged_to_the_target_first(self) -> None:
        """統合先に先に入った番号を、統合先の先端を --base に渡しても見つける。渡したコミットとではなく、merge base と比べるためである。"""
        feature = self.worktree("feature")
        self.write(feature, "TASK-002-ours", "a\n")
        self.git(self.root, "checkout", "-q", "--detach")
        self.git(self.root, "checkout", "-q", "-b", "spare")
        tip = self.commit(self.root, "TASK-002-theirs")
        self.git(self.root, "update-ref", "refs/remotes/origin/main", tip)
        self.git(self.root, "checkout", "-q", "main")
        self.git(self.root, "branch", "-q", "-D", "spare")
        for committed in (False, True):
            with self.subTest(committed=committed):
                if committed:
                    self.commit(feature, "TASK-002-ours")
                result = self.check("origin/main", at=feature)
                self.assertEqual((result["status"], result["base"]), ("failed", [self.first]))
                self.assertEqual(self.places(result), [("TASK-002", "remote", "origin/main", None, task_path("TASK-002-theirs"), False)])

    def test_every_overlap_is_shown(self) -> None:
        other = self.worktree("other")
        for name in ("TASK-1000", "TASK-999", ".spec/plans/PLAN-002.md", ".spec/decisions/a/ADR-002.md"):
            self.write(self.root, name)
            self.write(other, name)
        self.write(other, "TASK-999-b")
        result = self.check()
        self.assertEqual([item["id"] for item in result["overlaps"]], ["ADR-002", "PLAN-002", "TASK-1000", "TASK-999"])
        self.assertEqual([found["path"] for found in result["overlaps"][3]["found"]], [task_path("TASK-999-b"), task_path("TASK-999")])

    def test_digits_are_part_of_the_id(self) -> None:
        self.write(self.worktree("other"), "TASK-0002")
        self.write(self.root, "TASK-002")
        self.assertEqual(self.check()["status"], "passed")
        self.assertEqual([item["id"] for item in self.next()["max"]["found"]], ["TASK-0002", "TASK-002"])


class Inherited(IdsCase):
    """引き継いだ文書は重なりとしない（REQ-034:AC-06）。"""

    def test_branch_that_was_sent_and_branch_that_left(self) -> None:
        self.git(self.root, "checkout", "-q", "-b", "feature")
        sent = self.commit(self.root, "TASK-002")
        self.git(self.root, "update-ref", "refs/remotes/origin/feature", sent)
        child = self.worktree("child", "-b", "child", str(self.tmp / "child"), "feature")
        self.commit(child, "TASK-003")
        self.write(self.root, "TASK-002", "後で直した\n")
        self.commit(self.root, "TASK-002", "TASK-004")
        self.write(child, "TASK-002", "別に直した\n")
        for place, ids in ((self.root, ["TASK-002", "TASK-004"]), (child, ["TASK-002", "TASK-003"])):
            with self.subTest(place=place.name):
                result = self.check(at=place)
                self.assertEqual((result["status"], self.added(result), result["overlaps"]), ("passed", ids, []))
                self.assertEqual(result["places"], {"refs": 4, "worktreeHeads": 2, "worktreeFiles": 2})

    def test_target_that_has_our_commit(self) -> None:
        """統合先がマージコミットで取り込んだ後に、新しい番号だけを見る。"""
        self.git(self.root, "checkout", "-q", "-b", "feature")
        self.commit(self.root, "TASK-002")
        merged = self.worktree("merged", "--detach", str(self.tmp / "merged"), "main")
        self.git(merged, "merge", "-q", "--no-ff", "-m", "m", "feature")
        self.git(self.root, "update-ref", "refs/heads/main", self.git(merged, "rev-parse", "HEAD"))
        self.write(self.root, "TASK-003")
        result = self.check()
        self.assertEqual((result["status"], self.added(result)), ("passed", ["TASK-003"]))

    def test_uncommitted_document_that_another_branch_also_added(self) -> None:
        """merge base が HEAD 自身でも、HEAD にない ID なら重なりとする。"""
        other = self.worktree("other")
        self.commit(other, "TASK-002")
        self.write(self.root, "TASK-002")
        self.assertEqual(self.check()["base"], [self.first])
        self.assertEqual({place[1] for place in self.places(self.check())}, {"branch", "worktree-head", "worktree-files"})

    def test_rewritten_commit_is_shown(self) -> None:
        """作り直したコミットは履歴がつながらないので、同じ文書でも示し、中身が同じことを示す（§7）。"""
        self.git(self.root, "checkout", "-q", "-b", "feature")
        self.commit(self.root, "TASK-002")
        self.git(self.root, "branch", "old")
        self.git(self.root, "commit", "-q", "--amend", "-m", "別の文")
        self.assertEqual(self.places(self.check()), [("TASK-002", "branch", "old", None, task_path("TASK-002"), True)])


class Bases(IdsCase):
    """基準版（§4.1）。"""

    def cross(self) -> tuple[Path, list[str]]:
        """main と other が互いを取り込み、merge base が2つになる履歴。片方に TASK-002、もう片方に TASK-003 がある。"""
        other = self.worktree("other")
        ours, theirs = self.commit(self.root, "TASK-002"), self.commit(other, "TASK-003")
        self.git(self.root, "merge", "-q", "--no-ff", "-m", "m", theirs)
        self.git(other, "merge", "-q", "--no-ff", "-m", "m", ours)
        return other, sorted((ours, theirs))

    def test_two_bases(self) -> None:
        other, bases = self.cross()
        self.write(self.root, "TASK-004")
        result = self.check("other")
        self.assertEqual((result["status"], result["base"], self.added(result)), ("passed", bases, ["TASK-004"]))
        self.commit(other, "TASK-004-b")
        self.assertEqual({place[4] for place in self.places(self.check("other"))}, {task_path("TASK-004-b")})

    def test_document_in_only_one_of_two_merge_bases_is_inherited(self) -> None:
        self.cross()
        result = self.check(self.first)
        self.assertEqual((result["status"], result["base"], self.added(result)), ("passed", [self.first], ["TASK-002", "TASK-003"]))

    def test_unrelated_history(self) -> None:
        """つながらない履歴の場所は、merge base がないので重なりとする。基準版に渡せば止まる。"""
        alone = self.worktree("alone", "--detach", str(self.tmp / "alone"), "main")
        self.git(alone, "checkout", "-q", "--orphan", "alone")
        self.commit(alone, "TASK-002")
        self.assertEqual(self.check()["status"], "passed")
        self.write(self.root, "TASK-002")
        self.assertEqual({place[1:3] for place in self.places(self.check())}, {
            ("branch", "alone"), ("worktree-files", "alone"), ("worktree-head", "alone"),
        })
        self.assertEqual(codes(self.check("alone")), BASE_UNAVAILABLE)

    def test_values(self) -> None:
        self.git(self.root, "tag", "-a", "-m", "t", "v1")
        second = self.commit(self.root, "TASK-002")
        for value, base in (("v1", self.first), ("HEAD~1", self.first), ("HEAD", second), (self.first, self.first), ("main@{0}", second)):
            with self.subTest(value=value):
                self.assertEqual(self.check(value)["base"], [base])
        outside = self.tmp / "written"
        for value in ("", " ", "no-such", "f" * 40, "HEAD:.spec", "-q", "-h", f"-o{outside}", "^HEAD", "HEAD^@", "main..HEAD", "main main"):
            with self.subTest(value=value):
                self.assertEqual(codes(self.check(value)), BASE_UNAVAILABLE)
        self.assertFalse(outside.exists())

    def test_tag_and_branch_of_the_same_name(self) -> None:
        self.commit(self.root, "TASK-002")
        self.git(self.root, "branch", "same")
        self.git(self.root, "tag", "same", self.first)
        self.assertEqual(codes(self.check("same")), BASE_UNAVAILABLE)
        self.user_config.write_text("[core]\n\twarnAmbiguousRefs = false\n", encoding="utf-8")
        self.assertEqual(codes(self.check("same")), BASE_UNAVAILABLE)
        self.assertEqual(self.check("refs/heads/same")["status"], "passed")

    def test_no_commit_yet(self) -> None:
        shutil.rmtree(self.root / ".git")
        self.git(self.root, "init", "-q", "-b", "main")
        result = self.next()
        self.assertEqual((result["ids"], result["places"]), (["TASK-002"], {"refs": 0, "worktreeHeads": 0, "worktreeFiles": 1}))
        self.assertEqual(result["max"]["found"][0]["place"], {"kind": "worktree-files", "name": "main", "worktree": "."})
        for value in ("HEAD", "main"):
            self.assertEqual(codes(self.check(value)), BASE_UNAVAILABLE)

    def test_no_commit_yet_in_the_current_worktree(self) -> None:
        alone = self.worktree("alone", "--detach", str(self.tmp / "alone"), "main")
        self.git(alone, "checkout", "-q", "--orphan", "alone")
        self.assertEqual(codes(self.check(at=alone)), BASE_UNAVAILABLE)
        self.assertEqual(self.next(at=alone)["ids"], ["TASK-002"])


class Unreadable(IdsCase):
    """読めないものがあれば、通過とせずに止まる（REQ-034:AC-09、AC-10）。"""

    def test_shallow_clone(self) -> None:
        self.commit(self.root, "TASK-002")
        clone = self.tmp / "clone"
        self.git(self.tmp, "clone", "-q", "--depth", "1", f"file://{self.root}", str(clone))
        for base in ("HEAD", "no-such"):  # 基準版を決める前に止まる
            result = self.check(base, at=clone)
            self.assertEqual(codes(result), GIT_UNAVAILABLE)
            self.assertIn("git fetch --unshallow", result["diagnostics"][0]["message"])
        self.assertEqual(self.next(at=clone)["ids"], ["TASK-003"])
        self.git(clone, "fetch", "-q", "--unshallow")
        self.assertEqual(self.check("HEAD", at=clone)["status"], "passed")

    def test_broken_references(self) -> None:
        """壊れた参照は、Git が警告だけを出して一覧から抜く。"""
        for name in ("refs/heads/broken", "refs/remotes/origin/broken"):
            for content in ("garbage\n", "1" * 40 + "\n", ""):
                with self.subTest(name=name, content=content):
                    place = self.root / ".git" / name
                    place.parent.mkdir(parents=True, exist_ok=True)
                    place.write_text(content, encoding="utf-8")
                    self.assert_both(GIT_UNAVAILABLE)
                    place.unlink()
        self.assertEqual(self.check()["status"], "passed")

    def test_broken_head_of_another_worktree(self) -> None:
        self.worktree("other")
        head = self.root / ".git/worktrees/other/HEAD"
        for content in ("garbage\n", "1" * 40 + "\n", "ref: refs/heads/\n"):
            with self.subTest(content=content):
                head.write_text(content, encoding="utf-8")
                self.assert_both(GIT_UNAVAILABLE)

    def test_broken_head_of_the_current_worktree(self) -> None:
        other = self.worktree("other")
        head = self.root / ".git/worktrees/other/HEAD"
        head.write_text("1" * 40 + "\n", encoding="utf-8")
        self.assertEqual(codes(self.next(at=other)), GIT_UNAVAILABLE)
        self.assertEqual(codes(self.check(at=other)), BASE_UNAVAILABLE)
        head.write_text("garbage\n", encoding="utf-8")
        for result in (self.next(at=other), self.check(at=other)):
            self.assertEqual(result["status"], "error")

    def test_lost_trees(self) -> None:
        """基準版の木がなければ EXT-BASE-UNAVAILABLE、ほかの場所の木がなければ EXT-GIT-UNAVAILABLE。"""
        self.git(self.root, "checkout", "-q", "-b", "feature")
        self.commit(self.root, "TASK-002")
        self.git(self.root, "branch", "other", "main")
        self.git(self.root, "checkout", "-q", "other")
        self.commit(self.root, "TASK-003")
        self.git(self.root, "checkout", "-q", "feature")
        for revision, expected in (("main:.spec/tasks", BASE_UNAVAILABLE), ("other:.spec/tasks", GIT_UNAVAILABLE), ("other^{tree}", GIT_UNAVAILABLE)):
            with self.subTest(revision=revision):
                data = (self.root / ".git/objects" / (i := self.git(self.root, "rev-parse", revision))[:2] / i[2:]).read_bytes()
                place = self.lose(revision)
                self.assertEqual((codes(self.check()), codes(self.next())), (expected, GIT_UNAVAILABLE))
                place.write_bytes(data)
        self.assertEqual(self.check()["status"], "passed")

    def test_lost_history(self) -> None:
        """履歴のコミットが欠けると、merge-base は終了コード1で終わる。merge base がないこととは区別する。"""
        middle = self.commit(self.root, "TASK-002")
        other = self.worktree("other")
        self.git(other, "commit", "-q", "--allow-empty", "-m", "c")
        lost = self.commit(other, "TASK-005")
        self.commit(other, "TASK-006")
        self.write(self.root, "TASK-003")
        self.lose(lost)
        self.assertEqual(self.check(middle)["status"], "passed")  # 要らない merge base のためには止まらない
        self.assertEqual(codes(self.check("other")), BASE_UNAVAILABLE)
        self.write(self.root, "TASK-006")
        result = self.check(middle)
        self.assertEqual(codes(result), GIT_UNAVAILABLE)
        self.assertIn("merge base", result["diagnostics"][0]["message"])
        self.assertEqual(self.next()["ids"], ["TASK-007"])

    def test_partial_clone_does_not_fetch(self) -> None:
        self.git(self.root, "checkout", "-q", "-b", "other")
        self.commit(self.root, "TASK-002")
        self.git(self.root, "checkout", "-q", "main")
        self.git(self.root, "config", "uploadpack.allowFilter", "true")
        self.git(self.root, "config", "uploadpack.allowAnySHA1InWant", "true")
        clone = self.tmp / "clone"
        self.git(self.tmp, "clone", "-q", "--filter=tree:0", f"file://{self.root}", str(clone))

        def missing() -> list[str]:
            lines = self.git(clone, "rev-list", "--objects", "--all", "--missing=print").splitlines()
            return [line for line in lines if line.startswith("?")]

        before = missing()
        self.assertTrue(before)
        self.assert_both(GIT_UNAVAILABLE, at=clone, base="HEAD")
        self.assertEqual(missing(), before)

    @unittest.skipIf(IS_ROOT, "root は読めないディレクトリを読める")
    def test_places_without_permission(self) -> None:
        other = self.worktree("other")
        for worktree, path in ((self.root, ".spec/tasks"), (other, ".spec/tasks"), (other, ".spec/tasks/deep"), (other, ".spec"), (other, "")):
            place = worktree / path
            place.mkdir(exist_ok=True)
            self.addCleanup(place.chmod, 0o755)
            for mode in (0o000, 0o200, 0o600):  # 何もできない、一覧を取れない、一覧は取れるが中を調べられない
                with self.subTest(worktree=worktree.name, path=path, mode=oct(mode)):
                    if mode == 0o600 and path == ".spec/tasks/deep":
                        self.write(other, ".spec/tasks/deep/TASK-005.md")
                    place.chmod(mode)
                    self.assert_both(GIT_UNAVAILABLE)
                    place.chmod(0o755)

    @unittest.skipIf(IS_ROOT, "root は読めないディレクトリを読める")
    def test_unneeded_place_does_not_stop_next(self) -> None:
        place = self.root / ".spec/notes"
        place.mkdir()
        place.chmod(0)
        self.addCleanup(place.chmod, 0o755)
        self.assertEqual(self.next()["status"], "passed")
        self.assertEqual(codes(self.next("NOTE")), GIT_UNAVAILABLE)
        self.assertEqual(codes(self.check()), GIT_UNAVAILABLE)

    @unittest.skipIf(IS_ROOT, "root は読めないディレクトリを読める")
    def test_worktree_whose_presence_is_unknown(self) -> None:
        """ディレクトリがあるかを確かめられなければ、ないものとしない。"""
        parent = self.tmp / "hidden"
        parent.mkdir()
        self.worktree("other", "-b", "other", str(parent / "other"), "main")
        parent.chmod(0)
        self.addCleanup(parent.chmod, 0o755)
        self.assert_both(GIT_UNAVAILABLE)

    @unittest.skipIf(sys.platform == "darwin", "macOS は UTF-8 でない名前を作れない")
    def test_name_that_is_not_utf8(self) -> None:
        directory = os.fsencode(self.root / ".spec/tasks")
        with open(directory + b"/memo-\xff.md", "wb"):
            pass
        self.assertEqual((self.next()["status"], self.check()["status"]), ("passed", "passed"))
        with open(directory + b"/TASK-002-\xff.md", "wb"):
            pass
        self.assert_both(GIT_UNAVAILABLE)
        self.assertEqual(self.next("REQ")["status"], "passed")

    @unittest.skipIf(sys.platform == "darwin", "macOS は UTF-8 でない名前を作れない")
    def test_git_output_that_is_not_utf8(self) -> None:
        """ほかのブランチの木か、参照の一覧を UTF-8 として読めなければ止まる。"""
        other = self.worktree("other")
        name = os.fsdecode(b".spec/tasks/TASK-002-\xff.md")
        with open(os.fsencode(other / name), "wb"):
            pass
        self.git(other, "add", "--", name)
        self.commit(other)
        self.git(self.root, "worktree", "remove", "--force", str(other))
        self.assert_both(GIT_UNAVAILABLE)
        self.git(self.root, "branch", "-q", "-D", "other")
        self.assertEqual((self.next()["status"], self.check()["status"]), ("passed", "passed"))
        self.git(self.root, "update-ref", os.fsdecode(b"refs/heads/\xff"), self.first)
        self.assert_both(GIT_UNAVAILABLE)

    def test_outside_of_a_repository(self) -> None:
        shutil.rmtree(self.root / ".git")
        self.assert_both(GIT_UNAVAILABLE, base="no-such")

    def test_git_that_cannot_be_used(self) -> None:
        empty = self.tmp / "empty"
        empty.mkdir()
        with mock.patch.dict(os.environ, {"PATH": str(empty)}):
            self.assert_both(GIT_UNAVAILABLE)
        with mock.patch.dict(os.environ, {"GIT_TEST_ASSUME_DIFFERENT_OWNER": "1"}):  # 所有者の検査で拒まれる
            self.assert_both(GIT_UNAVAILABLE)

    def test_workspace(self) -> None:
        self.assert_both([("EXT-WORKSPACE-MISSING", None, None)], at=self.tmp)
        self.write(self.root, ".spec/bitz.yaml", BITZ_YAML + "multiWorkspace:\n  members: []\n")
        self.assert_both([("EXT-MULTI-UNSUPPORTED", ".spec/bitz.yaml", None)])


class Worktrees(IdsCase):
    """見る場所（§3）と、結果での示し方（REQ-034:AC-07、AC-08）。"""

    def test_references_that_are_not_places(self) -> None:
        second = self.commit(self.root, "TASK-009")
        self.git(self.root, "tag", "v1")
        self.git(self.root, "tag", "-a", "-m", "t", "v2")
        self.git(self.root, "update-ref", "refs/other/x", second)
        self.git(self.root, "reset", "-q", "--keep", self.first)
        self.assertEqual(self.next()["ids"], ["TASK-002"])
        self.git(self.root, "update-ref", "refs/remotes/origin/main", self.first)
        self.git(self.root, "symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
        self.git(self.root, "symbolic-ref", "refs/heads/alias", "refs/heads/main")
        self.git(self.root, "update-ref", "refs/remotes/origin/tag", self.git(self.root, "rev-parse", "v2^{tag}"))
        self.git(self.root, "update-ref", "refs/remotes/origin/tree", self.git(self.root, "rev-parse", "HEAD^{tree}"))
        for result in (self.next(), self.check()):
            self.assertEqual(result["places"], {"refs": 2, "worktreeHeads": 1, "worktreeFiles": 1})
        self.assertEqual(
            [(found["place"]["kind"], found["place"]["name"]) for found in self.next()["max"]["found"]],
            [("branch", "main"), ("remote", "origin/main"), ("worktree-files", "main"), ("worktree-head", "main")],
        )

    def test_reference_name_with_a_line_separator(self) -> None:
        self.git(self.root, "branch", "a\u2028b\u0085c")
        self.assertEqual(self.check()["places"]["refs"], 2)

    def test_detached_head(self) -> None:
        """切り離した HEAD のコミットは、どのブランチにもなくても見る。名前はコミットの ID で示す。"""
        other = self.worktree("other", "--detach", str(self.tmp / "other"), "main")
        commit = self.commit(other, "TASK-007")
        self.git(other, "rm", "-q", "--cached", task_path("TASK-007"))
        (other / task_path("TASK-007")).unlink()
        result = self.next()
        place = {"kind": "worktree-head", "name": commit, "worktree": "../other"}
        self.assertEqual((result["ids"], result["max"]["found"]), (["TASK-008"], [{"id": "TASK-007", "place": place, "path": task_path("TASK-007")}]))
        self.write(self.root, "TASK-007")
        self.assertEqual([place[1:4] for place in self.places(self.check())], [("worktree-head", commit, "../other")])
        self.write(other, "TASK-009")
        self.assertEqual(self.check(at=other)["status"], "passed")

    def test_worktree_without_a_commit(self) -> None:
        """コミットのないワークツリーは、ファイルだけを見て、いつも重なりとする。"""
        other = self.worktree("other", "--detach", str(self.tmp / "other"), "main")
        self.git(other, "checkout", "-q", "--orphan", "new")
        self.commit(self.root, "TASK-002")
        self.write(other, "TASK-002")
        result = self.check(self.first)
        self.assertEqual(self.places(result), [("TASK-002", "worktree-files", "new", "../other", task_path("TASK-002"), True)])
        self.assertEqual(result["places"], {"refs": 1, "worktreeHeads": 1, "worktreeFiles": 2})

    def test_worktree_without_a_directory(self) -> None:
        """HEAD のコミットは見て、ファイルを見られなかったことを示す。コミットもなければ、どちらも見ない。"""
        gone = self.worktree("gone")
        self.commit(gone, "TASK-007")
        empty = self.worktree("empty", "--detach", str(self.tmp / "empty"), "main")
        self.git(empty, "checkout", "-q", "--orphan", "new")
        shutil.rmtree(gone)
        shutil.rmtree(empty)
        empty.write_text("ディレクトリでない", encoding="utf-8")
        unseen = [{"name": "gone", "worktree": "../gone"}, {"name": "new", "worktree": "../empty"}]
        self.write(self.root, "TASK-007")
        for result in (self.next(), self.check()):
            self.assertEqual((result["unseen"], result["places"]), (unseen, {"refs": 2, "worktreeHeads": 2, "worktreeFiles": 1}))
        self.assertEqual(self.next()["ids"], ["TASK-008"])
        self.assertEqual([place[1:3] for place in self.places(self.check())], [("branch", "gone"), ("worktree-head", "gone")])
        for arguments in (["next", "TASK"], ["check", "--base", "main"]):
            _, out, _ = run_cli(["ids", *arguments], self.root, self.core)
            self.assertIn("ディレクトリがなく、ファイルを見られなかったワークツリー: 2 件\n  gone（../gone）\n  new（../empty）\n", out)

    def test_worktree_that_lost_its_link(self) -> None:
        """ディレクトリがあれば、中に .git がなくてもファイルを見る。"""
        other = self.worktree("other")
        self.write(other, "TASK-005")
        (other / ".git").unlink()
        result = self.next()
        self.assertEqual((result["ids"], result["unseen"]), (["TASK-006"], []))

    def test_bare_repository(self) -> None:
        bare = self.tmp / "bare.git"
        self.git(self.tmp, "clone", "-q", "--bare", str(self.root), str(bare))
        first, second = self.tmp / "first", self.tmp / "second"
        self.git(bare, "worktree", "add", "-q", str(first), "main")
        self.git(bare, "worktree", "add", "-q", "-b", "other", str(second))
        self.write(second, "TASK-002")
        self.write(first, "TASK-002")
        result = self.check(at=first)
        self.assertEqual([place[1:4] for place in self.places(result)], [("worktree-files", "other", "../second")])
        self.assertEqual(result["places"], {"refs": 2, "worktreeHeads": 2, "worktreeFiles": 2})

    def test_separate_git_directory(self) -> None:
        """一覧が Git のディレクトリを示す、サブモジュールと --separate-git-dir のリポジトリ。"""
        outer = self.tmp / "outer"
        outer.mkdir()
        self.git(outer, "init", "-q", "-b", "main")
        self.git(outer, "-c", "protocol.file.allow=always", "submodule", "--quiet", "add", f"file://{self.root}", "sub")
        separate = self.tmp / "separate"
        self.git(self.tmp, "clone", "-q", f"--separate-git-dir={self.tmp / 'store'}", f"file://{self.root}", str(separate))
        for place, added in ((outer / "sub", self.tmp / "sub-added"), (separate, self.tmp / "separate-added")):
            with self.subTest(place=place.name):
                self.write(place, "TASK-002", "a\n")
                result = self.next(at=place)
                self.assertEqual((result["ids"], result["max"]["found"][0]["place"]["worktree"]), (["TASK-003"], "."))
                self.git(place, "worktree", "add", "-q", "-b", "added", str(added))
                self.write(added, "TASK-002", "b\n")
                result = self.check(at=place)
                self.assertEqual([p[1:3] for p in self.places(result)], [("worktree-files", "added")])
                self.assertEqual(self.places(result)[0][3], os.path.relpath(added, place))
                self.assert_both(GIT_UNAVAILABLE, at=added)  # メインのワークツリーのファイルの場所が分からない

    def test_git_directory_of_the_usual_name_elsewhere(self) -> None:
        """今のワークツリーが一覧にない。今のファイルを見落としたまま、結果を出さない。"""
        store = self.tmp / "store"
        store.mkdir()
        place = self.tmp / "place"
        self.git(self.tmp, "clone", "-q", f"--separate-git-dir={store / '.git'}", f"file://{self.root}", str(place))
        self.assert_both(GIT_UNAVAILABLE, at=place)

    def test_main_worktree_is_moved_by_the_configuration(self) -> None:
        other = self.worktree("other")
        self.assertEqual(self.next(at=other)["status"], "passed")
        self.git(self.root, "config", "core.worktree", str(self.root))
        self.assert_both(GIT_UNAVAILABLE, at=other)
        self.assertEqual(self.next()["status"], "passed")

    def test_workspace_below_the_root_and_a_link_to_it(self) -> None:
        """どの場所でも、リポジトリのルートから同じ位置だけを見る。名前が特別な形でも、書かれたとおりに扱う。"""
        for name in ("app", ":(top)*x", "日本 語"):
            with self.subTest(name=name):
                place = self.root / name
                self.write(place, ".spec/bitz.yaml", BITZ_YAML)
                self.git(self.root, "--literal-pathspecs", "add", "--", f"{name}/.spec/bitz.yaml")
                self.git(self.root, "commit", "-q", "-m", "c")
                base = self.git(self.root, "rev-parse", "HEAD")
                other = self.tmp / f"other-{len(name)}"
                self.git(self.root, "worktree", "add", "-q", "--detach", str(other), "main")
                self.write(other / name, "TASK-002")
                self.write(other, "TASK-050")
                self.git(other, "--literal-pathspecs", "add", "--", f"{name}/{task_path('TASK-002')}", task_path("TASK-050"))
                self.git(other, "commit", "-q", "-m", "c")
                self.write(place, "TASK-002")
                link = self.tmp / f"link-{len(name)}"
                link.symlink_to(place)
                for arguments in ((place, ()), (place / ".spec/tasks", ()), (self.tmp, ("--workspace", str(link)))):
                    at, options = arguments
                    self.assertEqual(self.run_json(at, "next", "TASK", *options)["ids"], ["TASK-003"])
                    result = self.run_json(at, "check", "--base", base, *options)
                    self.assertEqual([p[1] for p in self.places(result)], ["worktree-files", "worktree-head"])
                    self.assertEqual({p[3:5] for p in self.places(result)}, {(f"../{other.name}", task_path("TASK-002"))})

    def test_places_that_are_links(self) -> None:
        """置き場かその途中がシンボリックリンクなら文書は0件とし、文書のリンクはたどらずに文書とする。"""
        other = self.worktree("other")
        self.write(other, "TASK-005")
        self.commit(other, "TASK-005")
        (other / ".spec/tasks").rename(other / "real")
        (other / ".spec/tasks").symlink_to("../real")
        (self.root / task_path("TASK-005")).symlink_to("/no-such-place")
        result = self.check()
        self.assertEqual([place[1::4] for place in self.places(result)], [("branch", None), ("worktree-head", None)])
        self.git(other, "rm", "-q", "-r", "--cached", ".spec/tasks")
        self.commit(other, ".spec/tasks", "real/TASK-005.md")
        self.assertEqual(self.check()["overlaps"], [])
        self.assertEqual(self.next()["ids"], ["TASK-006"])

    def test_link_above_the_place(self) -> None:
        """置き場の途中（.spec）がシンボリックリンクのワークツリーでも、ファイルの文書は0件とする。"""
        other = self.worktree("other")
        self.write(self.root, "TASK-005")
        self.write(other, "TASK-005")
        self.assertEqual([place[1] for place in self.places(self.check())], ["worktree-files"])
        (other / ".spec").rename(other / "real")
        (other / ".spec").symlink_to("real")
        self.assertEqual(self.check()["overlaps"], [])

    def test_entries_of_other_kinds(self) -> None:
        """木のサブモジュールとシンボリックリンク、無視の設定に当たるファイルも文書とする。ディレクトリは文書としない。"""
        other = self.worktree("other")
        self.git(other, "update-index", "--add", "--cacheinfo", f"160000,{self.first},{task_path('TASK-006')}")
        (other / task_path("TASK-005")).symlink_to("TASK-001.md")
        self.commit(other, "TASK-005")
        self.write(self.root, ".gitignore", "TASK-*\n")
        for name in ("TASK-005", "TASK-006"):
            self.write(self.root, name)
        (self.root / task_path("TASK-008")).mkdir()
        self.assertEqual({place[0::5] for place in self.places(self.check())}, {("TASK-005", None), ("TASK-006", None)})
        self.assertEqual(self.next()["ids"], ["TASK-007"])


class Same(IdsCase):
    """中身の比較（§4.4）。"""

    def same(self) -> dict[str, bool | None]:
        return {f"{found[1]} {found[4][12:-3]}": found[5] for found in self.places(self.check())}

    def test_line_ends_and_differences(self) -> None:
        other = self.worktree("other")
        self.git(self.root, "config", "core.autocrlf", "false")
        self.write(self.root, "TASK-002", b"a\r\nb\r\n")
        self.write(other, "TASK-002", b"a\nb\n")
        self.commit(other, "TASK-002")
        self.write(other, "TASK-002", b"a\nc\n")
        expected = {"branch TASK-002": True, "worktree-files TASK-002": False, "worktree-head TASK-002": True}
        self.assertEqual(self.same(), expected)
        self.write(self.root, "TASK-002-b", b"a\nc\r\n")
        self.assertEqual(self.same(), {**expected, "worktree-files TASK-002": True})

    def test_attributes_are_not_used(self) -> None:
        self.write(self.root, ".gitattributes", "*.md text eol=crlf working-tree-encoding=UTF-16\n")
        other = self.worktree("other")
        self.write(other, "TASK-002", "あ\n")
        self.commit(other, "TASK-002")
        self.write(self.root, "TASK-002", "あ\n")
        self.assertEqual(set(self.same().values()), {True})

    def test_lost_content(self) -> None:
        """取り出せない中身のために止まらず、ほかの場所は比べる。"""
        other = self.worktree("other")
        self.write(other, "TASK-002", "b\n")
        self.commit(other, "TASK-002")
        self.git(self.root, "branch", "more", "other")
        self.write(other, "TASK-002", "c\n")
        self.commit(other, "TASK-002")
        self.write(self.root, "TASK-002", "c\n")
        self.lose(f"more:{task_path('TASK-002')}")
        self.assertEqual([(p[2], p[5]) for p in self.places(self.check())], [("more", None), ("other", True), ("other", True), ("other", True)])

    @unittest.skipIf(IS_ROOT, "root は読めないファイルを読める")
    def test_files_that_cannot_be_read(self) -> None:
        other = self.worktree("other")
        ours, theirs = self.root / self.write(self.root, "TASK-002"), other / self.write(other, "TASK-002")
        for place in (ours, theirs):
            with self.subTest(place=place.parents[2].name):
                place.chmod(0)
                self.assertEqual(self.same(), {"worktree-files TASK-002": None})
                place.chmod(0o644)
        self.assertEqual(self.same(), {"worktree-files TASK-002": True})
        theirs.unlink()
        os.mkfifo(theirs)
        self.assertEqual(self.same(), {"worktree-files TASK-002": None})


class LeavesNoTrace(IdsCase):
    """REQ-034:AC-11、AC-12。何も変えず、Core とほかのワークツリーの Git を起動せず、いつも同じ出力を返す。"""

    def make_everything(self) -> Path:
        other = self.worktree("other")
        for number in range(2, 9):
            self.write(self.root, f"TASK-{number:03d}", "a\n")
            self.write(other, f"TASK-{number:03d}-b", "b\n")
        self.commit(other, "TASK-002-b", "TASK-003-b", "TASK-004-b")
        self.git(self.root, "add", "--", task_path("TASK-002"))
        for name in ("x", "y", "z"):
            self.git(self.root, "branch", name, "other")
            self.git(self.root, "update-ref", f"refs/remotes/origin/{name}", "other")
        shutil.rmtree(self.worktree("gone"))
        return other

    def state(self) -> dict[str, Any]:
        """一時ディレクトリの全体（.git の中を含む）。"""
        files: dict[str, Any] = {}
        for path in sorted(self.tmp.rglob("*")):
            info = path.lstat()
            files[str(path)] = (info.st_mode, info.st_mtime_ns, path.read_bytes() if path.is_file() else None)
        return files

    def test_nothing_is_changed(self) -> None:
        self.make_everything()
        before = self.state()
        self.assertEqual(self.check()["status"], "failed")
        self.assertEqual(self.next()["ids"], ["TASK-009"])
        self.assertEqual(self.check("no-such")["status"], "error")
        self.assertEqual(self.state(), before)

    def test_only_reading_git_in_the_current_worktree(self) -> None:
        self.make_everything()
        calls: list[tuple[str, list[str], dict[str, str]]] = []
        original = subprocess.run

        def recorded(argv: list[str], **options: Any) -> Any:
            calls.append((str(options["cwd"]), argv, options["env"]))
            return original(argv, **options)

        with mock.patch.object(gitutil.subprocess, "run", recorded):
            self.check()
            self.next()
        self.assertEqual({(cwd, argv[0]) for cwd, argv, _ in calls}, {(str(self.root), "git")})
        first = {next(word for word in argv[1:] if word not in ("--literal-pathspecs", "-c") and "=" not in word) for _, argv, _ in calls}
        self.assertEqual(first, {"rev-parse", "merge-base", "ls-tree", "for-each-ref", "worktree", "cat-file"})
        self.assertTrue(all(environment["GIT_NO_LAZY_FETCH"] == "1" for _, _, environment in calls))

    def test_core_that_cannot_be_started(self) -> None:
        self.core = "/no-such-core"
        self.assertEqual((self.next()["status"], self.check()["status"]), ("passed", "passed"))

    def test_hash_seed(self) -> None:
        other = self.make_everything()
        for arguments in (["next", "TASK", "--count", "3"], ["check", "--base", "main"]):
            for form in ("json", "text"):
                for place in (self.root, other):
                    with self.subTest(arguments=arguments, form=form, place=place.name):
                        outputs = set()
                        for seed in ("0", "1", "12345"):
                            command = [sys.executable, "-m", "bitz_sdd", "ids", *arguments, "--format", form]
                            environment = {**os.environ, "PYTHONHASHSEED": seed}
                            done = subprocess.run(command, cwd=place, env=environment, capture_output=True, check=False)
                            self.assertEqual((done.returncode, done.stderr), (0 if arguments[0] == "next" else 1, b""))
                            outputs.add(done.stdout)
                        self.assertEqual(len(outputs), 1)

    def test_user_settings_and_environment(self) -> None:
        """利用者の設定と、パスの指定の解釈を変える環境変数で、結果が変わるか、黙って通過することがない。"""
        self.make_everything()
        expected = self.check(), self.next()
        settings = "[core]\n\tquotePath = true\n[color]\n\tui = always\n[log]\n\tshowSignature = true\n[column]\n\tui = always\n"
        self.user_config.write_text(settings, encoding="utf-8")
        self.assertEqual((self.check(), self.next()), expected)
        for name in ("GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS"):
            with self.subTest(name=name), mock.patch.dict(os.environ, {name: "1"}):
                self.assertIn(self.check()["status"], ("failed", "error"))


class CommandLine(IdsCase):
    def test_arguments(self) -> None:
        wrong = (
            [],
            ["first"],
            ["--base", "HEAD"],
            ["next"],
            ["next", "TASK", "REQ"],
            ["next", "task"],
            ["next", "TASK\n"],
            ["next", "SPEC"],
            ["next", "TASK", "--base", "HEAD"],
            *(["next", "TASK", "--count", value] for value in ("0", "01", "1000", "-1", "+1", "1\n", "", "１", "a")),
            ["next", "TASK", "--count"],
            ["next", "TASK", "--count", "1", "--count", "2"],
            ["check"],
            ["check", "TASK", "--base", "HEAD"],
            ["check", "--base", "HEAD", "--count", "1"],
            ["check", "--base"],
            ["check", "--base", "--format"],
            ["check", "--base", "HEAD", "--base", "HEAD"],
            ["check", "--base", "HEAD", "--format", "xml"],
        )
        for arguments in wrong:
            with self.subTest(arguments=arguments):
                code, out, err = run_cli(["ids", *arguments], self.root, self.core)
                self.assertEqual((code, out), (4, ""))
                self.assertIn("引数の誤り", err)

    def test_count(self) -> None:
        self.assertEqual(self.next()["ids"], ["TASK-002"])
        self.assertEqual(self.run_json(self.root, "next", "TASK", "--count", "2")["ids"], ["TASK-002", "TASK-003"])
        result = self.run_json(self.root, "next", "NOTE", "--count", "999")
        self.assertEqual((len(result["ids"]), result["ids"][0], result["ids"][-1]), (999, "NOTE-001", "NOTE-999"))

    def test_help(self) -> None:
        for line in ("bitz-sdd ids next <種別> [--count <個数>]", "bitz-sdd ids check --base <リビジョン>"):
            self.assertIn(line, cli.USAGE)


class TextForm(IdsCase):
    def text(self, *arguments: str) -> tuple[int, list[str]]:
        code, out, _ = run_cli(["ids", *arguments], self.root, self.core)
        self.assertNotIn(str(self.tmp), out)
        return code, out.splitlines()

    def test_places_over_the_limit(self) -> None:
        """5つを超えた場所は切り、残りの件数を必ず示す。JSON の形では切らない。"""
        other = self.worktree("other")
        self.commit(other, "TASK-002-b")
        self.write(self.root, "TASK-002", "a\n")
        for count, name in ((3, None), (4, "p"), (5, "q"), (6, "r"), (7, "s")):
            with self.subTest(count=count):
                if name is not None:
                    self.git(self.root, "branch", name, "other")
                for code, lines in (self.text("check", "--base", "main"), self.text("next", "TASK")):
                    shown = [line for line in lines if line.startswith("    ") and "TASK-002" in line]
                    rest = [line for line in lines if line.startswith("    ほか")]
                    own = 0 if code else 1  # ids next では、今のワークツリーの文書も数える
                    self.assertEqual(len(shown), min(count + own, 5))
                    if count + own > 5:
                        self.assertEqual([line.split("（")[0] for line in rest], [f"    ほか {count + own - 5} 件"])
                    else:
                        self.assertEqual(rest, [])
                self.assertEqual(len(self.places(self.check())), count)

    def test_order_and_contents(self) -> None:
        other = self.worktree("other")
        self.write(other, "TASK-002-b", "b\n")
        self.write(self.root, "TASK-002")
        self.write(self.root, "TASK-003")
        self.assertEqual(
            self.text("check", "--base", "main"),
            (
                1,
                [
                    "bitz-sdd ids check: failed",
                    "番号の重なり: 1 件",
                    "  TASK-002（今のワークツリーでは .spec/tasks/TASK-002.md）",
                    "    ワークツリーのファイル other（../other）: .spec/tasks/TASK-002-b.md（中身が違う）",
                    "基準版の後に加えた ID: 2 件",
                    "  TASK-002: .spec/tasks/TASK-002.md",
                    "  TASK-003: .spec/tasks/TASK-003.md",
                    "見た場所: 参照 2 件、ワークツリーの HEAD 2 件、ワークツリーのファイル 2 件",
                ],
            ),
        )
        self.assertEqual(
            self.text("next", "TASK", "--count", "2"),
            (
                0,
                [
                    "bitz-sdd ids next: passed",
                    "空き番号: TASK-004、TASK-005",
                    "最大の番号の文書 TASK-003: 1 件",
                    "    ワークツリーのファイル main（.）: .spec/tasks/TASK-003.md",
                    "見た場所: 参照 2 件、ワークツリーの HEAD 2 件、ワークツリーのファイル 2 件",
                ],
            ),
        )

    def test_nothing_found(self) -> None:
        self.assertEqual(self.text("check", "--base", "main")[1][:3], ["bitz-sdd ids check: passed", "番号の重なりはない", "基準版の後に加えた ID はない"])
        self.assertEqual(self.text("next", "ADR")[1][:3], ["bitz-sdd ids next: passed", "空き番号: ADR-001", "ADR の文書はどこにもない"])

    def test_error(self) -> None:
        code, lines = self.text("check", "--base", "no-such")
        self.assertEqual((code, lines[:3]), (3, ["bitz-sdd ids check: error", "確認の結果を示していない。理由は診断にある", "診断:"]))
        self.assertIn("EXT-BASE-UNAVAILABLE", lines[3])
        shutil.rmtree(self.root / ".git")
        code, lines = self.text("next", "TASK")
        self.assertEqual((code, lines[1]), (3, "空き番号を示していない。理由は診断にある"))

    def test_control_characters_are_replaced(self) -> None:
        other = self.tmp / "o\x1b[31m"
        self.worktree("", "-b", "a\u2028b", str(other), "main")
        self.write(other, "TASK-002-\x07\x85\u2029")
        self.write(self.root, "TASK-002-\x1b[0m")
        for code, lines in (self.text("check", "--base", "main"), self.text("next", "TASK")):
            out = "\n".join(lines)
            self.assertIn("a\ufffdb（../o\ufffd[31m）: .spec/tasks/TASK-002-\ufffd\ufffd\ufffd.md", out)
            self.assertIn(".spec/tasks/TASK-002-\ufffd[0m.md", out)
            self.assertFalse(set(out) & set("\x07\x1b\x85\u2028\u2029"))
        self.assertEqual(self.places(self.check())[0][2:5], ("a\u2028b", "../o\x1b[31m", ".spec/tasks/TASK-002-\x07\x85\u2029.md"))


if __name__ == "__main__":
    unittest.main()
