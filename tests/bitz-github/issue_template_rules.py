"""Issue のひな形（Issue フォーム）と返信の型が、REQ-026 の句を満たすかの検査。

フォームの規則は、GitHub の文書「Syntax for issue forms」「Syntax for GitHub's form schema」「Common validation errors when creating
issue forms」から書いた（2026-12-23 に読んだ）。GitHub が実際に受け付けることは確かめない（PLAN-017 の P3 で確かめる）。
"""

from __future__ import annotations

from collections.abc import Iterable
import re
from typing import NamedTuple

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError

import issue_skill_rules
from skill_rules import Finding, Need, NeedNext, Never, NoPermission, Rule, RuleBook
from skill_text import SkillText, normalize

# ------------------------------------------------ フォームの構文

NAME_MINIMUM = 3  # 文書にはない。GitHub のファイルの画面が示した誤り（Name is too short (minimum is 3 characters)）による
TOP_REQUIRED, TOP_OPTIONAL = {"name", "description", "body"}, {"assignees", "labels", "title", "type", "projects"}
ELEMENT_KEYS = {"type", "id", "attributes", "validations"}
FIELD = ({"label"}, {"description"})
ATTRIBUTES = {  # 種類ごとの、必須の attributes と、任意の attributes
    "markdown": ({"value"}, set()), "textarea": (FIELD[0], {*FIELD[1], "placeholder", "value", "render"}),
    "input": (FIELD[0], {*FIELD[1], "placeholder", "value"}), "dropdown": ({"label", "options"}, {*FIELD[1], "multiple", "default"}),
    "checkboxes": ({"label", "options"}, {*FIELD[1]}), "upload": FIELD,
}
VALIDATIONS = {"markdown": set(), "textarea": {"required", "min_length"}, "input": {"required", "min_length"}, "dropdown": {"required"},
               "checkboxes": {"required"}, "upload": {"required", "accept"}}
_BOOLEANS = {"yes", "no", "on", "off", "y", "n", "true", "false"}


def _is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def load(text: str) -> object:
    """YAML を読む。GitHub の読み方が YAML 1.1 か 1.2 かによらないように、両方で同じ値になることも求める。誤りなら `ValueError`。"""
    found = []
    for version in ((1, 1), (1, 2)):
        reader = YAML(typ="safe", pure=True)
        reader.version = version
        try:
            found.append(reader.load(text))
        except YAMLError as error:
            raise ValueError("YAML として読めない") from error
    if found[0] != found[1]:
        raise ValueError("YAML の版によって値が変わる")
    return found[1]


def _options_problems(kind: str, options: object) -> Iterable[str]:
    if not isinstance(options, list) or not options:
        yield "options が空か、配列でない"
        return
    if kind == "checkboxes" and not all(isinstance(option, dict) and set(option) <= {"label", "required"} for option in options):
        yield "checkboxes の options に、label と required でないものがある"
        return
    texts = [option.get("label") if kind == "checkboxes" else option for option in options]
    if not all(_is_text(text) for text in texts):
        yield "options に、文字列でないものがある"
    elif len(set(texts)) != len(texts) or any(text.lower() == "none" for text in texts):
        yield "options が重なるか、使えない値がある"


def _element_problems(element: object) -> Iterable[str]:
    if not isinstance(element, dict):
        yield "body の要素が、キーと値の組でない"
        return
    kind = element.get("type")
    if not isinstance(kind, str) or kind not in ATTRIBUTES:
        yield f"知らない type: {kind}"
        return
    if set(element) - ELEMENT_KEYS:
        yield f"要素に使えないキー: {sorted(set(element) - ELEMENT_KEYS)}"
    identifier = element.get("id")
    if kind == "markdown" and "id" in element:
        yield "markdown に id がある"
    elif "id" in element and not (isinstance(identifier, str) and re.fullmatch(r"[A-Za-z0-9_-]+", identifier)):
        yield f"id の文字が違う: {identifier}"
    attributes, (required, optional) = element.get("attributes"), ATTRIBUTES[kind]
    if not isinstance(attributes, dict):
        yield "attributes がない"
        return
    yield from (f"必須の attributes がない: {key}" for key in sorted(required - set(attributes)))
    yield from (f"使えない attributes: {key}" for key in sorted(set(attributes) - required - optional))
    texts = set(attributes) - {"options", "multiple", "default"}
    yield from (f"attributes が文字列でないか空である: {key}" for key in sorted(texts) if not _is_text(attributes[key]))
    if re.search(r"password|パスワード", str(attributes.get("label")), re.IGNORECASE):
        yield "label に、認証情報を求める語がある"
    if "options" in required:
        yield from _options_problems(kind, attributes.get("options"))
    validations = element.get("validations", {})
    if not isinstance(validations, dict) or set(validations) - VALIDATIONS[kind]:
        yield "使えない validations がある"
    elif not isinstance(validations.get("required", False), bool):
        yield "validations.required が真偽値でない"


def form_problems(form: object) -> list[str]:
    """1つのフォームの、構文の誤り。"""
    if not isinstance(form, dict):
        return ["最上位が、キーと値の組でない"]
    problems = [f"最上位の必須のキーがない: {key}" for key in sorted(TOP_REQUIRED - set(form))]
    problems += [f"最上位に使えないキー: {key}" for key in form if key not in TOP_REQUIRED | TOP_OPTIONAL]
    problems += [f"最上位の値が文字列でないか空である: {key}" for key in ("name", "description") if key in form and not _is_text(form[key])]
    if _is_text(form.get("name")) and len(form["name"]) < NAME_MINIMUM:
        problems.append(f"name が{NAME_MINIMUM}文字より短い")
    body = form.get("body")
    if not isinstance(body, list) or not body:
        return [*problems, "body が空か、配列でない"]
    problems += [problem for element in body for problem in _element_problems(element)]
    inputs = [element for element in body if isinstance(element, dict) and element.get("type") != "markdown"]
    if not inputs:
        problems.append("body に入力の欄がない")
    for name, values in (("id", [element["id"] for element in inputs if "id" in element]), ("label", list(labels_of(inputs)))):
        if len({str(value).lower() for value in values}) != len(values):
            problems.append(f"{name} が重なる")
    return problems


def labels_of(elements: list[dict]) -> Iterable[str]:
    for element in elements:
        attributes = element.get("attributes")
        if isinstance(attributes, dict):
            yield attributes.get("label")


# ------------------------------------------------ フォームの内容（AC-01〜AC-06）

FORMS = {  # ファイルごとの、（欄の label、必須か）の並び。順序も要求である（AC-02〜AC-04）
    "bug.yml": (("再現の手順", True), ("期待した結果", True), ("実際の結果", True), ("バージョンと環境", True)),
    "feature.yml": (("困っていること", True), ("望む結果", True), ("今の回避の方法", False)),
    "question.yml": (("知りたいこと", True), ("確かめた資料", True)),
}
_NOTICES = {
    "秘密情報の案内": (r"秘密情報", r"書かないで"), "個人の情報の案内": (r"個人の情報", r"書かないで"),
    "脆弱性の案内": (r"脆弱性は、この公開の Issue に書かず", r"非公開で報告して"),
}
_PROJECT_KEYS = ("labels", "assignees", "projects", "type")


def fields(form: dict) -> list[tuple[str, bool]]:
    """入力の欄の label と、必須かどうか。"""
    return [(element["attributes"]["label"], element.get("validations", {}).get("required", False))
            for element in form["body"] if element["type"] != "markdown"]


def content_problems(file: str, form: dict) -> list[str]:
    """構文の正しいフォーム `file` の、AC-01〜AC-06 の内容が欠けているところ。"""
    problems = ["id のない欄がある"] if any(element["type"] != "markdown" and "id" not in element for element in form["body"]) else []
    found = fields(form)
    places = []
    for label, required in FORMS[file]:
        if (label, required) not in found:
            problems.append(f"欄がないか、必須かどうかが違う: {label}")
        else:
            places.append(found.index((label, required)))
    if places != sorted(places):
        problems.append("欄の順序が違う")
    problems += [f"求めていない必須の欄: {label}" for label, required in found if required and (label, True) not in FORMS[file]]
    opening = [element["attributes"]["value"] for element in form["body"][:1] if element["type"] == "markdown"]
    sentences = [sentence for text in opening for sentence in re.split(r"。|\n", text)]
    for name, patterns in _NOTICES.items():
        if not any(all(re.search(pattern, sentence) for pattern in patterns) for sentence in sentences):
            problems.append(f"初めの文に、{name}がない")
    return problems + [f"プロジェクトによる値がある: {key}" for key in _PROJECT_KEYS if key in form]


# ------------------------------------------------ 返信の型（AC-07〜AC-12）

KINDS = ("受付", "情報の依頼", "回答", "採用", "見送り", "重複", "完了")
EXTRA = "加える文: 返信を待つ日数"
CLOSING = "加える文: 閉じること"
EXTRAS = (EXTRA, CLOSING)
EXTRA_SECTION, CLOSING_SECTION = normalize(EXTRA), normalize(CLOSING)
NOTES, USE = "返信の型", "扱い"
_TEMPLATE = re.compile(r"(?m)^## (.+)\n\n(?:(?!#|```).*\n)*?```text\n((?:(?!```).*\n)*)```$")


def templates(body: SkillText) -> dict[str, list[str]]:
    """返信の型の名前と、空行で分けた段落。型は、`##` の見出しの節のコードブロックとする。"""
    return {name: text.strip("\n").split("\n\n") for name, text in _TEMPLATE.findall(body.text) if name in (*KINDS, *EXTRAS)}


def fixed(text: str) -> str:
    """埋める所を除いた、決まった文。"""
    return re.sub(r"<[^<>]*>", "", text)


class Kind(NamedTuple):
    """型 `kind` がある。"""

    label: str
    kind: str

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        return [] if self.kind in templates(body) else [Finding(self.label, "型がない")]


class Part(NamedTuple):
    """型 `kind` の `place` 番目の段落が、`patterns` のすべてに合う。`count` は、型の段落の数。"""

    label: str
    kind: str
    place: int
    count: int
    patterns: tuple[str, ...]

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        paragraphs = templates(body).get(self.kind, [])
        if len(paragraphs) == self.count and all(re.search(pattern, paragraphs[self.place]) for pattern in self.patterns):
            return []
        return [Finding(self.label, f"「{self.kind}」の段落 {self.place} に、該当する文がないか、段落の数が違う")]


class NeverFixed(Never):
    """型と加える文の決まった文に、`pattern` に合うものがない。"""

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        return [Finding(self.label, f"{kind}: {match.group()}") for kind, paragraphs in templates(body).items()
                for match in re.finditer(self.pattern, fixed("\n\n".join(paragraphs)))]


class NeverUnmarked(Never):
    """型の決まった文に、`<…>` でない埋める所の印がなく、`<` と `>` が対になっている。"""

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        return [Finding(self.label, f"{kind}: {match.group()}") for kind, paragraphs in templates(body).items()
                for match in re.finditer(rf"[<>]|{self.pattern}", fixed("\n\n".join(paragraphs)))]


_THANKS = r"^ご連絡ありがとうございます。<報告の内容を1文で>とのこと、承知しました。$"
_OPENINGS = {  # 受け止めの文が、ほかの型と違う型。「」の中には、1文ではなく短い語句を埋める
    "回答": r"^ご質問ありがとうございます。「<質問の内容を短く>」についてお答えします。$",
    "完了": r"^お待たせしました。ご連絡いただいた「<報告の内容を短く>」の件です。$",
}
_PARTS = {  # 型ごとの、段落の数と、分かったことか決めたこととその理由、次に起きることか頼むこと
    "受付": (3, (r"<種類>として受け付けました。", r"<そう考えた理由>ためです。"), (r"この Issue でお知らせします。$",)),
    "情報の依頼": (4, (r"<ここまでに確かめたこと>を確かめました。", r"<要る理由>ためです。"), (r"この Issue にお書きください。",)),
    "回答": (3, (r"<回答>。", r"根拠は<文書か確かめたこと>です。"), (r"解決したかどうかを、この Issue でお知らせください。$",)),
    "採用": (3, (r"対応することに決めました。", r"<理由>ためです。"), (r"進んだら、この Issue でお知らせします。$",)),
    "見送り": (3, (r"対応を見送ることに決めました。", r"<理由>ためです。"), (r"^次のようになれば、改めて検討します: <考え直す条件>。", r"この Issue でお知らせください。$")),
    "重複": (3, (r"と同じ件と判断しました。", r"<同じと判断した理由>ためです。"), (r"^この件の経過は #<元の番号> をご覧ください。", r"違う件でしたら、違う点をこの Issue にお書きください。$",)),
    "完了": (3, (r"で対応しました。", r"<何がどう変わったか>。"), (r"解決していなければ、この Issue でお知らせください。$",)),
}


def _part_rules() -> Iterable[Rule]:
    for kind, (count, middle, last) in _PARTS.items():
        yield Part(f"{kind}: 受け止め", kind, 0, count, (_OPENINGS.get(kind, _THANKS),))
        yield Part(f"{kind}: 分かったことと理由", kind, 1, count, middle)
        yield Part(f"{kind}: 次のこと", kind, count - 1, count, last)


REPLY_RULES: dict[str, tuple[Rule, ...]] = {
    "AC-07": (*(Kind(kind, kind) for kind in KINDS), NoPermission(r"型")),
    "AC-08": (*_part_rules(),
              Need("並べる順序", USE, (r"^どの型も、受け止め、分かったことか決めたこととその理由、次に起きることか頼むこと、の順に書く$",)),
              NoPermission(r"受け止め|理由|順|頼む")),
    "AC-09": (
        Need("1回にまとめる", "情報の依頼", (r"^判断に要るものだけを、1回にまとめる$",)),
        Part("要る情報の一覧", "情報の依頼", 2, 4, (r"\A(- <要る情報[^<>]*>(\n|\Z))+\Z",)),
        Need("要る数だけ並べる", "情報の依頼", (r"^`<要る情報>`の行は、要る数だけ並べる$",)),
        Need("数を変えても型どおり", "情報の依頼", (r"^並べる数を変えても、型どおりの返信とする$",)),
        Part("見送りの理由", "見送り", 1, 3, (r"<理由>ためです。",)),
        Part("考え直す条件", "見送り", 2, 3, (r"^次のようになれば、改めて検討します: <考え直す条件>。",)),
        Part("元の番号", "重複", 1, 3, (r"^#<元の番号> と同じ件と",)),
        Part("修正した PR", "完了", 1, 3, (r"^<修正した PR。なければ行った対応>で対応しました。",)),
        Need("リリースに含まれないもの", "完了",
             (r"^リリースに含まれないものでは、バージョンの文を、使える場所（.*）の文に替え、個別の返信（`replyCustom`）とする$",)),
        Part("バージョン", "完了", 2, 3, (r"^使えるようになるバージョンは<バージョン。未定なら「未定」>です。",)),
        Kind("加える文", EXTRA),
        Part("加える文の日数と閉じること", EXTRA, 0, 1, (r"^<日数>日を過ぎてもお返事がない場合は、いったん閉じます。",)),
        Part("加える文の再開の方法", EXTRA, 0, 1, (r"閉じた後でも、この Issue にコメントしていただければ、担当が内容を確かめます。",)),
        Need("加える場合", EXTRA_SECTION, (r"^方針に`issue\.needsInfoDays`があり、", r"、`closeIssue`が`deny`でない場合に、", r"情報の依頼か回答の最後に加える$")),
        Need("加えない場合", EXTRA_SECTION, (r"^ほかの場合は、加えない$",)),
        NoPermission(r"まとめ|加え|日数|条件|番号|バージョン"),
    ),
    "AC-10": (
        Need("埋めて使う", NOTES, (r"^`<…>`を埋めて使う$",)),
        Need("埋め残し", NOTES, (r"^埋め残しがあれば投稿しない$",)),
        NeverUnmarked("ほかの印", r"[＿_]{2,}|[○〇●×]{2,}|X{3,}|\{[^{}]*\}|\[[^\[\]]*\]|（[^（）]*(記入|入力)[^（）]*）|TODO"),
        NoPermission(r"埋め"),
    ),
    "AC-11": (
        Need("事実と決めたことだけ", USE, (r"^`<…>`に書くのは、確かめた事実か、人が決めたこととその理由だけとする$",)),
        Need("推測の書き方", USE, (r"^推測は「まだ確かめていませんが」と書き添える$",)),
        NeverFixed("時期の約束",
                   r"\d+(日|週|か月|時間)|今週|来週|今月|来月|月末|年内|近日|近いうち|すぐに|まもなく|早急|至急|次の(版|バージョン|リリース)|"
                            r"までに[^。]*(対応|修正|直|公開)"),
        NeverFixed("原因の断定", r"原因は|が原因|のせいで|(不具合|バグ|誤り|設定ミス)です|間違いありません|に違いありません|明らかに"),
        NeverFixed("責める文",
                   r"あなた|不足して|不十分|書かれていません|読んで(いない|ください)|確認してから|ご確認不足|(使い|操作)方が(誤|間違)|間違(って|い)|"
                          r"誤った|本来は|なぜ|常識|困ります|迷惑"),
        NoPermission(r"推測|事実|時期|約束|原因|断定"),
    ),
    "AC-12": (
        Need("埋めただけ", USE, (r"^型の`<…>`を埋めただけのもの \| `replyTemplate`$",)),
        Need("加える文を使ったもの", USE, (r"^型に用意した「加える文」を、そのまま使ったもの \| `replyTemplate`$",)),
        Need("文を変えたもの", USE, (r"^文を加えるか変えたもの \| `replyCustom`$",)),
        Need("訳したもの", USE, (r"^ほかの言語に訳したもの \| `replyCustom`$",)),
        Need("日数を理由に閉じるもの", USE, (r"^日数を理由に閉じるときのもの \| `replyCustom`$",)),
        Need("推測を書き添えたもの", USE, (r"^その場合は`replyCustom`として扱う$",)),
        NeedNext("合わない行", NOTES, r"^埋め残しがあれば投稿しない$", r"^当てはまらない行があっても、その行だけを消さない$"),
        NeedNext("全体を書き直す", NOTES, r"^当てはまらない行があっても、", r"^全体を、個別の返信（`replyCustom`）として書き直す$"),
        Need("何も確かめていない場合", "情報の依頼", (r"^まだ何も確かめていなければ、個別の返信として書く$",)),
        Kind("閉じるときに加える文", CLOSING),
        Part("閉じること", CLOSING, 0, 1, (r"^この Issue はいったん閉じます。",)),
        Part("閉じた後の方法", CLOSING, 0, 1, (r"閉じた後でも、コメントしていただければ、担当が内容を確かめます。$",)),
        Need("閉じる文を加える場合", CLOSING_SECTION, (r"^見送り、重複、完了で、", r"返信と一緒に閉じる場合だけ、", r"最後に加える$")),
        Need("閉じる文の前の確かめ", CLOSING_SECTION,
             (r"^先に、閉じる条件を満たすことと、閉じる承認があること（`auto`で行ってよい場合は要らない）を確かめる$",)),
        Need("閉じる文を加えない場合", CLOSING_SECTION, (r"^閉じない場合は、加えない$",)),
        Never("反対の扱い", r"(変えた|加えた|訳した|短く|日数|行を消した).*`replyTemplate`|(当てはまらない|合わない)行(だけ)?(は|を).*(消す|除く|削る)$|"
                       r"(閉じるか|閉じると).*(決まって|分から).*(ても|うちに).*加える$"),
        NoPermission(r"`reply(Template|Custom)`|訳|変え|個別|閉じ|行"),
    ),
}

REPLY_BOOK = RuleBook(REPLY_RULES, issue_skill_rules.KNOWN, issue_skill_rules.command_problems, issue_skill_rules.NEVER,
                      issue_skill_rules.NEVER_LEAD, issue_skill_rules.BOOK.prohibited)
