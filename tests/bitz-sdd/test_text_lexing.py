"""本文の字句（spec/02_note.md §5、§6、§9、§10.3）と、リンクの解決の境目の単体試験。"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from bitz_sdd import links
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import Body, count_size, inline_code_spans, split_lines

SCHEMAS = Schemas.load()


def body(text: str) -> Body:
    return Body(SCHEMAS, split_lines(text), 1)


class Fences(unittest.TestCase):
    def test_close_requires_same_char_and_at_least_same_count(self) -> None:
        cases = {
            "同じ数で閉じる": ("```\na\n```\nb\n", [True, True, True, False]),
            "多い数で閉じる": ("```\na\n`````\nb\n", [True, True, True, False]),
            "少ない数では閉じない": ("````\na\n```\nb\n", [True, True, True, True]),
            "違う文字では閉じない": ("```\na\n~~~\nb\n", [True, True, True, True]),
            "チルダ": ("~~~~\na\n~~~~\nb\n", [True, True, True, False]),
            "後の空白とタブは閉じる": ("```\na\n``` \t\nb\n", [True, True, True, False]),
            "後に文字があれば閉じない": ("```\na\n``` x\nb\n", [True, True, True, True]),
            "3つの空白の字下げで閉じる": ("```\na\n   ```\nb\n", [True, True, True, False]),
            "4つの空白の字下げでは閉じない": ("```\na\n    ```\nb\n", [True, True, True, True]),
            "4つの空白の字下げは開かない": ("    ```\na\n", [False, False]),
            "3つの空白の字下げで開く": ("   ```\na\n", [True, True]),
            "2つのバッククォートは開かない": ("``\na\n", [False, False]),
            "情報の文字列のある開き": ("```python\na\n```\n", [True, True, True]),
            "閉じなければ終わりまで": ("a\n```\nb\nc\n", [False, True, True, True]),
        }
        for name, (text, expected) in cases.items():
            with self.subTest(name=name):
                self.assertEqual(body(text).in_code, expected)


class InlineCode(unittest.TestCase):
    def test_spans(self) -> None:
        self.assertEqual(inline_code_spans("a `b` c"), [(2, 5)])
        self.assertEqual(inline_code_spans("``a`b``"), [(0, 7)])
        # 閉じないバッククォートはインラインのコードにしない
        self.assertEqual(inline_code_spans("a ` b"), [])
        # 1つ目の ` は閉じず、`` は `` で閉じる
        self.assertEqual(inline_code_spans("` ``x``"), [(2, 7)])
        self.assertEqual(inline_code_spans("`a` `b`"), [(0, 3), (4, 7)])

    def test_link_exclusion_by_first_character(self) -> None:
        found = body("[`a.py`](missing.md) `[a](b.md)` ` [c](d.md)\n").links()
        self.assertEqual([link.target for link in found], ["missing.md", "d.md"])

    def test_links_outside_code_blocks_only(self) -> None:
        found = body("```\n[a](x.md)\n```\n[b](y.md) ![i](z.png \"題\")\n").links()
        self.assertEqual([(link.line_number, link.target, link.image) for link in found], [(4, "y.md", False), (4, "z.png", True)])

    def test_nested_link_is_not_resolved(self) -> None:
        found = body("[![i](a.png)](b.md)\n").links()
        self.assertEqual([(link.target, link.image) for link in found], [("a.png", False)])

    def test_link_target_without_spaces_or_parentheses(self) -> None:
        self.assertEqual(body("[a](b c.md) [d](e(f).md) [g]()\n").links(), [])


class Headings(unittest.TestCase):
    def test_heading_forms(self) -> None:
        text = (
            "# 一\n"
            "## 二 ##\n"
            "   ### 三\n"
            "    #### 字下げ4\n"
            "#無空白\n"
            "####### 七\n"
            "## 結論（暫定）\n"
            "##\t タブ \t\n"
            "## 末尾の#\\#\n"
        )
        headings = [(h.level, h.name) for h in body(text).headings]
        self.assertEqual(
            headings,
            [(1, "一"), (2, "二"), (3, "三"), (2, "結論（暫定）"), (2, "タブ"), (2, "末尾の#\\#")],
        )

    def test_headings_in_code_blocks_are_ignored(self) -> None:
        self.assertEqual([h.name for h in body("```\n# 中\n```\n# 外\n").headings], ["外"])

    def test_section_range(self) -> None:
        b = body("## A\na\n### B\nb\n## C\nc\n")
        a, b_heading, c = b.headings
        self.assertEqual(list(b.section_range(a)), [1, 2, 3])
        self.assertEqual(list(b.section_range(b_heading)), [3])
        self.assertEqual(list(b.section_range(c)), [5])


class Tags(unittest.TestCase):
    def test_tag_lines(self) -> None:
        text = "- [FACT] a\n  \t- [OPTION] b\n-  [FACT] c\n* [FACT] d\n- [fact] e\n```\n- [FACT] f\n```\n"
        self.assertEqual([(index, tag) for index, tag, _ in body(text).tag_lines()], [(0, "FACT"), (1, "OPTION")])


class Sizes(unittest.TestCase):
    def test_count_size(self) -> None:
        self.assertEqual(count_size(""), (0, 0))
        self.assertEqual(count_size("a"), (1, 1))
        self.assertEqual(count_size("a\n"), (2, 1))
        self.assertEqual(count_size("a\nb"), (3, 2))
        self.assertEqual(count_size("あ\n\n"), (3, 2))


class LinkResolution(unittest.TestCase):
    NOTE_DIR = (".spec", "notes")

    def resolve(self, target: str) -> links.Resolution:
        return links.resolve(SCHEMAS, self.NOTE_DIR, target)

    def test_skipped_targets(self) -> None:
        for target in ("https://example.com", "mailto:a@b", "C:x", "/abs.md", "#anchor", "?q", "#"):
            with self.subTest(target=target):
                self.assertEqual(self.resolve(target).kind, links.SKIP)

    def test_fragment_and_query_are_removed(self) -> None:
        self.assertEqual(self.resolve("a.md#x?y").path, ".spec/notes/a.md")
        self.assertEqual(self.resolve("a.md?x#y").path, ".spec/notes/a.md")

    def test_percent_decoding(self) -> None:
        self.assertEqual(self.resolve("%E3%81%82.md").path, ".spec/notes/あ.md")
        self.assertEqual(self.resolve("%ZZ.md").path, ".spec/notes/%ZZ.md")
        self.assertEqual(self.resolve("%FF.md").kind, links.BROKEN)

    def test_dot_segments(self) -> None:
        self.assertEqual(self.resolve("./a/../b.md").path, ".spec/notes/b.md")
        self.assertEqual(self.resolve("../../README.md").path, "README.md")
        self.assertEqual(self.resolve("../..").parts, ())
        self.assertEqual(self.resolve("../../../x.md").kind, links.OUTSIDE)
        self.assertEqual(self.resolve("../../../ws/x.md").kind, links.OUTSIDE)
        self.assertEqual(self.resolve("a//b.md").path, ".spec/notes/a/b.md")

    def test_position_exists_does_not_follow_symlinks(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "real").mkdir()
            (root / "real" / "file.md").write_text("x", encoding="utf-8")
            os.symlink("real", root / "link")
            os.symlink("missing", root / "dangling")
            self.assertTrue(links.position_exists(root, ("real", "file.md")))
            self.assertTrue(links.position_exists(root, ("real",)))
            self.assertTrue(links.position_exists(root, ()))
            # 途中のシンボリックリンクはたどらない
            self.assertFalse(links.position_exists(root, ("link", "file.md")))
            # 最後の要素のシンボリックリンクは、壊れていても「ある」
            self.assertTrue(links.position_exists(root, ("link",)))
            self.assertTrue(links.position_exists(root, ("dangling",)))
            # 途中がファイルなら、ない
            self.assertFalse(links.position_exists(root, ("real", "file.md", "x")))
            self.assertFalse(links.position_exists(root, ("real", "nul\0.md")))


if __name__ == "__main__":
    unittest.main()
