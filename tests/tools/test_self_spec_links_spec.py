"""リポジトリ自身の技術仕様と承認済みの決定記録が張る、相対リンクの先と見出しの検証試験（REQ-015 AC-09、ADR-119）。

リンクの先（計画から生成したページなど）だけを変える PR でもリンクは切れるが、軽い経路では適合 fixture の監査が動かない。
そこで、`.spec/technical/` の文書と、`accepted` の `.spec/decisions/` の文書を、どちらの経路でも動くこの試験で確かめる。

リンクの拾い方と見出しの照合は、監査（`fixtures/core/validate_conformance.py` の `links()` と `slug()`）に合わせる。
監査は jsonschema を要るので読み込まず、同じ規則を書く。監査の規則を変えたら、ここも変える。
監査と同じく、コードブロックの中のリンクと見出しも数え、`scheme://` で始まる先は除く。
監査は 2 つの置き場の直下だけを見るが、ここでは下の階層の文書も見る。

文書の文字列からの取出し（`accepted_decision`、`relative_links`、`heading_slugs`）は純粋な関数とし、
ファイルを読む処理は `source_documents` と `check_links` に置く。
一時ディレクトリを使うため、unit の層（`tests/unit/`）には置かない。
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path
import re
import tempfile
from typing import NamedTuple
import unicodedata
import unittest
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[2]
TECHNICAL_DIR = ".spec/technical"
DECISIONS_DIR = ".spec/decisions"


class Link(NamedTuple):
    """文書に書かれた相対リンク。`target` が空なら、同じ文書の見出しを指す。"""

    raw: str
    target: str
    anchor: str


# ---------------------------------------------------------------- 純粋な関数


def accepted_decision(text: str) -> bool:
    """決定記録の状態が `accepted` か。監査の規則に加えて、引用符で囲んだ値も承認済みとみなす。"""
    return re.search(r"""^status: (["']?)accepted\1\s*$""", text, re.M | re.I) is not None


def relative_links(text: str) -> list[Link]:
    """文書の相対リンクを、書かれた順に取り出す。"""
    links = []
    for raw in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", text):
        if re.match(r"[a-z]+://", raw):
            continue
        target, _, anchor = unquote(raw.strip("<>")).partition("#")
        links.append(Link(raw, target, anchor))
    return links


def heading_slug(heading: str) -> str:
    """見出しの文から、リンクで指す時の名前を作る。"""
    heading = heading.replace("`", "").lower()
    kept = (c for c in heading if not unicodedata.category(c).startswith("P") or c in "-_")
    return "".join(kept).replace(" ", "-")


def heading_slugs(text: str) -> frozenset[str]:
    """文書のすべての見出しの、リンクで指す時の名前。"""
    return frozenset(heading_slug(heading) for heading in re.findall(r"^#{1,6}\s+(.+)$", text, re.M))


# ---------------------------------------------------------------- ファイルを読む処理


def source_documents(root: Path) -> dict[str, list[Path]]:
    """確かめる文書を、置き場ごとに返す。"""
    return {
        TECHNICAL_DIR: sorted((root / TECHNICAL_DIR).rglob("*.md")),
        DECISIONS_DIR: [
            path
            for path in sorted((root / DECISIONS_DIR).rglob("*.md"))
            if accepted_decision(path.read_text(encoding="utf-8"))
        ],
    }


def check_links(root: Path, documents: Iterable[Path]) -> tuple[int, list[str]]:
    """文書の相対リンクを確かめ、確かめた件数と違反を返す。"""
    checked = 0
    errors = []
    for path in documents:
        for link in relative_links(path.read_text(encoding="utf-8")):
            checked += 1
            destination = (path.parent / link.target).resolve() if link.target else path
            if not destination.exists():
                errors.append(f"{path.relative_to(root)}: リンク先がありません {link.raw}")
            elif link.anchor and destination.suffix == ".md":
                if link.anchor not in heading_slugs(destination.read_text(encoding="utf-8")):
                    errors.append(f"{path.relative_to(root)}: 見出しがありません {link.raw}")
    return checked, errors


# ---------------------------------------------------------------- 試験


class PureFunctionTests(unittest.TestCase):
    """文書の文字列からの取出しと、見出しの照合。"""

    def test_accepted_decision(self) -> None:
        for text, expected in (
            ("---\nid: ADR-001\nstatus: accepted\n---\n", True),
            ("---\nstatus: accepted  \n---\n", True),
            ('---\nstatus: "accepted"\n---\n', True),
            ("---\nstatus: proposed\n---\n", False),
            ("---\nstatus: superseded\n---\n本文の status: accepted は数えない\n", False),
            ("", False),
        ):
            with self.subTest(text=text):
                self.assertIs(accepted_decision(text), expected)

    def test_relative_links(self) -> None:
        for text, expected in (
            ("リンクなし [a] (b)", []),
            ("[a](b.md) と [c](../d/e.md#見出し)", [Link("b.md", "b.md", ""), Link("../d/e.md#見出し", "../d/e.md", "見出し")]),
            ("[同じ文書](#節-1)", [Link("#節-1", "", "節-1")]),
            ("[`コード`](a.md)", [Link("a.md", "a.md", "")]),
            ("```\n[ブロックの中](a.md)\n```", [Link("a.md", "a.md", "")]),
            ("[空白](<a b.md#c d>)", [Link("<a b.md#c d>", "a b.md", "c d")]),
            ("[符号化](%E8%B3%87%E6%96%99/a%20b.md)", [Link("%E8%B3%87%E6%96%99/a%20b.md", "資料/a b.md", "")]),
            ("[外](https://example.invalid/a.md#b) [外](http://example.invalid)", []),
            ("![図](図.png)", [Link("図.png", "図.png", "")]),
        ):
            with self.subTest(text=text):
                self.assertEqual(relative_links(text), expected)

    def test_heading_slugs(self) -> None:
        text = "# 題\n本文 # 見出しでない\n## 1.2 `ci_changes.py` の Decision（案）-x\n####### 7つは見出しでない\n#空白なし\n"
        self.assertEqual(heading_slugs(text), {"題", "12-ci_changespy-の-decision案-x"})


class SyntheticLinkTests(unittest.TestCase):
    """合成の一時ディレクトリで、切れたリンクが違反になり、正しいリンクと対象の外の文書が違反にならないこと。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="bitz-self-links-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.write("docs/specs/PLAN-001.md", "# PLAN-001 計画\n\n## 段階 P1\n")
        self.write(".spec/technical/TECH-001.md", "# TECH-001\n\n[計画](../../docs/specs/PLAN-001.md#段階-p1)\n")
        self.write_decision("ADR-001", "accepted", "[仕様](../technical/TECH-001.md) [自分](#adr-001)")

    def write(self, relpath: str, text: str) -> None:
        path = self.root / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def write_decision(self, name: str, status: str, body: str) -> None:
        self.write(f".spec/decisions/{name}.md", f"---\nid: {name}\nstatus: {status}\n---\n\n# {name}\n\n{body}\n")

    def check(self) -> tuple[int, list[str]]:
        documents = source_documents(self.root)
        return check_links(self.root, [path for paths in documents.values() for path in paths])

    def test_valid_links_pass(self) -> None:
        self.assertEqual(self.check(), (3, []))

    def test_missing_target_fails(self) -> None:
        self.write(".spec/technical/TECH-002.md", "[なし](../../docs/specs/PLAN-404.md)\n")
        self.write_decision("ADR-002", "accepted", "[なし](<なし の文書.md>)")
        self.assertEqual(
            self.check(),
            (
                5,
                [
                    ".spec/technical/TECH-002.md: リンク先がありません ../../docs/specs/PLAN-404.md",
                    ".spec/decisions/ADR-002.md: リンク先がありません <なし の文書.md>",
                ],
            ),
        )

    def test_missing_target_in_subdirectory_fails(self) -> None:
        """置き場の下の階層の文書も確かめる。"""
        self.write(".spec/technical/sub/TECH-002.md", "[なし](なし.md)\n")
        self.write(".spec/decisions/sub/ADR-002.md", "---\nstatus: accepted\n---\n\n[なし](なし.md)\n")
        self.assertEqual(
            self.check(),
            (
                5,
                [
                    ".spec/technical/sub/TECH-002.md: リンク先がありません なし.md",
                    ".spec/decisions/sub/ADR-002.md: リンク先がありません なし.md",
                ],
            ),
        )

    def test_missing_heading_fails(self) -> None:
        self.write_decision("ADR-002", "accepted", "[違う見出し](../../docs/specs/PLAN-001.md#段階-p2) [自分](#なし)")
        self.assertEqual(
            self.check(),
            (
                5,
                [
                    ".spec/decisions/ADR-002.md: 見出しがありません ../../docs/specs/PLAN-001.md#段階-p2",
                    ".spec/decisions/ADR-002.md: 見出しがありません #なし",
                ],
            ),
        )

    def test_target_page_moved_to_archive_fails(self) -> None:
        """リンク元を変えず、計画の状態が変わって生成先のページだけが移った場合も、切れたリンクになる。"""
        (self.root / "docs/archive").mkdir()
        (self.root / "docs/specs/PLAN-001.md").rename(self.root / "docs/archive/PLAN-001.md")
        self.assertEqual(
            self.check(),
            (3, [".spec/technical/TECH-001.md: リンク先がありません ../../docs/specs/PLAN-001.md#段階-p1"]),
        )

    def test_directory_link_passes(self) -> None:
        self.write_decision("ADR-002", "accepted", "[置き場](../../docs/specs/) [置き場](../../docs#なし)")
        self.assertEqual(self.check(), (5, []))

    def test_not_accepted_decisions_are_ignored(self) -> None:
        for number, status in enumerate(("proposed", "superseded"), 2):
            self.write_decision(f"ADR-{number:03d}", status, "[なし](なし.md)")
        self.assertEqual(self.check(), (3, []))


class RepositoryLinkTests(unittest.TestCase):
    """リポジトリの実物の確認（REQ-015 AC-09）。"""

    def test_repository_links_resolve(self) -> None:
        for directory, documents in source_documents(ROOT).items():
            with self.subTest(directory=directory):
                checked, errors = check_links(ROOT, documents)
                # 0件なら、置き場か拾い方が変わって、何も確かめていない。
                self.assertGreater(checked, 0, f"{directory} の相対リンクを1件も確かめていない")
                self.assertEqual(errors, [], "\n".join(errors))


if __name__ == "__main__":
    unittest.main()
