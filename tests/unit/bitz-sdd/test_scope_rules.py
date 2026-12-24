"""変えたファイルと変更範囲の比較の純粋核（spec/14_scope.md §3〜§6、REQ-027 の AC-01〜AC-06）の単体試験。

スキーマの検査は、ファイルを読むので tests/bitz-sdd/test_scope.py で行う。
"""

from __future__ import annotations

import re
import unicodedata
import unittest
from typing import Any

from bitz_sdd import scope_rules
from bitz_sdd.scope_rules import ComparisonInput, Problem, Task, TaskVersions, Vocabulary

WORDS = Vocabulary(
    task_id_re=re.compile(r"^TASK-[0-9]{3,}$"),
    statuses=("open", "done", "cancelled"),
    open_status="open",
    done_status="done",
    journal_dir=".spec/journal",
    plans_dir=".spec/plans",
    record_root=".spec/extensions",
)
BASE = "a" * 40
NFD_GA, NFC_GA = unicodedata.normalize("NFD", "が"), "が"


def task(number: int, status: str = "open", changes: tuple[str, ...] = (), requires: tuple[str, ...] = (), path: str = "") -> Task:
    task_id = f"TASK-{number:03d}"
    return Task(task_id, status, changes, requires, path or f".spec/tasks/{task_id}.md")


def versions(now: list[Task], base: list[Task]) -> TaskVersions:
    return TaskVersions({t.id: t for t in now}, {t.id: t for t in base})


def compare(
    now: list[Task],
    base: list[Task],
    changed: list[str],
    requested: tuple[str, ...] = (),
    generated: tuple[str, ...] = (),
) -> dict[str, Any]:
    tasks = versions(now, base)
    given = ComparisonInput(
        tasks,
        scope_rules.select_tasks(requested, tasks, WORDS),
        scope_rules.split_changes(changed, ""),
        frozenset(generated),
    )
    return scope_rules.comparison_result(BASE, requested, given, WORDS)


class ReadTasks(unittest.TestCase):
    def read(self, **frontmatter: Any) -> tuple[dict[str, Task], list[str]]:
        tasks, problems = scope_rules.read_tasks({"p.md": {"id": "TASK-001", "status": "open", **frontmatter}}, WORDS)
        self.assertEqual({(p.code, p.path) for p in problems}, {("SCOPE-TASK-UNREADABLE", "p.md")} if problems else set())
        return tasks, [p.message for p in problems]

    def test_values(self) -> None:
        tasks, problems = self.read(changes=["src/", "a"], relations={"requires": ["TASK-002"], "addresses": "x"})
        self.assertEqual(problems, [])
        self.assertEqual(tasks, {"TASK-001": Task("TASK-001", "open", ("src/", "a"), ("TASK-002",), "p.md")})

    def test_absent_arrays_are_empty(self) -> None:
        self.assertEqual(self.read()[0]["TASK-001"], Task("TASK-001", "open", (), (), "p.md"))
        self.assertEqual(self.read(relations={})[0]["TASK-001"].requires, ())

    def test_unusable_values(self) -> None:
        cases: list[tuple[dict[str, Any], str]] = [
            ({"id": "TASK-01"}, "id"),
            ({"id": "TASK-001\n"}, "id"),
            ({"id": ["TASK-001"]}, "id"),
            ({"status": "Open"}, "status"),
            ({"status": ["open"]}, "status"),
            ({"changes": ""}, "changes"),
            ({"changes": [["a"]]}, "changes"),
            ({"changes": {"a": "b"}}, "changes"),
            ({"relations": ["requires"]}, "relations"),
            ({"relations": {"requires": "TASK-002"}}, "relations.requires"),
        ]
        for values, name in cases:
            with self.subTest(values=values):
                tasks, problems = self.read(**values)
                self.assertEqual(tasks, {})
                self.assertEqual(len(problems), 1)
                self.assertTrue(problems[0].startswith(f"{name} "), problems)

    def test_missing_id_and_status(self) -> None:
        for frontmatter in ({"status": "open"}, {"id": "TASK-001"}):
            with self.subTest(frontmatter=frontmatter):
                tasks, problems = scope_rules.read_tasks({"p.md": frontmatter}, WORDS)
                self.assertEqual((tasks, len(problems)), ({}, 1))

    def test_duplicated_id_rejects_every_file(self) -> None:
        """値の誤った文書も、同じ id の相手に数える。"""
        documents = {
            "a.md": {"id": "TASK-001", "status": "open"},
            "b.md": {"id": "TASK-001", "status": "?"},
            "c.md": {"id": "TASK-002", "status": "open"},
        }
        _, problems = scope_rules.read_tasks(documents, WORDS)
        self.assertEqual({p.path for p in problems}, {"a.md", "b.md"})


class MergeProblems(unittest.TestCase):
    def test_same_place_becomes_one_with_both_versions(self) -> None:
        merged = scope_rules.merge_problems(
            [Problem("C", "p", "甲"), Problem("C", "p", "乙")], [Problem("C", "p", "丙"), Problem("D", "p", "丁"), Problem("C", None, "戊")]
        )
        self.assertEqual(
            merged, [Problem("C", "p", "今の版: 甲。基準版: 丙"), Problem("D", "p", "基準版: 丁"), Problem("C", None, "基準版: 戊")]
        )
        self.assertEqual(scope_rules.merge_problems([], []), [])


class SelectTasks(unittest.TestCase):
    def select(self, now: list[Task], base: list[Task], *requested: str) -> scope_rules.Selection:
        return scope_rules.select_tasks(requested, versions(now, base), WORDS)

    def test_in_progress(self) -> None:
        """基準版か今の版で open のものと、基準版になく今の版で done のもの。"""
        now = [task(1), task(2, "done"), task(3, "cancelled"), task(5), task(6, "done"), task(7, "cancelled"), task(8, "done"), task(9, "cancelled")]
        base = [task(1), task(2), task(3), task(4), task(5, "done"), task(8, "done"), task(9, "cancelled"), task(10, "done")]
        found = self.select(now, base)
        expected = ("TASK-001", "TASK-002", "TASK-003", "TASK-004", "TASK-005", "TASK-006")
        self.assertEqual((found.compared, dict(found.waiting), found.in_progress), (expected, {}, frozenset(expected)))

    def test_waiting(self) -> None:
        now = [
            task(1),
            task(2, requires=("TASK-004", "TASK-001", "TASK-003", "TASK-001")),
            task(3, "done"),
            task(4, "cancelled"),
            task(5, requires=("TASK-003",)),
        ]
        found = self.select(now, now)
        self.assertEqual(found.compared, ("TASK-001", "TASK-005"))
        self.assertEqual(dict(found.waiting), {"TASK-002": ("TASK-001", "TASK-004")})
        self.assertIn("TASK-002", found.in_progress)

    def test_waiting_for_a_task_that_is_absent_now(self) -> None:
        """今の版にない相手（基準版で done でも、どちらの版になくても）を待つ。"""
        found = self.select([task(1, requires=("TASK-002", "TASK-009"))], [task(1), task(2, "done")])
        self.assertEqual((found.compared, dict(found.waiting)), ((), {"TASK-001": ("TASK-002", "TASK-009")}))

    def test_waiting_ignores_the_base_status(self) -> None:
        """相手が基準版で done でも、今の版で open なら待つ。今の版で done なら、基準版で open でも待たない。"""
        waiting = task(2, requires=("TASK-001",))
        reopened = self.select([task(1), waiting], [task(1, "done"), waiting])
        self.assertEqual((reopened.compared, dict(reopened.waiting)), (("TASK-001",), {"TASK-002": ("TASK-001",)}))
        finished = self.select([task(1, "done"), waiting], [task(1), waiting])
        self.assertEqual((finished.compared, dict(finished.waiting)), (("TASK-001", "TASK-002"), {}))

    def test_waiting_uses_the_requires_of_now(self) -> None:
        now, base = [task(1), task(2)], [task(1), task(2, requires=("TASK-001",))]
        self.assertEqual(dict(self.select(now, base).waiting), {})
        self.assertEqual(dict(self.select(base, now).waiting), {"TASK-002": ("TASK-001",)})

    def test_only_open_tasks_wait(self) -> None:
        now = [task(1), task(2, "done", requires=("TASK-001",)), task(3, "cancelled", requires=("TASK-001",))]
        found = self.select(now, [task(1), task(2), task(3), task(4, requires=("TASK-001",))])
        self.assertEqual((found.compared, dict(found.waiting)), (("TASK-001", "TASK-002", "TASK-003", "TASK-004"), {}))

    def test_requires_that_are_not_task_ids(self) -> None:
        found = self.select([task(1, requires=("REQ-001", "TASK-1", "TASK-002\n", ""))], [])
        self.assertEqual((found.compared, dict(found.waiting)), (("TASK-001",), {}))

    def test_requested(self) -> None:
        now = [task(1), task(2, requires=("TASK-001",)), task(3, "done"), task(4, requires=("TASK-001",))]
        found = self.select(now, now, "TASK-003", "TASK-002")
        self.assertEqual((found.compared, dict(found.waiting)), (("TASK-002", "TASK-003"), {"TASK-004": ("TASK-001",)}))
        self.assertEqual(found.in_progress, {"TASK-001", "TASK-002", "TASK-004"})

    def test_missing_ids(self) -> None:
        tasks = versions([task(1)], [task(2)])
        self.assertEqual(scope_rules.missing_ids(("TASK-009", "TASK-002", "TASK-001", "TASK-003"), tasks), ["TASK-003", "TASK-009"])
        self.assertEqual(scope_rules.missing_ids((), tasks), [])


class InScope(unittest.TestCase):
    def test_table(self) -> None:
        cases = [  # パス、末尾に / を付けて比べるか、項目、入るか
            ("src/a", False, "src/", True),
            ("src/d/a", False, "src/", True),
            ("src", False, "src/", False),
            ("src2/a", False, "src/", False),
            ("src/a", False, "src/a", True),
            ("src/a", False, "src", False),
            ("src/ab", False, "src/a", False),
            ("SRC/a", False, "src/", False),
            ("a", False, "", False),
            ("vendor", True, "vendor/", True),
            ("vendor", True, "vendor", False),
            ("vendor", True, "vendor/x/", False),
            ("lib/vendor", True, "lib/", True),
            (f"{NFD_GA}/a", False, f"{NFC_GA}/", True),
            (NFC_GA, False, NFD_GA, True),
            (NFD_GA, True, f"{NFC_GA}/", True),
        ]
        for path, is_directory, item, expected in cases:
            with self.subTest(path=path, is_directory=is_directory, item=item):
                self.assertIs(scope_rules.in_scope(path, is_directory, item), expected)


class SplitChanges(unittest.TestCase):
    def test_repository_root(self) -> None:
        found = scope_rules.split_changes(["b", "a/", "a"], "")
        self.assertEqual((dict(found.files), found.outside_workspace), ({"b": False, "a": False}, ()))

    def test_both_forms_in_either_order(self) -> None:
        for paths in (["a", "a/"], ["a/", "a"]):
            self.assertEqual(dict(scope_rules.split_changes(paths, "").files), {"a": False})
        self.assertEqual(dict(scope_rules.split_changes(["a/"], "").files), {"a": True})

    def test_below_the_repository_root(self) -> None:
        """ワークスペースのルート自身と、名前の前の部分だけが同じパスは外とする。"""
        found = scope_rules.split_changes(["app/a", "app/v/", "app", "app2/a", "z/", "z", "README.md"], "app/")
        self.assertEqual(dict(found.files), {"a": False, "v": True})
        self.assertEqual(found.outside_workspace, ("README.md", "app", "app2/a", "z"))


class Compare(unittest.TestCase):
    def test_all_inside_passes(self) -> None:
        """AC-02、AC-03。入る TASK のすべての ID を示す。"""
        now = [task(2, changes=("src/a",)), task(1, changes=("src/", "src/a")), task(3, changes=("lib/",))]
        result = compare(now, now, ["src/b", "src/a"])
        self.assertEqual((result["status"], result["base"], result["outside"]), ("passed", BASE, []))
        self.assertEqual(
            result["inside"], [{"path": "src/a", "tasks": ["TASK-001", "TASK-002"]}, {"path": "src/b", "tasks": ["TASK-001"]}]
        )
        self.assertEqual(result["compared"], [{"id": t.id, "path": t.path} for t in (now[1], now[0], now[2])])
        self.assertEqual(result["diagnostics"], [])

    def test_every_outside_file_is_shown(self) -> None:
        """AC-01。待っている TASK の範囲だけに入るファイルも外とする。"""
        now = [task(1, changes=("src/",)), task(2, changes=("lib/",), requires=("TASK-001",))]
        result = compare(now, now, ["z", "src/a", "lib/a", "b"])
        self.assertEqual((result["status"], result["outside"]), ("failed", ["b", "lib/a", "z"]))
        self.assertEqual(result["waiting"], [{"id": "TASK-002", "path": now[1].path, "requires": ["TASK-001"]}])

    def test_outside_workspace_alone_fails(self) -> None:
        tasks = versions([], [])
        changed = scope_rules.split_changes(["README.md"], "app/")
        given = ComparisonInput(tasks, scope_rules.select_tasks((), tasks, WORDS), changed, frozenset())
        result = scope_rules.comparison_result(BASE, (), given, WORDS)
        self.assertEqual((result["status"], result["outside"], result["outsideWorkspace"]), ("failed", [], ["README.md"]))

    def test_no_compared_task(self) -> None:
        """AC-06。比べないファイルだけなら通過する。"""
        result = compare([task(1, "done", ("src/",))], [task(1, "done", ("src/",))], ["src/a", ".spec/journal/TASK-001.md"])
        self.assertEqual((result["status"], result["compared"], result["outside"]), ("failed", [], ["src/a"]))
        self.assertEqual(compare([], [], [".spec/plans/PLAN-001.md"])["status"], "passed")
        self.assertEqual(compare([], [], [])["status"], "passed")

    def test_scope_follows_the_version_of_now(self) -> None:
        now = [task(1, changes=("new/",), path=".spec/tasks/moved.md")]
        base = [task(1, changes=("old/",)), task(2, changes=("gone/",))]
        result = compare(now, base, ["new/a", "old/a", "gone/a"])
        self.assertEqual((result["outside"], [i["path"] for i in result["inside"]]), (["gone/a", "old/a"], ["new/a"]))
        # 文書のパスは今の版のもの、今の版になければ基準版のもの
        self.assertEqual([item["path"] for item in result["compared"]], [".spec/tasks/moved.md", ".spec/tasks/TASK-002.md"])

    def test_excluded_kinds_in_order(self) -> None:
        """AC-04。最初に当たる分類へ1つだけ入れ、changes に入っても inside に入れない。"""
        now = [task(1, changes=(".spec/", "docs/"), path=".spec/journal/TASK-001.md"), task(2, changes=(), path="docs/task.md")]
        result = compare(
            now,
            now,
            [
                ".spec/journal/TASK-001.md",
                ".spec/plans/PLAN-001.md",
                ".spec/extensions/bitz-sdd/a.json",
                ".spec/extensions/bitz-doc.yaml",
                ".spec/journal2",
                "docs/task.md",
                "docs/README.md",
                "docs/hand.md",
            ],
            generated=(".spec/plans/PLAN-001.md", ".spec/extensions/bitz-sdd/a.json", "docs/task.md", "docs/README.md"),
        )
        self.assertEqual(
            result["excluded"],
            {
                "journal": [".spec/journal/TASK-001.md"],
                "plans": [".spec/plans/PLAN-001.md"],
                "records": [{"path": ".spec/extensions/bitz-sdd/a.json", "task": None, "compared": False}],
                "taskDocuments": ["docs/task.md"],
                "generated": ["docs/README.md"],
            },
        )
        self.assertEqual([i["path"] for i in result["inside"]], [".spec/extensions/bitz-doc.yaml", ".spec/journal2", "docs/hand.md"])

    def test_reserved_places_themselves(self) -> None:
        result = compare([], [], [".spec/journal", ".spec/plans/", ".spec/extensions", ".spec/extensions/x"])
        self.assertEqual((result["excluded"]["journal"], result["excluded"]["plans"]), ([".spec/journal"], [".spec/plans"]))
        self.assertEqual(result["outside"], [".spec/extensions", ".spec/extensions/x"])

    def test_records(self) -> None:
        now = [task(1), task(2, requires=("TASK-001",))]
        places = ["TASK-001/a/b", "TASK-001/a", "TASK-001", "TASK-002/a", "TASK-01/a", "TASK-001x/a", "sub/TASK-001/a"]
        result = compare(now, now, [f".spec/extensions/e/{place}" for place in places])
        found = {r["path"].removeprefix(".spec/extensions/e/"): (r["task"], r["compared"]) for r in result["excluded"]["records"]}
        nothing = (None, False)
        self.assertEqual(
            found,
            {
                "TASK-001/a/b": ("TASK-001", True),
                "TASK-001/a": ("TASK-001", True),
                "TASK-001": nothing,
                "TASK-002/a": ("TASK-002", False),
                "TASK-01/a": nothing,
                "TASK-001x/a": nothing,
                "sub/TASK-001/a": nothing,
            },
        )

    def test_task_documents(self) -> None:
        """進行中の TASK か比べる TASK の、両方の版のパス。ほかの TASK の文書は比べる。"""
        now = [task(1, path="now.md"), task(2, "done"), task(3, "done"), task(4, requires=("TASK-001",))]
        base = [task(1, path="base.md"), task(2, "done"), task(3, "done"), task(4)]
        changed = ["now.md", "base.md", ".spec/tasks/TASK-002.md", ".spec/tasks/TASK-003.md", ".spec/tasks/TASK-004.md"]
        result = compare(now, base, changed, requested=("TASK-002",))
        self.assertEqual(result["excluded"]["taskDocuments"], [".spec/tasks/TASK-002.md", ".spec/tasks/TASK-004.md", "base.md", "now.md"])
        self.assertEqual(result["outside"], [".spec/tasks/TASK-003.md"])

    def test_added_items(self) -> None:
        """AC-05。"""
        now = [
            task(1, changes=("src/", "src/deep/", NFD_GA, "z", "b", "z")),
            task(2, changes=("lib/", "a"), requires=("TASK-001",)),
            task(3, changes=()),
            task(4, changes=("kept",)),
            task(5, "done", changes=("other",)),
        ]
        base = [task(1, changes=("src/", NFC_GA, "removed")), task(4, changes=("kept", "gone")), task(5, "done"), task(6, changes=("x",))]
        result = compare(now, base, [])
        self.assertEqual(
            result["added"],
            [
                {"id": "TASK-001", "new": False, "changes": ["b", "src/deep/", "z"]},
                {"id": "TASK-002", "new": True, "changes": ["a", "lib/"]},
                {"id": "TASK-003", "new": True, "changes": []},
            ],
        )

    def test_added_items_keep_the_spelling(self) -> None:
        result = compare([task(1, changes=(NFD_GA,))], [task(1)], [])
        self.assertEqual(result["added"], [{"id": "TASK-001", "new": False, "changes": [NFD_GA]}])

    def test_paths_keep_the_spelling_of_git(self) -> None:
        result = compare([task(1, changes=(NFC_GA,))], [task(1, changes=(NFC_GA,))], [NFD_GA])
        self.assertEqual(result["inside"], [{"path": NFD_GA, "tasks": ["TASK-001"]}])

    def test_requested_is_sorted(self) -> None:
        now = [task(1), task(2)]
        self.assertEqual(compare(now, now, [], requested=("TASK-002", "TASK-001"))["requested"], ["TASK-001", "TASK-002"])

    def test_error_result(self) -> None:
        diagnostics: list[dict[str, object]] = [{"code": "X"}]
        result = scope_rules.error_result(("TASK-009", "TASK-001"), diagnostics)
        self.assertEqual((result["status"], result["base"], result["diagnostics"]), ("error", None, diagnostics))
        self.assertEqual(result["requested"], ["TASK-001", "TASK-009"])
        for key in ("compared", "waiting", "added", "outside", "outsideWorkspace", "inside"):
            self.assertEqual(result[key], [])
        self.assertEqual(set(map(tuple, result["excluded"].values())), {()})
        self.assertEqual(result.keys(), compare([], [], []).keys())


if __name__ == "__main__":
    unittest.main()
