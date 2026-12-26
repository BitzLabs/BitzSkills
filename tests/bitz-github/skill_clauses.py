"""句ごとの検査が、記述を消した写し、逆の意味に変えた写し、反対の文を加えた写しで失敗することの試験の土台。"""

from __future__ import annotations

from typing import NamedTuple

from skill_rules import RuleBook
from skill_text import SkillText


class Rewrite(NamedTuple):
    """本文にちょうど1回ある `old` を、逆の意味の `new` に替える。`old` を消した写しも作る。`label` は、失敗するはずの要素。"""

    clause: str
    label: str
    old: str
    new: str


class Swap(NamedTuple):
    """2つの手順を入れ替える。"""

    clause: str
    label: str
    first: str
    second: str


class Addition(NamedTuple):
    """元の記述を残したまま、節 `section` に、許す文か逆の指示を加える。"""

    clause: str
    label: str
    section: str
    text: str


def example(*lines: str) -> str:
    return "\n".join(("```text", *lines, "```"))


def swapped(body: SkillText, first: str, second: str) -> SkillText:
    return body.replaced(first, "《入れ替え》").replaced(second, first).replaced("《入れ替え》", second)


class ClauseChecks:
    """`unittest.TestCase` と合わせて使う。`apart` は、どの句とも関係の薄い節の見出し。"""

    book: RuleBook
    body: SkillText
    clauses: list[str]
    rewrites: tuple[Rewrite, ...]
    swaps: tuple[Swap, ...]
    additions: tuple[Addition, ...]
    apart = "返すもの"

    def assert_found(self, clause: str, label: str, body: SkillText) -> None:
        self.assertIn(label, self.book.found_labels(clause, body))

    def test_the_body_defines_every_clause(self):
        self.assertEqual(list(self.book.clauses), self.clauses)
        for clause in self.clauses:
            with self.subTest(clause=clause):
                self.assertEqual(self.book.check(clause, self.body), [])

    def test_missing_statement(self):
        """記述を消した写しでは、その要素を示す。"""
        for rewrite in self.rewrites:
            if rewrite.label in self.book.needed_labels(rewrite.clause):
                with self.subTest(clause=rewrite.clause, old=rewrite.old):
                    self.assert_found(rewrite.clause, rewrite.label, self.body.replaced(rewrite.old, ""))
        for swap in self.swaps:
            for step in (swap.first, swap.second):
                with self.subTest(clause=swap.clause, step=step):
                    self.assert_found(swap.clause, swap.label, self.body.replaced(step, ""))

    def test_opposite_statement(self):
        """逆の意味に変えた写しと、手順の順序を逆にした写しでは、その要素を示す。"""
        for rewrite in self.rewrites:
            with self.subTest(clause=rewrite.clause, new=rewrite.new):
                self.assert_found(rewrite.clause, rewrite.label, self.body.replaced(rewrite.old, rewrite.new))
        for swap in self.swaps:
            with self.subTest(clause=swap.clause, label=swap.label):
                self.assert_found(swap.clause, swap.label, swapped(self.body, swap.first, swap.second))

    def test_added_opposite_statement(self):
        """元の記述を残したまま、許す文か逆の指示を加えた写し。関係の薄い節に加えても見つける。"""
        for addition in self.additions:
            for section in (addition.section, self.apart):
                with self.subTest(clause=addition.clause, section=section, text=addition.text):
                    self.assert_found(addition.clause, addition.label, self.body.added(section, addition.text))

    def test_every_element_is_exercised(self):
        """どの句にも3種類の写しがあり、検査のどの要素にも、それを示すはずの写しがある。"""
        for clause in self.clauses:
            with self.subTest(clause=clause):
                rewritten = {row.label for row in (*self.rewrites, *self.swaps) if row.clause == clause}
                added = {row.label for row in self.additions if row.clause == clause}
                self.assertTrue(rewritten and added)
                self.assertEqual(rewritten | added, self.book.labels(clause))
                self.assertLessEqual(self.book.needed_labels(clause), rewritten)

    def test_permissions_are_the_known_ones(self):
        """許す文は、調べて載せたものだけであり、載せた文は、すべて本文にある。句の主題に合わない許す文も見つける。"""
        self.assertEqual(self.book.unknown_permissions(self.body), [])
        texts = [sentence.text for sentence in self.body.sentences()]
        self.assertEqual([texts.count(known) for known in self.book.known], [1] * len(self.book.known))
        self.assertEqual(self.book.unknown_permissions(self.body.added(self.apart, "報告は、書かなくてもよい。")), ["報告は、書かなくてもよい"])
