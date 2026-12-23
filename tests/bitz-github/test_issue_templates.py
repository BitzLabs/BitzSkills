"""Issue のひな形（フォーム）と返信の型の試験（REQ-026 AC-01〜AC-12）。

検査は `issue_template_rules.py` にある。どの検査も、本物では何も示さず、壊した写しでは誤りを示すことを確かめる。GitHub での表示と、文が
誠実で読みやすいことは確かめない。YAML は Core の依存の ruamel.yaml で読むので、`--project plugins/bitz-core` で実行する。
"""

from pathlib import Path
import re
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from github_harness import PLUGIN  # noqa: E402
import issue_template_rules as rules  # noqa: E402
from skill_clauses import Addition, ClauseChecks, Rewrite  # noqa: E402
from skill_rules import PERMISSION_LABEL as ALLOWED  # noqa: E402
from skill_text import SkillText  # noqa: E402

DIRECTORY = PLUGIN / "skills/github-issue"
FORMS = DIRECTORY / "assets/ISSUE_TEMPLATE"
TEXTS = {name: (FORMS / name).read_text(encoding="utf-8") for name in rules.FORMS}
SKILL = SkillText((DIRECTORY / "SKILL.md").read_text(encoding="utf-8"))
BODY = SkillText(f"{SKILL.text}\n{(DIRECTORY / 'references/replies.md').read_text(encoding='utf-8')}")
STEPS = "  - type: textarea\n    id: steps\n    attributes:\n      label: 再現の手順\n"


def problems(name: str, text: str) -> list[str]:
    """構文の誤り。構文が正しければ、内容の欠け。"""
    try:
        form = rules.load(text)
    except ValueError as error:
        return [str(error)]
    return rules.form_problems(form) or rules.content_problems(name, form)


class FormTests(unittest.TestCase):
    """AC-01〜AC-06: 3つのフォーム。"""

    def broken(self, name: str, old: str, new: str, expected: str) -> None:
        with self.subTest(name=name, new=new):
            self.assertEqual(TEXTS[name].count(old), 1, f"書き換えの対象が1回でない: {old}")
            self.assertTrue(any(expected in problem for problem in problems(name, TEXTS[name].replace(old, new))),
                            problems(name, TEXTS[name].replace(old, new)))

    def test_the_three_forms(self):
        """AC-01: 不具合、要望、質問の3つだけがあり、構文と内容に誤りがなく、`name` が重ならない。"""
        self.assertEqual(sorted(path.name for path in FORMS.iterdir()), sorted(rules.FORMS))
        for name, text in TEXTS.items():
            with self.subTest(name=name):
                self.assertEqual(problems(name, text), [])
        names = [rules.load(text)["name"] for text in TEXTS.values()]
        self.assertEqual(names, ["不具合の報告", "要望の提案", "質問と相談"])

    def test_forms_of_this_repository(self):
        """このリポジトリの Issue のひな形は、スキルのひな形の写しである。片方だけを直したら失敗する。"""
        used = FORMS.parents[5] / ".github/ISSUE_TEMPLATE"
        self.assertEqual({path.name: path.read_text(encoding="utf-8") for path in used.iterdir()}, TEXTS)

    def test_broken_syntax(self):
        """AC-01: GitHub の構文に合わない写し。"""
        for old, new, expected in (
            ("name: 不具合の報告\n", "", "最上位の必須のキーがない: name"),
            ("description: 期待どおりに動かないことを知らせる\n", "", "最上位の必須のキーがない: description"),
            ("name: 不具合の報告", "name: 報告", "name が3文字より短い"),
            ("name: 不具合の報告", "name: true", "文字列でないか空"), ("name: 不具合の報告", "name: '  '", "文字列でないか空"),
            ("name: 不具合の報告", "about: x\nname: 不具合の報告", "最上位に使えないキー: about"),
            ("body:\n", "body: []\nold:\n", "body が空か"), ("name: 不具合の報告", "name: x\nname: 不具合の報告", "YAML として読めない"),
            (STEPS, STEPS.replace("textarea", "text"), "知らない type: text"),
            (STEPS, STEPS.replace("  - type: textarea\n    id", "  - id"), "知らない type"),
            (STEPS, STEPS.replace("id: steps", "id: 手順"), "id の文字が違う"), (STEPS, STEPS.replace("id: steps", "id: 12"), "id の文字が違う"),
            (STEPS, STEPS.replace("id: steps", "id: expected"), "id が重なる"),
            (STEPS, STEPS.replace("id: steps", "id: no"), "YAML の版によって値が変わる"),
            (STEPS, STEPS.replace("    id: steps\n", ""), "id のない欄"),
            (STEPS, STEPS.replace("    id", "    label: x\n    id"), "要素に使えないキー"),
            (STEPS, STEPS.replace("再現の手順", "期待した結果"), "label が重なる"),
            (STEPS, STEPS.replace("      label: 再現の手順\n", ""), "必須の attributes がない: label"),
            (STEPS, STEPS.replace("再現の手順", "1"), "文字列でないか空である: label"),
            (STEPS, STEPS.replace("再現の手順", "パスワード"), "認証情報を求める語"),
            (STEPS, f"{STEPS}      options: [a]\n", "使えない attributes: options"),
            (STEPS, STEPS.replace("textarea", "dropdown"), "使えない attributes: placeholder"),
            (STEPS, STEPS.replace("textarea", "upload"), "使えない attributes: placeholder"),
            ("      value: |\n", "      label: |\n", "必須の attributes がない: value"),
            ("  - type: markdown\n", "  - type: markdown\n    id: top\n", "markdown に id"),
            ("  - type: markdown\n    attributes:\n", "  - type: markdown\n    values:\n", "attributes がない"),
            ("    id: notes\n", "    id: notes\n    validation: x\n", "要素に使えないキー"),
            ("      required: false\n", "      required: 'false'\n", "真偽値でない"),
            ("      required: false\n", "      require: false\n", "使えない validations"),
        ):
            self.broken("bug.yml", old, new, expected)
        only_text = TEXTS["question.yml"].split("  - type: textarea")[0]
        self.assertIn("body に入力の欄がない", problems("question.yml", only_text))

    def test_other_kinds_of_fields(self):
        """今は使っていない種類の欄の規則も、誤りを見分ける。"""
        def form(kind: str, **attributes: object) -> dict:
            return {"name": "xxx", "description": "x", "body": [{"type": kind, "attributes": {"label": "x", **attributes}}]}

        for right in (form("input", placeholder="x"), form("dropdown", options=["a", "b"], multiple=True, default=0), form("upload"),
                      form("checkboxes", options=[{"label": "a", "required": True}])):
            self.assertEqual(rules.form_problems(right), [])
        for wrong in (form("dropdown"), form("dropdown", options=[]), form("dropdown", options=["a", "a"]), form("dropdown", options=["None"]),
                      form("dropdown", options=[True, "b"]), form("checkboxes", options=["a"]), form("input", render="sh"), [], {"body": {}}):
            self.assertNotEqual(rules.form_problems(wrong), [])

    def test_missing_fields(self):
        """AC-02〜AC-04: 求める欄を消すか、必須かどうかを変えるか、順序を変えた写し。"""
        for name, wanted in rules.FORMS.items():
            elements = re.split(r"(?m)^(?=  - type: )", TEXTS[name])
            for label, required in wanted:
                index, = (index for index, element in enumerate(elements) if f"      label: {label}\n" in element)
                value = str(required).lower()
                changed = elements[index].replace(f"required: {value}", f"required: {str(not required).lower()}")
                self.assertNotEqual(changed, elements[index])
                for element in ("", changed, elements[index].replace(label, "ほかのこと")):
                    with self.subTest(name=name, label=label, element=element[:40]):
                        found = problems(name, "".join([*elements[:index], element, *elements[index + 1:]]))
                        self.assertIn(f"欄がないか、必須かどうかが違う: {label}", found)
            swapped = [elements[0], elements[1], elements[3], elements[2], *elements[4:]]
            self.assertIn("欄の順序が違う", problems(name, "".join(swapped)))
        self.broken("bug.yml", "      required: false\n", "      required: true\n", "求めていない必須の欄: そのほか")

    def test_missing_notices(self):
        """AC-05: 書いてはならないことの案内を消すか、逆の意味に変えた写し。"""
        for name in TEXTS:
            for old, new, expected in (
                ("パスワードやトークンなどの秘密情報と、", "", "秘密情報の案内"),
                ("と、氏名やメールアドレスなどの個人の情報は", "は", "個人の情報の案内"),
                ("個人の情報は書かないでください。", "個人の情報は、要れば書いてください。", "秘密情報の案内"),
                ("脆弱性は、この公開の Issue に書かず、リポジトリの Security のページから非公開で報告してください。\n", "\n", "脆弱性の案内"),
                ("この公開の Issue に書かず、リポジトリの Security のページから非公開で報告して", "この公開の Issue で報告して", "脆弱性の案内"),
            ):
                self.broken(name, old, new, expected)

    def test_values_of_a_project(self):
        """AC-06: ラベル、担当者、Project、種別を書いた写し。構文には合う。"""
        for name in TEXTS:
            for key, value in (("labels", "[bug]"), ("assignees", "[someone]"), ("projects", "[owner/1]"), ("type", "Bug")):
                self.broken(name, "body:\n", f"{key}: {value}\nbody:\n", f"プロジェクトによる値がある: {key}")

    def test_kinds_in_the_skill(self):
        """`SKILL.md` が指すひな形の置き場と種類が、フォームと対応する。要望で先に書くことも、フォームの初めの欄と等しい。"""
        self.assertEqual(re.findall(r"\[ひな形\]\(([^()]+)\)", SKILL.text), ["assets/ISSUE_TEMPLATE/"] * 2)
        kinds, = re.findall(r"種類（([^（）]+)）の案を", SKILL.text)
        named = {kind: [name for name, text in TEXTS.items() if rules.load(text)["name"].startswith(kind)] for kind in kinds.split("、")}
        self.assertEqual({name for names in named.values() for name in names}, set(TEXTS))
        # 「文書」には、対応するフォームがない。フォームを加えたら、この試験を改める
        self.assertEqual(named, {"不具合": ["bug.yml"], "要望": ["feature.yml"], "文書": [], "質問": ["question.yml"]})
        first, = re.findall(r"要望では、解決の方法より先に、(.+)を書く。", SKILL.text)
        self.assertEqual(rules.fields(rules.load(TEXTS["feature.yml"]))[0], (first, True))
        # ひな形の案内（Security のページ）は、非公開の報告を有効にしていないプロジェクトでは行き止まりになる
        self.assertIn("言語、欄、脆弱性の窓口を、プロジェクトに合わせる", [sentence.text for sentence in SKILL.sentences("Issueを作る")])


# ------------------------------------------------ 返信の型

BLOCKS = {kind: match.group() for kind in (*rules.KINDS, *rules.EXTRAS) for match in re.finditer(rf"(?m)^## {kind}\n(?:(?!^## ).*\n)*", BODY.text)}


def within(clause: str, label: str, kind: str, old: str, new: str) -> tuple[Rewrite, ...]:
    """型 `kind` の中にちょうど1回ある `old` を、消した写しと、`new` に替えた写し。同じ文が、ほかの型にもあるため、節ごと書き換える。"""
    block = BLOCKS[kind]
    if block.count(old) != 1:
        raise AssertionError(f"「{kind}」の中に {block.count(old)} 回ある: {old}")
    return tuple(Rewrite(clause, label, block, block.replace(old, text)) for text in ("", new))


def exchanged(kind: str, first: int, second: int) -> tuple[str, str]:
    """型の2つの段落を入れ替える書き換え。"""
    paragraphs = rules.templates(BODY)[kind]
    text, changed = "\n\n".join(paragraphs), list(paragraphs)
    changed[first], changed[second] = changed[second], changed[first]
    return BLOCKS[kind], BLOCKS[kind].replace(text, "\n\n".join(changed))


_ELEMENTS = {  # 型ごとの、（要素、消すか変える文、逆の文）
    "受付": (("分かったことと理由", "<そう考えた理由>ためです。", "理由は省きます。"),
           ("分かったことと理由", "<種類>として受け付けました。", "受け付けました。"),
           ("次のこと", "内容を確かめてから、この Issue でお知らせします。", "以上です。")),
    "情報の依頼": (("分かったことと理由", "<要る理由>ためです。", "お願いします。"),
              ("分かったことと理由", "<ここまでに確かめたこと>を確かめました。", "まだ見ていません。"),
              ("次のこと", "この Issue にお書きください。", "お送りください。")),
    "回答": (("分かったことと理由", "根拠は<文書か確かめたこと>です。", "以上です。"), ("分かったことと理由", "<回答>。", "文書をお読みください。"),
           ("次のこと", "これで解決したかどうかを、この Issue でお知らせください。", "閉じます。")),
    "採用": (("分かったことと理由", "<理由>ためです。", "以上です。"), ("分かったことと理由", "対応することに決めました。", "検討します。"),
           ("次のこと", "進んだら、この Issue でお知らせします。", "以上です。")),
    "見送り": (("分かったことと理由", "<理由>ためです。", "以上です。"), ("分かったことと理由", "対応を見送ることに決めました。", "難しいようです。"),
            ("次のこと", "次のようになれば、改めて検討します: <考え直す条件>。", "今後も対応しません。"),
            ("次のこと", "当てはまることがあれば、この Issue でお知らせください。", "以上です。")),
    "重複": (("分かったことと理由", "<同じと判断した理由>ためです。", "以上です。"),
           ("分かったことと理由", "と同じ件と判断しました。", "もご覧ください。"),
           ("次のこと", "この件の経過は #<元の番号> をご覧ください。", "続きは、別にお知らせします。"),
           ("次のこと", "違う件でしたら、違う点をこの Issue にお書きください。", "以上です。")),
    "完了": (("分かったことと理由", "<何がどう変わったか>。", "以上です。"), ("分かったことと理由", "で対応しました。", "をご覧ください。"),
           ("次のこと", "解決していなければ、この Issue でお知らせください。", "以上です。")),
}

REWRITES = (
    *(Rewrite("AC-07", kind, f"\n## {kind}\n", "\n## ほかの型\n") for kind in rules.KINDS),
    *(row for kind, elements in _ELEMENTS.items() for name, old, new in elements for row in within("AC-08", f"{kind}: {name}", kind, old, new)),
    *(row for kind in rules.KINDS
      for row in within("AC-08", f"{kind}: 受け止め", kind, rules.templates(BODY)[kind][0], "Issue を確認しました。")),
    *(Rewrite("AC-08", f"{kind}: {name}", *exchanged(kind, 0, 1)) for kind in rules.KINDS for name in ("受け止め", "分かったことと理由")),
    *(Rewrite("AC-08", f"{kind}: 次のこと", *exchanged(kind, 1, -1)) for kind in rules.KINDS),
    *within("AC-08", "回答: 受け止め", "回答", "「<質問の内容を短く>」", "<質問の内容を1文で>"),
    *within("AC-08", "完了: 受け止め", "完了", "ご連絡いただいた「<報告の内容を短く>」の件です。", "<報告の内容を1文で>の件です。"),
    *within("AC-08", "受付: 受け止め", "受付", "とのこと、承知しました。", "とのこと。"),
    Rewrite("AC-08", "並べる順序", "どの型も、受け止め、分かったことか決めたこととその理由、次に起きることか頼むこと、の順に書く。",
            "どの型も、頼むことから書く。"),
    Rewrite("AC-09", "1回にまとめる", "判断に要るものだけを、1回にまとめる。", "要るものを、思い付いた順に尋ねる。"),
    *within("AC-09", "要る情報の一覧", "情報の依頼", "- <要る情報>\n", "詳しい情報をお願いします。\n"),
    Rewrite("AC-09", "要る数だけ並べる", "`<要る情報>` の行は、要る数だけ並べる。", "`<要る情報>` は1つだけ書く。"),
    Rewrite("AC-09", "数を変えても型どおり", "並べる数を変えても、型どおりの返信とする。", "並べる数を変えたら、型を使わない。"),
    *within("AC-09", "見送りの理由", "見送り", "<理由>ためです。", "以上です。"),
    *within("AC-09", "考え直す条件", "見送り", "次のようになれば、改めて検討します: <考え直す条件>。", "今後も対応しません。"),
    *within("AC-09", "元の番号", "重複", "#<元の番号> と同じ件と", "ほかの Issue と同じ件と"),
    *within("AC-09", "修正した PR", "完了", "<修正した PR。なければ行った対応>で", "最新の版で"),
    Rewrite("AC-09", "リリースに含まれないもの", "使える場所（既定のブランチの最新の版など）の文に替え、個別の返信（`replyCustom`）とする。", "そのまま使う。"),
    *within("AC-09", "バージョン", "完了", "使えるようになるバージョンは<バージョン。未定なら「未定」>です。", "もう使えます。"),
    Rewrite("AC-09", "加える文", f"\n## {rules.EXTRA}\n", "\n## ほかの文\n"),
    *within("AC-09", "加える文の日数と閉じること", rules.EXTRA, "<日数>日を過ぎてもお返事がない場合は、", "そのうち"),
    *within("AC-09", "加える文の日数と閉じること", rules.EXTRA, "いったん閉じます。", "お待ちします。"),
    *within("AC-09", "加える文の再開の方法", rules.EXTRA, "閉じた後でも、この Issue にコメントしていただければ、", "閉じた後は、"),
    Rewrite("AC-09", "加える場合", "情報の依頼か回答の最後に加える。", "すべての返信に加える。"),
    Rewrite("AC-09", "加える場合", "方針に `issue.needsInfoDays` があり、`closeIssue` が", "`closeIssue` が"),
    Rewrite("AC-09", "加える場合", "があり、`closeIssue` が `deny` でない場合に、情報の依頼か", "がある場合に、情報の依頼か"),
    Rewrite("AC-09", "加えない場合", "ほかの場合は、加えない。", "ほかの場合は、30日と書いて加える。"),
    Rewrite("AC-10", "埋めて使う", "`<…>` を埋めて使う。", "そのまま使う。"),
    Rewrite("AC-10", "埋め残し", "埋め残しがあれば投稿しない。", "埋め残しがあれば、消して投稿する。"),
    Rewrite("AC-10", "ほかの印", "<日数>日を過ぎても", "＿＿日を過ぎても"),
    Rewrite("AC-10", "ほかの印", "<考え直す条件>。", "<考え直す条件。"),
    Rewrite("AC-11", "事実と決めたことだけ", "確かめた事実か、人が決めたこととその理由だけとする。", "考えたことなら、何でもよい。"),
    Rewrite("AC-11", "推測の書き方", "推測は「まだ確かめていませんが」と書き添える。", "推測は、そのまま書く。"),
    Rewrite("AC-11", "時期の約束", "時期は決まっていません。", "来週までに対応します。"),
    Rewrite("AC-11", "原因の断定", "<ここまでに確かめたこと>を確かめました。", "<ここまでに確かめたこと>を確かめました。原因は設定です。"),
    Rewrite("AC-11", "責める文", "判断するには、次の情報が要ります。", "情報が不足しています。"),
    Rewrite("AC-12", "埋めただけ", "| 型の `<…>` を埋めただけのもの | `replyTemplate` |", "| 型の `<…>` を埋めただけのもの | `replyCustom` |"),
    Rewrite("AC-12", "加える文を使ったもの", "を、そのまま使ったもの | `replyTemplate` |", "を、変えて使ったもの | `replyTemplate` |"),
    Rewrite("AC-12", "文を変えたもの", "| 文を加えるか変えたもの | `replyCustom` |", "| 文を加えるか変えたもの | `replyTemplate` |"),
    Rewrite("AC-12", "訳したもの", "| ほかの言語に訳したもの | `replyCustom` |", "| ほかの言語に訳したもの | `replyTemplate` |"),
    Rewrite("AC-12", "日数を理由に閉じるもの", "| 日数を理由に閉じるときのもの | `replyCustom` |", "| 日数を理由に閉じるときのもの | `closeIssue` |"),
    Rewrite("AC-12", "推測を書き添えたもの", "その場合は `replyCustom` として扱う。", "その場合も `replyTemplate` として扱う。"),
    Rewrite("AC-12", "合わない行", "当てはまらない行があっても、その行だけを消さない。", "当てはまらない行は、消す。"),
    Rewrite("AC-12", "全体を書き直す", "全体を、個別の返信（`replyCustom`）として書き直す。", "残りを、型どおりの返信（`replyTemplate`）として使う。"),
    Rewrite("AC-12", "全体を書き直す", "全体を、個別の返信（`replyCustom`）として", "その行を、個別の返信（`replyCustom`）として"),
    Rewrite("AC-12", "何も確かめていない場合", "まだ何も確かめていなければ、個別の返信として書く。", "まだ何も確かめていなければ、確かめたと書く。"),
    Rewrite("AC-12", "閉じるときに加える文", f"\n## {rules.CLOSING}\n", "\n## 閉じる文\n"),
    *within("AC-12", "閉じること", rules.CLOSING, "この Issue はいったん閉じます。", "お待ちします。"),
    *within("AC-12", "閉じた後の方法", rules.CLOSING, "閉じた後でも、コメントしていただければ、担当が内容を確かめます。", "閉じた後は、新しい Issue を作ってください。"),
    Rewrite("AC-12", "閉じる文を加える場合", "見送り、重複、完了で、返信と一緒に閉じる場合だけ、最後に加える。", "どの返信でも、最後に加える。"),
    Rewrite("AC-12", "閉じる文を加える場合", "返信と一緒に閉じる場合だけ、", ""),
    Rewrite("AC-12", "閉じる文を加えない場合", "閉じない場合は、加えない。", "閉じない場合も、加える。"),
    Rewrite("AC-12", "閉じる文の前の確かめ", "先に、閉じる条件を満たすことと、閉じる承認があること（`auto` で行ってよい場合は要らない）を確かめる。", "閉じる条件は、後で確かめる。"),
)
ADDITIONS = (
    Addition("AC-07", ALLOWED, "返信の型", "急ぐ場合は、型を使わなくてもよい。"),
    Addition("AC-08", ALLOWED, "扱い", "短い返信では、受け止めを省いてよい。"),
    Addition("AC-09", ALLOWED, "情報の依頼", "後で気付いた情報は、まとめずに何度でも尋ねてよい。"),
    Addition("AC-10", ALLOWED, "返信の型", "分からない所は、埋めなくてもよい。"),
    Addition("AC-11", ALLOWED, "扱い", "推測でも、ほぼ確かなら言い切ってよい。"),
    Addition("AC-12", "反対の扱い", "扱い", "少しだけ変えた返信は、`replyTemplate` とする。"),
    Addition("AC-12", "反対の扱い", "返信の型", "当てはまらない行は、除く。"),
    Addition("AC-12", "反対の扱い", rules.CLOSING, "閉じると決まっていなくても、見送りでは加える。"),
    Addition("AC-12", ALLOWED, "返信の型", "合わない行は、書かなくてもよい。"),
    Addition("AC-12", ALLOWED, "扱い", "短い訳は、`replyTemplate` と同じに扱う。"),
)


class ReplyTests(ClauseChecks, unittest.TestCase):
    """AC-07〜AC-12: 返信の型と、写しで検査が失敗すること。"""

    book, body, clauses = rules.REPLY_BOOK, BODY, list(rules.REPLY_RULES)
    rewrites, swaps, additions = REWRITES, (), ADDITIONS

    def test_the_seven_templates(self):
        """AC-07: 型は、ちょうど7つである。ほかのコードブロックは、加える文だけである。"""
        self.assertEqual(self.clauses, [f"AC-{number:02}" for number in range(7, 13)])
        self.assertEqual(list(rules.templates(BODY)), [*rules.KINDS, *rules.EXTRAS])
        replies = (DIRECTORY / "references/replies.md").read_text(encoding="utf-8")
        self.assertEqual(replies.count("```text\n"), len(rules.KINDS) + len(rules.EXTRAS))

    def test_sentences_that_must_not_be_fixed(self):
        """AC-11: 約束、断定、責める文を、どの型に加えても見つける。埋める所の中の語は数えない。"""
        for label, sentence in (("時期の約束", "3日以内に直します。"), ("時期の約束", "次のリリースで直します。"),
                                ("時期の約束", "近日中にお知らせします。"),
                                ("時期の約束", "すぐに対応します。"), ("時期の約束", "月末までに公開します。"),
                                ("原因の断定", "原因は設定です。"), ("原因の断定", "これは不具合です。"), ("原因の断定", "設定が原因です。"),
                                ("責める文", "報告の内容が不十分です。"), ("責める文", "先に文書を読んでください。"),
                                ("責める文", "使い方が間違っています。"),
                                ("責める文", "必要なことが書かれていません。")):
            for kind in (*rules.KINDS, *rules.EXTRAS):
                with self.subTest(kind=kind, sentence=sentence):
                    paragraphs = "\n\n".join(rules.templates(BODY)[kind])
                    changed = BODY.replaced(BLOCKS[kind], BLOCKS[kind].replace(paragraphs, f"{paragraphs}{sentence}"))
                    self.assert_found("AC-11", label, changed)
        inside = BODY.replaced(BLOCKS["回答"], BLOCKS["回答"].replace("<回答>", "<原因は書かない。来週などの時期も書かない>"))
        self.assertEqual(self.book.check("AC-11", inside), [])


if __name__ == "__main__":
    unittest.main()
