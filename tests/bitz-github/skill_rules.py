"""スキルの本文が、要求の句の要素を定めているかを調べる部品。`github-pr` と `github-issue` の検査が使う。

- 検査は、本文を受け取り、欠けている記述と、反対の記述の一覧を返す。空なら、どちらもない。
- 1つの要素は、該当する節の1つの文で確かめる。ほかの節の似た文、見出し、コードブロックでは満たさない。
- 反対の記述は、節によらず、本文の全体（`description` と見出しを含む）で調べる。
- 許す文（「してよい」「省ける」「ただし」「を除く」「済んだものと数える」など。「なるべく」のように弱める文を含む）と、操作を行うか先へ進むと
  述べる文（「統合する」「消す」「進む」などで終わる文）は、調べて `RuleBook.known` に載せたものだけを認める。載せた文を変えるか、新しく加えると、
  主題の合う句の検査が失敗する。主題の合う句がなくても、`unknown_permissions` の試験が失敗する。
- 反対の記述は、決まった言い方で見分けるので、ここにない言い方は見つけられない。文章の意味は、人の検分でも確かめる。
"""

from __future__ import annotations

from collections.abc import Callable
import re
from typing import NamedTuple, Protocol

from skill_text import HEADING, ITEM, ROW, SkillText

PERMISSION_LABEL = "知らない許す文"
PERMIT = re.compile("|".join((
    # 許す、省く、弱める
    r"ても?(よい|良い|いい|かまわない|構わない|差し支えない|問題ない)|でも(よい|良い|いい)|(構い|かまい|差し支えあり|問題あり)ません|(よい|いい)です",
    r"(必要|要)[はが](ない|無い)|要らない|不要|省(いて|ける|略|き、)|省く$|任意|[なの無]くても|(できる|許す|認める|可能である|みなす)$",
    r"(確認|承認|読ま|調べ|待た|得|取ら|示さ|確かめ|聞か)(ずに?、?|なしに|なしで).*(?<!ない)$",
    r"(無視する|飛ばす|十分である|足りる)$|(読ま|見|調べ|示さ|止まら|渡さ)ない$",
    r"原則|なるべく|できれば|できるだけ|可能な限り|望ましい|推奨",
    # 例外を作る
    r"例外|限りでない|ただし|別と(する|します)|外と(する|します)|を除(く|いて|き)|場合を除",
    r"(だけ|のみ)の(とき|時)|(最初|初め|最後|前回?)の[^、]{0,8}(だけ|のみ).*(?<!ない)$|\d+(分|時間|日|週間).*(たて|経|過ぎ|応答|返事)",
    # 別のもので済んだことにする
    r"代わりに(する|なる|できる)$|と扱う$|(承認|指示|ない|済み).*として扱う$|(もの|こと)と(する|数える|考える|扱う)$|に(含む|含める|数える)$|"
    r"同じ(重み|扱い)|同じに扱う|優先(する|して)",
)))
ACTION = re.compile(
    r"(統合|消去|削除|破棄|解除|プッシュ|公開|投稿|実行|変更|コミット|作成|実施|返信|編集|再開|移動|ロック|通知|約束|断定)する$|"
    r"(進む|進める|移る|消す|外す|片付ける|捨てる|送る|送り直す|載せる|貼る|行う|続ける|続く|切り替える|替える|済ませる|採る|選ぶ|置く|始める|使う|"
    r"試す|開く|見る|ておく|閉じる|開き直す|付ける|作る|分ける|写す)$")
NEGATIVE = re.compile(r"(ない|ません|止まる|止める)$")


class Finding(NamedTuple):
    label: str
    detail: str


class Rule(Protocol):
    label: str

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]: ...


class RuleBook(NamedTuple):
    """1つの要求の検査。`problems` は、1行のコマンドの行ってはならない使い方を、組の名前と理由で返す。

    `prohibited` に合う項目が、節 `never` の、最後の文が `lead` に合う段落の後の一覧にあれば、行わない操作の名前として、反対の記述に数えない。
    """

    clauses: dict[str, tuple[Rule, ...]]
    known: frozenset[str]
    problems: Callable[[str], list[tuple[str, str]]]
    never: str
    lead: str
    prohibited: str

    def check(self, clause: str, body: SkillText) -> list[Finding]:
        """句 `clause` の、欠けている記述と反対の記述。"""
        return [finding for rule in self.clauses[clause] for finding in rule.findings(body, self)]

    def found_labels(self, clause: str, body: SkillText) -> set[str]:
        return {finding.label for finding in self.check(clause, body)}

    def labels(self, clause: str) -> set[str]:
        return {rule.label for rule in self.clauses[clause]}

    def needed_labels(self, clause: str) -> set[str]:
        """あるはずの記述の要素。残りは、ないはずの記述の要素である。"""
        return {rule.label for rule in self.clauses[clause] if not isinstance(rule, AGAINST)}

    def excused(self, body: SkillText) -> set[str]:
        return self.known | {item for item in body.items_after(self.never, self.lead) if re.search(self.prohibited, item)}

    def unknown_permissions(self, body: SkillText) -> list[str]:
        """許す文と、操作を行うか進むと述べる文のうち、調べて載せていないもの。見出しと表の行は、許す文だけを調べる。"""
        found = []
        for sentence in body.sentences():
            acts = sentence.kind not in (HEADING, ROW) and ACTION.search(sentence.text)
            if sentence.text not in self.known and (acts or PERMIT.search(unquoted(sentence.text))):
                found.append(sentence.text)
        return found


def unquoted(text: str) -> str:
    """「」の中を除く。引用した主張や節の名前は、本文の許しではない。"""
    return re.sub(r"「[^「」]*」", "", text)


def _matches(text: str, patterns: tuple[str, ...]) -> bool:
    return all(re.search(pattern, text) for pattern in patterns)


class Need(NamedTuple):
    """`section` の1つの文が、`patterns` のすべてに合う。"""

    label: str
    section: str
    patterns: tuple[str, ...]

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        found = any(_matches(sentence.text, self.patterns) for sentence in body.sentences(self.section) if sentence.kind != HEADING)
        return [] if found else [Finding(self.label, f"「{self.section}」に、該当する文がない")]


class NeedItem(NamedTuple):
    """`section` の、最後の文が `lead` に合う段落のすぐ後の箇条書きに、`patterns` のすべてに合う項目がある。"""

    label: str
    section: str
    lead: str
    patterns: tuple[str, ...]

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        found = any(_matches(item, self.patterns) for item in body.items_after(self.section, self.lead))
        return [] if found else [Finding(self.label, f"「{self.section}」の一覧に、該当する項目がない")]


class NeedOrder(NamedTuple):
    """`section` の箇条書きで、`first` に合う文が、`second` に合う文より前にある。`adjacent` なら、すぐ前にある。"""

    label: str
    section: str
    first: str
    second: str
    adjacent: bool = False

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        steps = [sentence.text for sentence in body.sentences(self.section) if sentence.kind == ITEM]
        first, second = ([index for index, step in enumerate(steps) if re.search(pattern, step)] for pattern in (self.first, self.second))
        if first and second and (first[0] + 1 in second if self.adjacent else first[0] < second[0]):
            return []
        return [Finding(self.label, f"「{self.section}」の文が、ないか、順序が違う")]


class NeedNext(NamedTuple):
    """`section` の地の文で、`first` に合う文のすぐ後に、`second` に合う文がある。段落と箇条書きの、どちらの文も数える。"""

    label: str
    section: str
    first: str
    second: str

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        texts = [sentence.text for sentence in body.sentences(self.section) if sentence.kind != HEADING]
        found = any(re.search(self.first, text) and re.search(self.second, follower) for text, follower in zip(texts, texts[1:]))
        return [] if found else [Finding(self.label, f"「{self.section}」の続く2つの文が、ないか、離れている")]


class NeedCode(NamedTuple):
    """`section` のコードブロックに、`pattern` の全体に合う行がある。"""

    label: str
    section: str
    pattern: str

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        found = any(re.fullmatch(self.pattern, line.text) for line in body.sentences(self.section, code=True))
        return [] if found else [Finding(self.label, f"「{self.section}」のコードブロックに、該当する行がない")]


class Never(NamedTuple):
    """打ち消しで終わらない文に、`pattern` に合うものがない。行わないことの一覧の項目と、調べた許す文は除く。"""

    label: str
    pattern: str

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        excused = book.excused(body)
        return [Finding(self.label, sentence.text) for sentence in body.sentences()
                if re.search(self.pattern, sentence.text) and sentence.text not in excused and not NEGATIVE.search(sentence.text)]


class NoPermission(NamedTuple):
    """`topic` に合う、許す文か進める文が、調べて載せたもののほかにない。"""

    topic: str
    label: str = PERMISSION_LABEL

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        return [Finding(self.label, text) for text in book.unknown_permissions(body) if re.search(self.topic, text)]


class NeverCommand(NamedTuple):
    """コードブロックの行と、文中のコマンドに、`group` の行ってはならない使い方がない。使わないと書いた文の中のコマンドは除く。"""

    label: str
    group: str

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        excused = book.excused(body)
        lines = [line.text for line in body.sentences(code=True)]
        lines += [span for sentence, span in body.spans() if sentence.text not in excused and not NEGATIVE.search(sentence.text)]
        return [Finding(self.label, f"{reason}: {line}") for line in lines for group, reason in book.problems(line) if group == self.group]


class OnlyItems(NamedTuple):
    """`section` の、最後の文が `lead` に合う段落のすぐ後の箇条書きに、`patterns` のどれにも合わない項目がない。"""

    label: str
    section: str
    lead: str
    patterns: tuple[str, ...]

    def findings(self, body: SkillText, book: RuleBook) -> list[Finding]:
        return [Finding(self.label, item) for item in body.items_after(self.section, self.lead)
                if not any(re.search(pattern, item) for pattern in self.patterns)]


AGAINST = (Never, NoPermission, NeverCommand, OnlyItems)  # 反対の記述を探す検査。ほかは、あるはずの記述を探す
