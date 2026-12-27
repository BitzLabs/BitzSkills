"""`AGENTS.md` と `agents/` が、固定した複製の資料への参照と、このリポジトリだけの差分を持つことの試験（REQ-036、ADR-115）。

- 守る文は、節と文を決めて調べ、文を抜いた写しと、守りを失わせる書き換えの写しで失敗することを確かめる。
- 規則の本文の重なり（AC-02）は、資料と同じ文がそのままあることだけを見つける。言い換えた重なりと、文にない例外は、独立の検分で確かめる。
- リンクは、ファイルと見出しの両方が解決することを確かめる。

標準ライブラリだけを使い、ファイルを書かない。
`uv run --project plugins/bitz-core python tests/bitz-core/run_test_files.py tests/tools/test_agent_rules.py`
"""

from __future__ import annotations

from pathlib import Path
import re
from typing import NamedTuple
import unittest

ROOT = Path(__file__).resolve().parents[2]
AGENTS, PROCESS, REVIEWER = "AGENTS.md", "agents/review-process.md", "agents/reviewer.md"
IMPLEMENTER, NUMBERS, SKILLS = "agents/implementer.md", "agents/document-ids.md", "agents/skills.md"
RULES = (AGENTS, "CLAUDE.md", ".codex/instructions.md", *sorted(path.relative_to(ROOT).as_posix() for path in (ROOT / "agents").glob("*.md")))
DEFINITIONS = sorted(path.relative_to(ROOT).as_posix() for pattern in (".claude/agents/*.md", ".codex/agents/*.toml", ".agents/plugins/*/agents/*.md")
                     for path in ROOT.glob(pattern))

REVIEW = ".agents/skills/quality-review/references/"
IMPLEMENT = ".agents/skills/sdd-implement/references/"
MATERIALS = {
    PROCESS: (REVIEW + "requesting-reviews.md", REVIEW + "agent-definitions.md"),
    REVIEWER: (REVIEW + "reviewer-conduct.md",),
    IMPLEMENTER: (IMPLEMENT + "delegation.md",),
    NUMBERS: (IMPLEMENT + "extension-cli.md",),
}
LINK = re.compile(r"(?<!!)\[[^\]\n]*\]\(([^)\s]+)\)")
SENTENCE = re.compile(r"[^。\n|]+。?")


def read(document):
    return (ROOT / document).read_text(encoding="utf-8")


def section(text, heading):
    """見出し heading の節（下の見出しを含む）を返す。None なら全体。"""
    if heading is None:
        return text
    match = re.search(rf"(?m)^(#+) {re.escape(heading)}$", text)
    if not match:
        return ""
    end = re.search(rf"(?m)^#{{1,{len(match.group(1))}}} ", text[match.end():])
    return text[match.end():match.end() + end.start()] if end else text[match.end():]


def anchor(heading):
    """GitHub の見出しのアンカー。"""
    value = re.sub(r"[^\w\- ]", "", re.sub(r"`", "", heading.strip()).lower())
    return value.replace(" ", "-")


def link_problems(document, text):
    problems = []
    for target in LINK.findall(text):
        if re.match(r"[a-z]+:", target):
            continue
        path, _, fragment = target.partition("#")
        file = (ROOT / document).parent / path if path else ROOT / document
        if not file.exists():
            problems.append(f"{document}: {target} がない")
        elif fragment and fragment not in {anchor(value) for value in re.findall(r"(?m)^#+ (.+)$", file.read_text(encoding="utf-8"))}:
            problems.append(f"{document}: {target} の見出しがない")
    return problems


class Rule(NamedTuple):
    """文書 `document` の節 `heading` にある文。`broken` は、守りを失わせる (元の文字列, 替える文字列)。"""
    ac: str
    document: str
    heading: str | None
    sentence: str
    broken: tuple = ()

    def problems(self, text):
        return [] if self.sentence in section(text, self.heading) else [f"{self.document}「{self.heading}」に文がない: {self.sentence}"]


REVIEW_SECTION, DELEGATE, RANGE = "レビューの実施", "サブエージェントへの委譲", "使う範囲"
GUARDED = "後に回さない守りの設定"
CORRECT = "plugins/bitz-quality/skills/quality-review/references/"

RULE_LIST = (
    # AC-01 AGENTS.md に残すもの（ADR-115 の Decision 2）
    Rule("AC-01", AGENTS, REVIEW_SECTION, "**統合する変更は、すべて独立のレビューを受ける。** Core の作業と、PLAN で管理しない作業にも当てはまる。", (
        ("統合する変更は、すべて", "PLAN で管理する変更は、"),)),
    Rule("AC-01", AGENTS, REVIEW_SECTION, "レビューの後に変えた箇所も、統合の前に検分を受ける。", (("統合の前に検分を受ける", "統合の後に検分を受ける"),)),
    Rule("AC-01", AGENTS, REVIEW_SECTION, "が示すものだけで、迷えば受ける。担当は`reviewer`とし、司令塔の会話を継がせずに起動する。", (
        ("継がせずに起動する", "継がせて起動する"), ("迷えば受ける", "迷えば省く"))),
    Rule("AC-01", AGENTS, "禁止（実行しない）", "- `main` への直接コミットと直接push"),
    Rule("AC-01", AGENTS, "禁止（実行しない）", "- 認証情報・トークン類"),
    Rule("AC-01", AGENTS, "事前確認が必要（ユーザーの明示承認なしに実行しない）", "- リポジトリ外への書き込み・上書き・削除"),
    Rule("AC-01", AGENTS, "Git操作の承認", "次はユーザーが許可済みで、都度の確認は不要とする。上の「禁止」に当たる操作は含まない。"),
    Rule("AC-01", AGENTS, "検証義務", "- 他エージェントの「成功しました」という自己申告を信用せず、下記の検証コマンドを自分で再実行する"),
    Rule("AC-01", AGENTS, "検証コマンド", "CI の通過だけでローカル検証を省かない。"),
    Rule("AC-01", AGENTS, "文書の作法", "裁定済みの提案資料と ADR の本文は書き換えない"),
    Rule("AC-01", AGENTS, "使い捨ての検証", "- リポジトリの外に作らない。OS の一時ディレクトリ（`/tmp` など）にも書かない"),
    Rule("AC-01", AGENTS, DELEGATE, "サブエージェントは委譲された作業を実行し、司令塔から指示された場合だけ再委譲する。", (("指示された場合だけ再委譲する", "指示がなくても再委譲する"),)),
    *(Rule("AC-01", AGENTS, DELEGATE, f"| `{role}` | `agents/{role}.md` |") for role in ("fixture-author", "implementer", "worker", "reviewer")),
    Rule("AC-01", AGENTS, DELEGATE, "- 順序は、仕様の改訂（司令塔）→ fixture（`fixture-author`）→ fixture の検収と Gate A → 実装（`implementer`）→"),
    Rule("AC-01", AGENTS, DELEGATE, "`fixture-author`には Core のソースを\n  読ませない。"),
    Rule("AC-01", AGENTS, DELEGATE, "- 同じファイルを複数のエージェントに同時編集させない。"),
    Rule("AC-01", AGENTS, DELEGATE, "- 検収は司令塔が行う。サブエージェントの報告を信用せず、", (("検収は司令塔が行う", "検収は担当が行う"),)),
    Rule("AC-01", AGENTS, DELEGATE, "- 仕様解釈が必要な点はサブエージェントに決めさせず、司令塔がユーザーへ上げる", (("決めさせず、", "決めさせ、"),)),
    Rule("AC-01", AGENTS, "置き場と版", "**`.agents/`の下の複製を直接編集しない**。"),
    Rule("AC-01", AGENTS, RANGE, "次の4つは範囲の外で、スキルが選ばれてもその手順に従わない"),
    Rule("AC-01", AGENTS, "呼ぶ時点", "| TASK の独立のレビュー | `quality-review` | `reviewer`（本文を読む） |"),
    Rule("AC-01", AGENTS, "`github-pr`、`github-setup`、`github-issue`", "- サブエージェントには、この3つのスキルを使わせない。"),
    Rule("AC-01", AGENTS, "置き場と命名", "リポジトリ内の `.worktrees/<短い作業名>/` とする"),
    Rule("AC-01", AGENTS, "作業中のルール", "- 他のセッション・エージェントが使っている worktree には触らない"),
    Rule("AC-01", AGENTS, "文書の番号", "文書を作った直後、その文書のコミットを push する前、草案をレビューに出す直前、PR を作る前、統合の承認を求める前"),
    Rule("AC-01", AGENTS, "コミット・PR 規約", "- **範囲の外の変更を示す**。PR を作る前と、統合の承認を求める前に、", (("PR を作る前と、統合の承認を求める前に、", "統合の後に、"),)),
    Rule("AC-01", AGENTS, "コミット・PR 規約", "- **コミットの ID を成果物へ記録する PR はマージコミットで統合する**。"),
    Rule("AC-01", AGENTS, "実行体", "導入はリポジトリの外への書き込みなので、エージェントは実行せず、利用者が各自の環境で行う。"),
    # AC-03 優先の順
    Rule("AC-03", AGENTS, RANGE, "- 食い違えば、本ファイル、`agents/`、固定した複製の資料とスキルの本文の順に従う。", (("本ファイル、`agents/`、固定した複製の", "固定した複製の、`agents/`、本ファイルの"),)),
    # AC-04 対象外の作業
    Rule("AC-04", AGENTS, RANGE, "- レビュー、委譲、文書の番号の確認は、範囲の外の作業、PLAN で管理しない作業、`fixture-author`と`implementer`の作業でも、同じ基準に従う。", (
        ("PLAN で管理しない作業、`fixture-author`", "`fixture-author`"),)),
    Rule("AC-04", AGENTS, RANGE, "そこから示す参照資料だけを読み、`SKILL.md`へはたどらない。これは、スキルを使うことに当たらない", (("へはたどらない", "へたどる"),)),
    *(Rule("AC-04", AGENTS, RANGE, f"| [`{path}`]({path}) |") for path in (PROCESS, REVIEWER, IMPLEMENTER, NUMBERS)),
    Rule("AC-04", REVIEWER, "読むもの", "では、`SKILL.md` に従わず、本書と、上の資料と、そこから示す参照資料だけを使う"),
    Rule("AC-04", IMPLEMENTER, None, "`SKILL.md` は読みません。資料を読むことは、スキルを使うことに当たりません。"),
    # AC-02 急ぐ直し
    Rule("AC-02", PROCESS, "急ぐ直し", "日付を付けて書く。書いた時から効く。次に固定先を進める時までに、一般の規則は正本（`plugins/`）に移し、ここから消す"),
    # AC-05 守りの設定
    Rule("AC-05", PROCESS, GUARDED, "`AGENTS.md`のガードレールと「レビューの実施」、本書、`agents/reviewer.md`"),
    Rule("AC-05", PROCESS, GUARDED, f"`{CORRECT}`の`requesting-reviews.md`、`reviewer-conduct.md`、`agent-definitions.md`"),
    Rule("AC-05", PROCESS, GUARDED, "`plugins/bitz-sdd/skills/sdd-implement/references/`の`delegation.md`、`extension-cli.md`"),
    Rule("AC-05", PROCESS, GUARDED, "`.agents/skills/`、`.agents/skills-pin.json`"),
    Rule("AC-05", PROCESS, GUARDED, "`.claude/`と`.codex/`の権限と hook、方針ファイル（`.github/bitz-github.toml`）、CI の権限、検査を外すか弱める変更"),
)


def sentences(text):
    """リンクの先と印を除いた、30字以上の文。"""
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return {value for value in (re.sub(r"[\s`*\[\]]|^\d+\.|^-", "", match) for match in SENTENCE.findall(text)) if len(value) >= 30}


class AgentRulesTests(unittest.TestCase):
    def assert_rules(self, ac):
        for rule in RULE_LIST:
            if rule.ac == ac:
                with self.subTest(rule=rule.sentence):
                    self.assertEqual([], rule.problems(read(rule.document)))

    def test_ac01_agents_md_keeps_the_standing_rules(self):
        self.assert_rules("AC-01")

    def test_ac02_agents_documents_refer_to_the_materials(self):
        """agents/ の4つが、固定した複製の資料を指し、資料と同じ文を持たない。"""
        self.assert_rules("AC-02")
        for document, materials in MATERIALS.items():
            text = read(document)
            for material in materials:
                with self.subTest(document=document, material=material):
                    self.assertRegex(text, rf"\]\(\.\./{re.escape(material)}(#[^)]*)?\)")
                    self.assertEqual(set(), sentences(text) & sentences(read(material)))

    def test_ac03_order_of_precedence(self):
        self.assert_rules("AC-03")

    def test_ac04_work_outside_the_skills(self):
        self.assert_rules("AC-04")

    def test_ac05_guarded_settings(self):
        """守りの設定に挙げたファイルが、すべて実在する。"""
        self.assert_rules("AC-05")
        for name in ("requesting-reviews.md", "reviewer-conduct.md", "agent-definitions.md"):
            self.assertTrue((ROOT / CORRECT / name).is_file(), name)
        for path in ("plugins/bitz-sdd/skills/sdd-implement/references/delegation.md", "plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md",
                     ".agents/skills", ".agents/skills-pin.json", ".github/bitz-github.toml"):
            self.assertTrue((ROOT / path).exists(), path)

    def test_links_resolve(self):
        for document in RULES:
            with self.subTest(document=document):
                self.assertEqual([], link_problems(document, read(document)))

    def test_no_reference_to_removed_sections(self):
        """節の番号をなくした文書を、節の番号で指さない。移した節の名前を AGENTS.md の節として指さない。"""
        for document in (*RULES, *DEFINITIONS):
            text = read(document)
            with self.subTest(document=document):
                self.assertNotRegex(text, r"(review-process|reviewer|document-ids)\.md`?\)?\s*(の\s*)?§")
                self.assertNotRegex(text, r"AGENTS\.md`?\s*の「(評価の作業場所|使い捨ての検証)」の方法")

    # ---- 試験が気付くこと ----

    def test_rules_fail_without_their_sentences(self):
        for rule in RULE_LIST:
            text = read(rule.document)
            with self.subTest(rule=rule.sentence):
                part = section(text, rule.heading)
                self.assertEqual(1, part.count(rule.sentence))
                self.assertTrue(rule.problems(text.replace(part, part.replace(rule.sentence, ""))))
            for old, new in rule.broken:
                with self.subTest(rule=rule.sentence, new=new):
                    self.assertIn(old, part)
                    self.assertTrue(rule.problems(text.replace(part, part.replace(old, new))))

    def test_copied_sentences_and_broken_links_are_found(self):
        material = REVIEW + "requesting-reviews.md"
        copied = read(PROCESS) + "\n- 帯は、作業の計画か品質計画に書かれたものを使い、違えば高い方とする。なければ、頼む側が次の目安で仮に決め、理由を依頼文に書く。\n"
        self.assertTrue(sentences(copied) & sentences(read(material)))
        self.assertTrue(link_problems(PROCESS, "[資料](../.agents/skills/none.md)"))
        self.assertTrue(link_problems(PROCESS, "[資料](verification.md#ない節)"))


if __name__ == "__main__":
    unittest.main()
