"""文書の番号の空きと重なりの純粋核（spec/17_ids.md §2、§4.2〜§6、REQ-034 の AC-01〜AC-06）の単体試験。

Git とファイルを使う場面と、スキーマの検査は tests/bitz-sdd/test_ids.py で行う。
"""

from __future__ import annotations

import re
import unittest
from collections.abc import Iterable

from bitz_sdd import ids_rules
from bitz_sdd.ids_rules import (
    BRANCH,
    REMOTE,
    WORKTREE_FILES,
    WORKTREE_HEAD,
    Directory,
    Document,
    Found,
    Located,
    Place,
    Rules,
    View,
)

KINDS = ("REQ", "TECH", "ADR", "TASK", "PLAN", "MS", "NOTE")
RULES = Rules(
    kinds={
        "REQ": Directory(".spec/requirements", True),
        "TECH": Directory(".spec/technical", True),
        "ADR": Directory(".spec/decisions", True),
        "TASK": Directory(".spec/tasks", True),
        "PLAN": Directory(".spec/plans", False),
        "MS": Directory(".spec/plans", False),
        "NOTE": Directory(".spec/notes", False),
    },
    file_name_re=re.compile(r"^(REQ|TECH|ADR|TASK|PLAN|MS|NOTE)-([0-9]{3,})(-.+)?\.md$"),
    minimum_digits=3,
)
MAIN = Place(BRANCH, "main", None)
OTHER = Place(BRANCH, "other", None)
EMPTY_VIEW = View((), ())


def task(name: str) -> Document:
    """`.spec/tasks/` の文書。name は拡張子を除いた名前である。"""
    return Document("-".join(name.split("-")[:2]), "TASK", f".spec/tasks/{name}.md")


def located(place: Place, *names: str, commit: str | None = "c") -> Located:
    return Located(place, commit, tuple(task(name) for name in names))


class ReadDocuments(unittest.TestCase):
    def ids(self, *paths: str, kinds: Iterable[str] = KINDS) -> list[tuple[str, str]]:
        return [(item.id, item.path) for item in ids_rules.read_documents(paths, RULES, tuple(kinds))]

    def test_every_kind_has_its_own_place(self) -> None:
        paths = [
            ".spec/requirements/REQ-001.md",
            ".spec/technical/TECH-002.md",
            ".spec/decisions/ADR-003.md",
            ".spec/tasks/TASK-004.md",
            ".spec/plans/PLAN-005.md",
            ".spec/plans/MS-006.md",
            ".spec/notes/NOTE-007.md",
        ]
        self.assertEqual({found for found, _ in self.ids(*paths)}, {path.rpartition("/")[2][:-3] for path in paths})
        self.assertEqual(self.ids(".spec/tasks/REQ-001.md", ".spec/requirements/TASK-001.md", ".spec/notes/PLAN-001.md"), [])
        self.assertEqual(self.ids("TASK-001.md", ".spec/TASK-001.md", "x/.spec/tasks/TASK-001.md", ".spec/tasks2/TASK-001.md"), [])

    def test_depth(self) -> None:
        deep = [".spec/requirements/a/b/REQ-001.md", ".spec/tasks/a/TASK-001.md"]
        self.assertEqual([path for _, path in self.ids(*deep)], deep)
        self.assertEqual(self.ids(".spec/plans/a/PLAN-001.md", ".spec/plans/a/MS-001.md", ".spec/notes/NOTE-001/NOTE-001.md"), [])

    def test_names(self) -> None:
        good = {"TASK-001.md": "TASK-001", "TASK-0081-題 名.md": "TASK-0081", "TASK-001-.md.md": "TASK-001", "TASK-1000.md": "TASK-1000"}
        for name, expected in good.items():
            with self.subTest(name=name):
                self.assertEqual(self.ids(f".spec/tasks/{name}"), [(expected, f".spec/tasks/{name}")])
        bad = ("TASK-01.md", "TASK-001.MD", "TASK-001-.md", "TASK-001a.md", "task-001.md", "xTASK-001.md", "TASK-001.md\n", "TASK-001.md.bak", "TASK-００１.md")
        for name in bad:
            with self.subTest(name=name):
                self.assertEqual(self.ids(f".spec/tasks/{name}"), [])

    def test_only_the_wanted_kinds_in_the_order_of_paths(self) -> None:
        paths = [".spec/plans/PLAN-002.md", ".spec/plans/MS-001.md", ".spec/plans/PLAN-001.md"]
        expected = [("PLAN-001", ".spec/plans/PLAN-001.md"), ("PLAN-002", ".spec/plans/PLAN-002.md")]
        self.assertEqual(self.ids(*paths, kinds=("PLAN",)), expected)

    def test_directories(self) -> None:
        self.assertEqual(ids_rules.directories(RULES, ("PLAN", "MS", "ADR")), (".spec/decisions", ".spec/plans"))
        self.assertTrue(ids_rules.is_recursive(RULES, ".spec/tasks"))
        self.assertFalse(ids_rules.is_recursive(RULES, ".spec/plans"))

    def test_document_ids(self) -> None:
        self.assertEqual(ids_rules.document_ids([task("TASK-001"), task("TASK-001-a")]), {"TASK-001"})


class Next(unittest.TestCase):
    def result(self, *places: Located, count: int = 1, kind: str = "TASK") -> dict[str, object]:
        return ids_rules.next_result(kind, count, places, EMPTY_VIEW, RULES)

    def test_no_document(self) -> None:
        result = self.result(located(MAIN), kind="ADR")
        self.assertEqual((result["status"], result["ids"], result["max"]), ("passed", ["ADR-001"], None))

    def test_largest_of_every_place(self) -> None:
        result = self.result(located(MAIN, "TASK-002", "TASK-009"), located(OTHER, "TASK-010-a", "TASK-001"), count=3)
        self.assertEqual(result["ids"], ["TASK-011", "TASK-012", "TASK-013"])
        place = {"kind": BRANCH, "name": "other", "worktree": None}
        self.assertEqual(result["max"], {"number": 10, "found": [{"id": "TASK-010", "place": place, "path": ".spec/tasks/TASK-010-a.md"}]})

    def test_numbers_are_compared_as_integers(self) -> None:
        self.assertEqual(self.result(located(MAIN, "TASK-999", "TASK-1000"))["ids"], ["TASK-1001"])
        self.assertEqual(self.result(located(MAIN, "TASK-0998"), count=3)["ids"], ["TASK-999", "TASK-1000", "TASK-1001"])
        self.assertEqual(self.result(located(MAIN, "TASK-00000081", "TASK-082"))["ids"], ["TASK-083"])

    def test_zero_is_a_number(self) -> None:
        result = self.result(located(MAIN, "TASK-000"))
        self.assertEqual((result["ids"], result["max"]["number"]), (["TASK-001"], 0))

    def test_every_document_of_the_largest_number(self) -> None:
        files = Place(WORKTREE_FILES, "main", ".")
        result = self.result(located(files, "TASK-081-b", "TASK-0081"), located(MAIN, "TASK-081", "TASK-081-a", "TASK-080"))
        found = [(item["id"], item["place"]["kind"], item["path"]) for item in result["max"]["found"]]
        self.assertEqual(
            found,
            [
                ("TASK-0081", WORKTREE_FILES, ".spec/tasks/TASK-0081.md"),
                ("TASK-081", BRANCH, ".spec/tasks/TASK-081-a.md"),
                ("TASK-081", BRANCH, ".spec/tasks/TASK-081.md"),
                ("TASK-081", WORKTREE_FILES, ".spec/tasks/TASK-081-b.md"),
            ],
        )

    def test_error(self) -> None:
        result = ids_rules.next_error("TASK", [{"code": "X"}])
        self.assertEqual((result["operation"], result["status"], result["kind"]), ("ids-next", "error", "TASK"))
        self.assertEqual((result["ids"], result["max"], result["places"], result["unseen"]), ([], None, None, []))
        self.assertEqual(result["diagnostics"], [{"code": "X"}])


class Added(unittest.TestCase):
    def test_not_in_any_base(self) -> None:
        now = [task("TASK-003-b"), task("TASK-003-a"), task("TASK-0003"), task("TASK-001"), task("TASK-002")]
        added = ids_rules.added_ids(now, [frozenset({"TASK-001"}), frozenset({"TASK-002"})])
        expected = {"TASK-0003": (".spec/tasks/TASK-0003.md",), "TASK-003": (".spec/tasks/TASK-003-a.md", ".spec/tasks/TASK-003-b.md")}
        self.assertEqual(added, expected)
        self.assertEqual(list(added), sorted(expected))

    def test_the_whole_id_is_compared(self) -> None:
        self.assertEqual(list(ids_rules.added_ids([task("TASK-081")], [frozenset({"TASK-0081"})])), ["TASK-081"])


class Overlaps(unittest.TestCase):
    ADDED = {"TASK-074": (".spec/tasks/TASK-074.md",)}

    def overlaps(self, inherited: dict[str, set[str]], *others: Located) -> list[tuple[str, str]]:
        found = ids_rules.same_ids(self.ADDED, others)
        return [(item.place.name, item.document.path) for item in ids_rules.overlapping(found, inherited)]

    def test_same_id_only(self) -> None:
        other = located(OTHER, "TASK-074-別", "TASK-0074", "TASK-073", commit="o")
        self.assertEqual(self.overlaps({"o": set()}, other), [("other", ".spec/tasks/TASK-074-別.md")])

    def test_inherited_document_is_not_an_overlap(self) -> None:
        others = (located(OTHER, "TASK-074", commit="o"), located(Place(REMOTE, "origin/x", None), "TASK-074", commit="x"))
        self.assertEqual(self.overlaps({"o": {"TASK-074"}, "x": {"TASK-073"}}, *others), [("origin/x", ".spec/tasks/TASK-074.md")])

    def test_place_without_a_commit(self) -> None:
        files = located(Place(WORKTREE_FILES, "orphan", "../w"), "TASK-074", commit=None)
        self.assertEqual(self.overlaps({"o": {"TASK-074"}}, files), [("orphan", ".spec/tasks/TASK-074.md")])

    def test_unknown_merge_base_is_never_silent(self) -> None:
        with self.assertRaises(KeyError):
            self.overlaps({}, located(OTHER, "TASK-074", commit="o"))


class SameContent(unittest.TestCase):
    def test_values(self) -> None:
        cases: list[tuple[list[bytes | None], bytes | None, bool | None]] = [
            ([b"a"], b"a", True),
            ([b"a"], b"b", False),
            ([b"a\r\nb\r\n"], b"a\nb\n", True),
            ([b"a\nb\n"], b"a\r\nb\n", True),
            ([b"a\rb"], b"a\nb", False),
            ([b"a", b"b"], b"b", True),
            ([None, b"b"], b"b", True),
            ([None, b"a"], b"b", None),
            ([None], b"b", None),
            ([b"a"], None, None),
            ([None], None, None),
            ([b""], b"", True),
        ]
        for ours, theirs, expected in cases:
            with self.subTest(ours=ours, theirs=theirs):
                self.assertIs(ids_rules.same_content(ours, theirs), expected)


class CheckResult(unittest.TestCase):
    def test_order_and_counts(self) -> None:
        """場所は kind、name、worktree（null が先）、パスの順。ID は辞書順で、ID ごとに1つにまとめる。"""
        places = [
            Place(WORKTREE_FILES, "b", "../w"),
            Place(WORKTREE_HEAD, "b", "../w"),
            Place(WORKTREE_FILES, "b", "."),
            Place(REMOTE, "a", None),
            Place(BRANCH, "b", None),
            Place(BRANCH, "a", None),
        ]
        added = {"TASK-999": ("p",), "TASK-1000": ("q", "r"), "TASK-001": ("s",)}
        found = {Found(place, "c", task("TASK-999")): False for place in places}
        found[Found(places[5], "c", task("TASK-999-a"))] = True
        found[Found(places[0], None, task("TASK-1000"))] = None
        result = ids_rules.check_result(["b", "a"], added, found, View(tuple(places), (("z", "../z"), ("a", "../y"), ("a", "../x"))))
        self.assertEqual((result["operation"], result["status"], result["base"]), ("ids-check", "failed", ["a", "b"]))
        self.assertEqual([item["id"] for item in result["added"]], ["TASK-001", "TASK-1000", "TASK-999"])
        self.assertEqual([(item["id"], item["paths"]) for item in result["overlaps"]], [("TASK-1000", ["q", "r"]), ("TASK-999", ["p"])])
        self.assertEqual(result["overlaps"][0]["found"], [{"place": places[0].as_json(), "path": ".spec/tasks/TASK-1000.md", "same": None}])
        shown = [(i["place"]["kind"], i["place"]["name"], i["place"]["worktree"], i["path"][12:-3], i["same"]) for i in result["overlaps"][1]["found"]]
        self.assertEqual(
            shown,
            [
                (BRANCH, "a", None, "TASK-999-a", True),
                (BRANCH, "a", None, "TASK-999", False),
                (BRANCH, "b", None, "TASK-999", False),
                (REMOTE, "a", None, "TASK-999", False),
                (WORKTREE_FILES, "b", ".", "TASK-999", False),
                (WORKTREE_FILES, "b", "../w", "TASK-999", False),
                (WORKTREE_HEAD, "b", "../w", "TASK-999", False),
            ],
        )
        self.assertEqual(result["places"], {"refs": 3, "worktreeHeads": 1, "worktreeFiles": 2})
        self.assertEqual([(i["name"], i["worktree"]) for i in result["unseen"]], [("a", "../x"), ("a", "../y"), ("z", "../z")])

    def test_passed(self) -> None:
        result = ids_rules.check_result(["a"], {"TASK-001": ("s",)}, {}, EMPTY_VIEW)
        self.assertEqual((result["status"], result["added"], result["overlaps"]), ("passed", [{"id": "TASK-001", "paths": ["s"]}], []))
        self.assertEqual(result["diagnostics"], [])

    def test_error(self) -> None:
        result = ids_rules.check_error([{"code": "X"}])
        self.assertEqual((result["status"], result["base"], result["added"], result["overlaps"]), ("error", [], [], []))
        self.assertEqual((result["places"], result["unseen"], result["diagnostics"]), (None, [], [{"code": "X"}]))


if __name__ == "__main__":
    unittest.main()
