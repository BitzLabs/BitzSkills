"""試験の層と構造の規範（REQ-014、ADR-108）が、正本と4つのスキルの文にあることを確かめる試験。

確かめるのは、文、リンク、記録の形式だけである。モデルが規範のとおり動くことは示さない。
文の判定は、同じ文（または同じ箇条、続く2文）に、条件と義務の要点がそろうことを見る。語の有無だけでは合格にしない。
ネットワークと git を使わず、一時ディレクトリの外に書かない。
"""

import copy
from dataclasses import dataclass
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import unicodedata
import unittest
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[2]
PLUGINS = ROOT / "plugins"

# スキルの名前と、それを持つプラグイン
SKILLS = {
    "bitz-core": "bitz-core",
    "sdd-plan": "bitz-sdd",
    "sdd-implement": "bitz-sdd",
    "sdd-track": "bitz-sdd",
    "sdd-converge": "bitz-sdd",
    "quality-plan": "bitz-quality",
    "quality-review": "bitz-quality",
}
CHANGED_SKILLS = ("sdd-plan", "sdd-implement", "quality-plan", "quality-review")
SDD_SKILLS = ("sdd-plan", "sdd-implement")
RESOURCES = ("schemas", "examples")

CANONICAL = "quality-plan/references/structure-and-tests.md"
QUALITY_PLAN = "quality-plan/SKILL.md"
QUALITY_REVIEW = "quality-review/SKILL.md"
SDD_PLAN = "sdd-plan/SKILL.md"
SDD_PLANNING = "sdd-plan/references/planning.md"
SDD_IMPLEMENT = "sdd-implement/SKILL.md"
SDD_EXECUTION = "sdd-implement/references/execution.md"

LAYERS = ("unit", "integration", "e2e", "arch", "conformance")
EVIDENCE_IDS = {
    "dependency-check", "dependency-review", "branch-measurement", "branch-test-map", "branch-explanation",
}


# ---- 置き場 ----

def skill_path(plugins, document):
    """`<スキル>/<相対パス>` を、plugins/ の配置の中のパスにする。"""
    skill, relative = document.split("/", 1)
    return plugins / SKILLS[skill] / "skills" / skill / relative


def copy_plugins(destination):
    """plugins/ の配置の写しを作る。スキルと、品質管理の schemas・examples だけを写す。"""
    for skill, plugin in SKILLS.items():
        shutil.copytree(PLUGINS / plugin / "skills" / skill, destination / plugin / "skills" / skill)
    for name in RESOURCES:
        shutil.copytree(PLUGINS / "bitz-quality" / name, destination / "bitz-quality" / name)
    return destination


def flatten(plugins, destination):
    """7つのスキルを1つのディレクトリに並べた配置（.agents/ と同じ形）を、plugins/ の配置から組み立てる。"""
    for skill, plugin in SKILLS.items():
        shutil.copytree(plugins / plugin / "skills" / skill, destination / "skills" / skill)
    for name in RESOURCES:
        shutil.copytree(plugins / "bitz-quality" / name, destination / name)
    return destination


# ---- Markdown の読み取り ----

HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
LIST_ITEM = re.compile(r"^(\s*)(?:[-*+]|\d+[.)])\s+")
FENCE = re.compile(r"^\s*(```|~~~)")
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)+\|?\s*$")
INLINE_LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")


def normalize(text):
    """表記の揺れを除く。全角と半角をそろえ、リンクの先、強調、コードの記号、空白を消す。"""
    text = INLINE_LINK.sub(r"\1", unicodedata.normalize("NFKC", text))
    return re.sub(r"[`*\s]", "", text)


def body_lines(text):
    """先頭のフロントマターとコードフェンスを除いた行を、(開始位置, 行) で返す。"""
    lines, offset, fence = [], 0, None
    raw = text.splitlines(keepends=True)
    front = raw and raw[0].strip() == "---"
    for index, line in enumerate(raw):
        start, offset = offset, offset + len(line)
        if front:
            front = index == 0 or line.strip() != "---"
            continue
        mark = FENCE.match(line)
        if mark:
            fence = None if fence == mark.group(1) else fence or mark.group(1)
            lines.append((start, "\n"))
            continue
        lines.append((start, "\n" if fence else line))
    return lines


def headings(text):
    """(開始位置, 深さ, 見出し) を順に返す。"""
    found = []
    for start, line in body_lines(text):
        match = HEADING.match(line)
        if match:
            found.append((start, len(match.group(1)), match.group(2)))
    return found


def section_range(text, name):
    """見出し name の節の範囲を返す。下の階層の節を含む。見出しがなければ None を返す。"""
    found = headings(text)
    for index, (start, depth, title) in enumerate(found):
        if normalize(title) == normalize(name):
            following = (item[0] for item in found[index + 1:] if item[1] <= depth)
            return start, next(following, len(text))
    return None


@dataclass(frozen=True)
class Block:
    """1つの段落、箇条、または表の行。whole_end は、入れ子の箇条を含めた終わりの位置。"""
    start: int
    end: int
    whole_end: int


def blocks(text):
    """本文を、段落、箇条、表の行に分ける。"""
    result = []  # [開始, 自身の終わり, 入れ子を含む終わり, 字下げ（箇条だけ）]
    current, open_items = None, []
    for start, line in body_lines(text):
        end = start + len(line)
        if HEADING.match(line):
            current, open_items = None, []
            continue
        if not line.strip():
            current = None
            continue
        item = LIST_ITEM.match(line)
        if item:
            indent = len(item.group(1))
            open_items = [parent for parent in open_items if parent[3] < indent]
            current = [start, end, end, indent]
            result.append(current)
            open_items.append(current)
        elif line.startswith("|") or current is None:
            if not line[0].isspace():
                open_items = []
            current = [start, end, end, None]
            result.append(current)
        else:
            current[1] = end
        for opened in [current, *open_items]:
            opened[2] = end
    return [Block(*entry[:3]) for entry in result]


def sentences(text, block):
    """ブロックを句点で分けた範囲を返す。表の行は分けない。"""
    if text.startswith("|", block.start):
        return [(block.start, block.end)]
    spans, start = [], block.start
    for match in re.finditer("。", text[block.start:block.end]):
        spans.append((start, block.start + match.end()))
        start = block.start + match.end()
    if text[start:block.end].strip():
        spans.append((start, block.end))
    return spans


@dataclass(frozen=True)
class Table:
    header: tuple
    rows: tuple


def tables(text):
    """Markdown の表を返す。区切りの行で見つけるので、コードフェンスの中の表も含む。"""
    def cells(line):
        return tuple(normalize(cell) for cell in line.strip().strip("|").split("|"))

    result, lines = [], text.splitlines()
    for index, line in enumerate(lines):
        if index == 0 or not TABLE_RULE.match(line) or "|" not in lines[index - 1]:
            continue
        rows = []
        for row in lines[index + 1:]:
            if "|" not in row:
                break
            rows.append(cells(row))
        result.append(Table(cells(lines[index - 1]), tuple(rows)))
    return result


# ---- 規範の文の判定 ----

# 義務を弱める述べ方。文か句の終わりにこれがあれば、義務の文と認めない。
WEAKENED = re.compile(
    r"(必要[はが]ない|てもよい|てよい|不要|任意|望ましい|努める|場合がある)(とする|ものとする)?(?=[。、|)]|が|だ|$)|できれば|なるべく"
)
Q2 = r"Q2(以上|/Q3|とQ3)"
CODE_CHANGE = r"コードの(動作|構造)[^。]*変え"
ABSENT = r"(なければ|ない場合)"


@dataclass(frozen=True)
class Rule:
    """1つの文書に求める、条件と義務のそろった文。"""
    ac: str
    name: str
    document: str
    patterns: tuple
    section: str | None = None
    span: int = 1  # 条件と義務を続く何文までに求めるか
    whole: bool = False  # 入れ子を含む箇条の全体で見る
    permission: bool = False  # 許可を述べる文。弱める語を認める
    rejected: tuple = ()  # 語はあるが義務にならない文。判定が受け入れてはならない


def matches(rule, fragment):
    value = normalize(fragment)
    if not rule.permission and WEAKENED.search(value):
        return False
    return all(re.search(pattern, value) for pattern in rule.patterns)


def rule_matches(rule, text):
    """規則を満たす箇所を、文の範囲の組の列で返す。"""
    start, end = 0, len(text)
    if rule.section is not None:
        bounds = section_range(text, rule.section)
        if bounds is None:
            return []
        start, end = bounds
    found = []
    for block in blocks(text):
        if not start <= block.start < end:
            continue
        if rule.whole:
            candidates = [((block.start, block.whole_end),)]
        else:
            spans = sentences(text, block)
            candidates = [tuple(spans[i:i + rule.span]) for i in range(max(1, len(spans) - rule.span + 1))]
        found += [spans for spans in candidates if matches(rule, "".join(text[a:b] for a, b in spans))]
    return found


def remove_spans(text, spans):
    for start, end in sorted(set(spans), reverse=True):
        text = text[:start] + "\n" + text[end:]
    return text


def unmet_rules(plugins, rules):
    """plugins/ の配置を読み、満たされない規則を返す。"""
    return [
        rule for rule in rules
        if not rule_matches(rule, skill_path(plugins, rule.document).read_text(encoding="utf-8"))
    ]


def canonical(name, section, *patterns, **options):
    """AC-01 の、正本の節に求める文。"""
    return Rule("AC-01", name, CANONICAL, patterns, section=section, **options)


CANONICAL_RULES = (
    # 純粋核と外殻の分離、選び方
    canonical("純粋核の定義", "純粋核と外殻", r"純粋核は、?値を受け取.*値を返す", "ファイル", "環境", "時刻", "乱数", "通信",
              "プロセス", "画面", r"直接扱わない", whole=True),
    canonical("外殻の定義", "純粋核と外殻", r"外殻は.*扱う部分", "薄く保つ", whole=True),
    canonical("純粋核は外殻に依存しない", "純粋核と外殻", r"純粋核は外殻に依存しない"),
    canonical("純粋核を入出力の有無で選ぶ", "純粋核と外殻", "純粋核", r"名前から?.*(推測せず|選ばず|決めず)",
              r"(入出力|I/O)の有無をコードで確かめ", rejected=("純粋核かどうかは、名前から決める。",)),
    # 劣化の兆候
    canonical("兆候: 主題のない集まり", "劣化の兆候", "凝集度", "utils", "責務"),
    canonical("兆候: 読込みと判定の混在", "劣化の兆候", "凝集度", "読込み", "判定", "書込み", "分ける"),
    canonical("兆候: 外部の状態の直接参照", "劣化の兆候", "結合度", "純粋核", "環境変数", "時刻", "グローバル", "値として渡す"),
    canonical("兆候: フラグ引数", "劣化の兆候", "結合度", "フラグ引数", "関数を分ける"),
    canonical("兆候: 大きな設定の丸渡し", "劣化の兆候", "結合度", "(設定|文脈)", "丸ごと渡す", "必要な値だけ"),
    canonical("兆候: 重い unit の試験", "劣化の兆候", "unit", "3個以上のモック", "一時ディレクトリ", "分離を見直す"),
    # 試験の層
    canonical("層を外部への依存で決める", "試験の層", "層は", "外部への依存で決める"),
    canonical("最も下の層の回帰試験", "試験の層", "不具合の回帰試験は", "再現できる最も下の層に置く"),
    # リスク帯ごとの証拠
    canonical("適用外の理由", "リスク帯ごとの証拠", "対象が変更にない", "理由を付けて適用外とする"),
    canonical("依存の違反は0件", "依存の向きと循環", "違反は0件を求める"),
    canonical("変更が加えた違反の重大度", "依存の向きと循環", Q2, "変更が加えた", "違反", "循環", "major以上の所見とする",
              rejected=("Q2以上で、変更が加えた違反か循環が残れば、minor以上の所見とする。",)),
    canonical("変更の前からある違反", "依存の向きと循環", "変更の前から", "所見として記録する", "それだけではmajorとしない"),
    canonical("循環を取り除く", "依存の向きと循環", "循環は", "例外", "前に取り除けるかを調べる"),
    canonical("分岐の対象", "分岐の計測と説明", "純粋核の変更した行", "分岐を対象とする"),
    canonical("85%は目安", "分岐の計測と説明", r"85%を目安とする", r"下回っただけでは不足と(せず|しない)",
              rejected=("85%を下回ったら不足とする。",)),
    canonical("外殻に数値の目安を課さない", "分岐の計測と説明", "外殻には", "数値の(目安|目標)を(設けない|課さない)"),
    canonical("通っていない分岐の説明", "分岐の計測と説明", "通っていない分岐は1つずつ", "どれに当たるか", "根拠を示す"),
    canonical("分類: 意図した防御", "分岐の計測と説明", "意図した防御", "理由を示す", whole=True),
    canonical("分類: ほかの層の試験", "分岐の計測と説明", "ほかの層の試験", "条件を示す", whole=True),
    canonical("分類: 仕様の漏れ", "分岐の計測と説明", "仕様の漏れ", "要求の確認へ戻す", whole=True),
    canonical("分類: 不要なコード", "分岐の計測と説明", "不要なコード", "取り除く", whole=True),
    canonical("説明の不足", "分岐の計測と説明", "どれにも当たらない", "事実と合わない説明", "不足とする"),
    # 目安の値
    canonical("目安: 複雑度", "警告の目安", "複雑度", "10を超えたら警告", "15を超えたら原則.*分割"),
    canonical("目安: 引数", "警告の目安", "引数", r"5個"),
    canonical("目安: 結合度", "警告の目安", "結合度", r"\|30\|"),
    canonical("目安: unit の時間", "警告の目安", "unit", r"(?<![\d.])5秒", r"(?<![\d.])0\.5秒"),
    canonical("目安の超過の扱い", "警告の目安", "超えただけでは不合格にしない"),
    canonical("目安の超過の記録", "警告の目安", "超えたまま残る", "理由を記録する"),
    # 道具がない場合
    canonical("代えるのは既存のプロジェクトだけ", "道具がない場合", "既存のプロジェクトに限り"),
    canonical("新しいプロジェクトは代えない", "道具がない場合", "新しく始めるプロジェクト", "代えず", "unitの遮断", "検査の道具",
              "はじめから備える"),
    canonical("代わりの確認もない場合", "道具がない場合", "代わりの確認もなければ", Q2, "必須の証拠の不足とする"),
    # TECH の書き方
    canonical("TECH の書き方", "構造メモ", "TECH", "主体", "ACTOR", r"\[CONSTRAINT\]", "依存の禁止", "書く"),
    canonical("TECH は必須でない", "構造メモ", "TECHを作ることは必須(では|に)(ない|しない)"),
    # 検査の結果と verify
    canonical("違反と異常の区別", "検査の結果の読み方", "違反", "異常", "区別する"),
    canonical("異常を通過としない", "検査の結果の読み方", "異常で終わった検査", "通過と扱わない",
              rejected=("異常で終わった検査は、違反が出ていなければ通過と扱う。",)),
    canonical("途中の verify", "検査の結果の読み方", "実装の途中", "--dry-run", "--command", "使ってよい", permission=True),
    canonical("完了の根拠の verify", "検査の結果の読み方", "完了の根拠は", "どちらも付けない通常のverifyとする",
              rejected=("完了の根拠は、verify --commandとする。",)),
)

# 3つの代わりの確認は、AC-01 と AC-12 の両方が求める。
SUBSTITUTE_RULES = (
    Rule("AC-12", "層のコマンドの代わり", CANONICAL,
         (r"^\|層のコマンド\|", "既存のコマンドで", "試験を実行", "どの層に当たるかを記録する"), "道具がない場合"),
    Rule("AC-12", "依存の検査の代わり", CANONICAL,
         (r"^\|依存の向きと循環の検査\|", "変更した範囲の依存を直接読んで確かめる"), "道具がない場合"),
    Rule("AC-12", "分岐の計測の代わり", CANONICAL,
         (r"^\|分岐の計測\|", "純粋核の変更した行の分岐", "試験の対応表", "対応する試験のない分岐", "説明する"), "道具がない場合"),
    Rule("AC-12", "代えない道具", CANONICAL,
         (r"^\|unitの遮断", "複雑度", "引数", "結合度", "代えない", "ないことだけを記録する"), "道具がない場合"),
    Rule("AC-12", "代わりの確認に残す内容", CANONICAL,
         ("代わりの確認は", "方法", "範囲", "結果", "残す"), "道具がない場合"),
)

NAME_RULES = tuple(
    Rule("AC-02", "正本をスキルとファイルの名前で示す", document,
         ("正本は", "bitz-quality", "quality-planスキル", "references/structure-and-tests.md"),
         rejected=("正本は、quality-planスキルである。",))
    for document in (SDD_PLANNING, SDD_EXECUTION)
) + tuple(
    Rule("AC-02", "値と層を正本で確かめる", document, ("目安の値", "リスク帯ごと", "層", "正本で確かめ"))
    for document in (SDD_PLANNING, SDD_EXECUTION)
)

SKILL_RULES = (
    Rule("AC-03", "TASK の本文に構造メモを書く", SDD_PLAN,
         (CODE_CHANGE, "TASKの本文", "モジュールの責務", "純粋核と外殻の境界", "規範文ごとの試験の層", "書く"),
         rejected=(
             "コードの動作か構造を変えるTASKの本文には、変えるモジュールの責務、純粋核と外殻の境界、規範文ごとの試験の層を書かなくてもよい。",
             "コードの動作か構造を変えるTASKの本文には、変えるモジュールの責務と純粋核と外殻の境界を書く。",
         )),
    Rule("AC-03", "構造メモの条件と置き場", SDD_PLANNING, (CODE_CHANGE, "TASKの本文", "3点を書く"), "構造メモ"),
    Rule("AC-03", "構造メモの責務", SDD_PLANNING, ("責務を1文で書く",), "構造メモ"),
    Rule("AC-03", "構造メモの境界", SDD_PLANNING, ("純粋核", "外殻を分ける", "入出力", "書く"), "構造メモ", whole=True),
    Rule("AC-03", "構造メモの層", SDD_PLANNING,
         ("規範文ごとに", "unit", "integration", "e2e", "arch", "どれで確かめるかを書く"), "構造メモ"),
    Rule("AC-04", "欠けた項目を書いてから書き込む", SDD_IMPLEMENT,
         (CODE_CHANGE, "構造メモの3点を確かめる", "欠けている項目は", "作業計画に書いてから書込みへ進む"), "書込みまでの必須条件", span=2,
         rejected=(
             "コードの動作か構造を変えるなら、構造メモの3点を確かめる。欠けている項目は、書込みの後に作業計画へ書く。",
         )),
    Rule("AC-04", "書込みの前に3点を確かめる", SDD_EXECUTION,
         ("書込みの前に", "構造メモの3点", "責務", "純粋核と外殻の境界", "規範文ごとの試験の層", "確かめる"), "構造と試験の層"),
    Rule("AC-05", "構造メモに従って配置する", SDD_IMPLEMENT,
         ("構造メモの境界と層に従", "コードと試験", "配置する"), "実装・検証・人手レビュー",
         rejected=("コードと試験は、近い場所に配置する。", "構造メモの境界と層に従ってコードと試験を配置することが望ましい。")),
    Rule("AC-05", "判定と入出力を分けて置く", SDD_EXECUTION,
         ("判定や計算は", "純粋核に置", "入出力は外殻に置く"), "構造と試験の層", span=2),
    Rule("AC-06", "回帰試験を最も下の層に加える", SDD_IMPLEMENT,
         ("自動の試験で再現できる不具合", "検出する試験が.*" + ABSENT, "最も下の層", "回帰試験を(加え|追加す)る"),
         rejected=(
             "自動の試験で再現できる不具合を直し、それを検出する試験がまだなければ、e2eの層に回帰試験を加える。",
             "不具合を直したら、最も下の層に回帰試験を加える。",
         )),
    Rule("AC-07", "3つの証拠を引渡しに含める", SDD_IMPLEMENT,
         (Q2, CODE_CHANGE, "依存の向きと循環の確認", "分岐の計測", "通っていない分岐の説明", r"それぞれ(収集|取得)済みか不足の証拠", "(含める|残す)"),
         "次工程へ渡す",
         rejected=(
             "Q2以上でコードの動作か構造を変えたら、依存の向きと循環の確認、分岐の計測、通っていない分岐の説明をまとめて、済んだと書いて残す。",
             "Q2以上でコードの動作か構造を変えたら、依存の向きと循環の確認と分岐の計測を、それぞれ取得済みか不足の証拠として残す。",
         )),
    Rule("AC-07", "引渡しの前に3つを作る", SDD_EXECUTION,
         (Q2, "引渡しの前に", r"それぞれを?(収集|取得)済みか不足の証拠として残す", "依存の向きと循環の確認の結果",
          "純粋核の変更した行にある分岐の計測", "通っていない分岐ごとの説明", "意図した防御", "ほかの層の試験", "仕様の漏れ", "不要なコード"),
         "構造と試験の層", whole=True),
    Rule("AC-07", "道具がなければ代わりの確認を残す", SDD_EXECUTION,
         ("既存のプロジェクト", "層のコマンド", "検査の道具.*" + ABSENT, "正本に定めた代わりの確認を行", "道具がないこと", "残す"),
         "構造と試験の層"),
    Rule("AC-08", "帯ごとの表に従って分ける", QUALITY_PLAN,
         (CODE_CHANGE, "構造と試験の層の基準を読み", "帯ごとの表に従", "層の試験", "依存の向きと循環", "分岐の計測と説明",
          "必須.*推奨.*適用外", "理由を付ける"),
         rejected=(
             "コードの動作か構造を変える変更では、構造と試験の層の基準を読み、帯ごとの表に従って、"
             "層の試験、依存の向きと循環、分岐の計測と説明を必須・推奨・適用外へ分ける。",
         )),
    Rule("AC-09", "兆候、層、依存を所見にする", QUALITY_REVIEW,
         (CODE_CHANGE, "構造と試験の層の基準を読み", "凝集度と結合度の劣化の兆候", "層の逸脱", "依存の向きと循環", "確かめ",
          "所見(にする|とする|として示す)"),
         rejected=(
             "コードの動作か構造を変える変更では、構造と試験の層の基準を読み、凝集度と結合度の劣化の兆候、層の逸脱、依存の向きと循環を確かめる。",
         )),
    Rule("AC-10", "変更が加えた違反を major 以上にする", QUALITY_REVIEW,
         (Q2, "変更が加えた", "依存の向きの違反", "循環", "残(れば|る場合)", "major以上の所見とする"),
         rejected=(
             "Q2以上で、変更が加えた依存の向きの違反か循環が残れば、minorの所見とする。",
             "Q2以上で、依存の向きの違反か循環が残れば、major以上の所見とする。",
         )),
    Rule("AC-11", "欠けた証拠を必須の不足にする", QUALITY_REVIEW,
         (Q2, "必須とする層の試験", "依存の(確認|向きと循環)", "分岐の計測", "通っていない分岐の説明", "(どれか|いずれか)",
          "代わりの確認を含めて", "欠けて", "必須(の)?証拠の不足として記録する"),
         rejected=(
             "Q2以上で、基準が必須とする層の試験、依存の確認、分岐の計測、通っていない分岐の説明のすべてが、"
             "代わりの確認を含めて欠けていれば、必須証拠の不足として記録する。",
             "Q2以上で、基準が必須とする層の試験、依存の確認、分岐の計測、通っていない分岐の説明のどれかが、"
             "代わりの確認を含めて欠けていれば、条件付きとして記録する。",
         )),
    Rule("AC-12", "計画に道具の不在と代わりの確認を書く", QUALITY_PLAN,
         ("既存のプロジェクト", "層のコマンド", "検査の道具.*" + ABSENT, "ないこと", "代わりの確認", "計画に書く"),
         rejected=("既存のプロジェクトに層のコマンドや検査の道具がなければ、代わりの確認の予定を計画に書く。",)),
    Rule("AC-12", "TASK の計画に道具の不在と代わりの確認を書く", SDD_PLANNING,
         ("既存のプロジェクト", "層のコマンド", "検査の道具.*" + ABSENT, "ないこと", "正本に定めた代わりの確認", "書く"), "構造メモ"),
    Rule("AC-12", "レビューに道具の不在と代わりの確認を記録する", QUALITY_REVIEW,
         ("既存のプロジェクト", "層のコマンド", "検査の道具.*" + ABSENT, "ないこと", "代わりの確認", "記録する"),
         rejected=("既存のプロジェクトに道具がなければ、代わりの確認を記録する。",)),
    *(Rule("AC-13", "代わりの確認と異常を通過と扱わない", document,
           ("代わりの確認", "異常で終わった検査", "道具による検査の通過と扱わ(ない|ず)"),
           rejected=("代わりの確認や、異常で終わった検査を、道具による検査の通過と扱う。",))
      for document in (SDD_PLANNING, SDD_EXECUTION, QUALITY_PLAN, QUALITY_REVIEW)),
    Rule("AC-13", "正本: 代わりの確認を通過と書かない", CANONICAL,
         ("代わりの確認は", "道具による検査の通過とは(書か|扱わ)ない"), "道具がない場合", span=2),
    Rule("AC-13", "正本: 異常を通過と扱わない", CANONICAL, ("異常で終わった検査", "通過と扱わない"), "検査の結果の読み方"),
    *(Rule("AC-14", "正本を読めないことを引渡しに残す", document,
           ("理由を問わず", "正本を読めな", "正本を読んでいないことを.*引渡しに残す"),
           rejected=(
               "正本を読めなければ、この要約で進める。",
               "正本が見つからない場合だけ、正本を読んでいないことを引渡しに残す。",
           ))
      for document in (SDD_PLANNING, SDD_EXECUTION)),
    Rule("AC-14", "今の停止の条件を変えない（参照）", SDD_EXECUTION,
         ("Q2/Q3", "品質計画と独立レビューを用意できなければ開始しない", "変わらない"), "構造と試験の層"),
    Rule("AC-14", "今の停止の条件を変えない（本文）", SDD_IMPLEMENT,
         ("Q2/Q3", "品質計画の必須証拠と独立レビューを用意する", "用意できなければ開始しない"), "書込みまでの必須条件", span=2),
    *(Rule("AC-16", "試験の実行をコードを読むことで代えない", document,
           ("試験の実行を、?コードを読むことで代えない",),
           rejected=("試験の実行を、コードを読むことで代える。",))
      for document in (SDD_PLANNING, SDD_EXECUTION, QUALITY_PLAN, QUALITY_REVIEW, CANONICAL)),
    Rule("AC-17", "説明を事実に照らす", QUALITY_REVIEW,
         ("通っていない分岐の説明は", "コードと試験に照らして確かめる")),
    Rule("AC-17", "示さない説明と合わない説明を不足にする", QUALITY_REVIEW,
         ("4つの分類", "示さない", "事実と合わない説明", r"必須(の)?証拠のbranch-explanationの不足として記録する"),
         rejected=("基準の4つの分類のどれも示さない説明は、branch-explanationの不足とする。",)),
)

ALL_RULES = CANONICAL_RULES + SUBSTITUTE_RULES + NAME_RULES + SKILL_RULES


# ---- 正本の表（AC-01） ----

LAYER_TERMS = {
    "unit": ("純粋核", "メモリ内", "実ファイル.*通信"),
    "integration": ("結合", "一時ディレクトリ", "外部のネットワーク"),
    "e2e": ("実プロセス", "成果物", "本番"),
    "arch": ("依存の向き.*循環.*静的", "ソースコード", "通信"),
    "conformance": ("仕様への適合", "公開の境界", "非公開"),
}
# 帯ごとに、列の値が始まる語。提案44 §5.4 と ADR-108 の Decision 4・5 による。
BAND_VALUES = {
    "Q0": {"unit": "影響", "integration": "不要", "e2e": "不要", "依存": "不要", "分岐": "不要"},
    "Q1": {"unit": "必須", "integration": "入出力か境界を変えるなら必須", "e2e": "任意", "依存": "推奨", "分岐": "推奨"},
    "Q2": {"unit": "必須", "integration": "必須", "e2e": ".*推奨", "依存": "必須", "分岐": "必須"},
    "Q3": {"unit": "必須", "integration": "必須.*負例.*異常", "e2e": "必須", "依存": "必須", "分岐": "必須"},
}


def section_tables(text, name):
    bounds = section_range(text, name)
    return tables(text[slice(*bounds)]) if bounds else []


def layer_table_problems(text):
    """層の表に、5つの層の定義があるかを調べる。"""
    found = section_tables(text, "試験の層")
    if not found:
        return ["層の表がない"]
    rows = {re.sub(r"\(.*\)", "", row[0]): row for row in found[0].rows}
    problems = [f"層 {layer} の行がない" for layer in LAYERS if layer not in rows]
    problems += [f"表にない層がある: {name}" for name in rows if name not in LAYERS]
    for layer, terms in LAYER_TERMS.items():
        row = rows.get(layer, ())
        if row and len(row) != 4:
            problems.append(f"層 {layer} の列の数が4でない")
        elif row:
            problems += [f"層 {layer} の定義に {term} がない" for term, cell in zip(terms, row[1:]) if not re.search(term, cell)]
    for layer, note in (("arch", "補助"), ("conformance", "任意")):
        if not any(row[0].startswith(layer) and note in row[0] for row in rows.values()):
            problems.append(f"層 {layer} が{note}の層と示されていない")
    return problems


def band_table_problems(text):
    """帯の表に Q0〜Q3 の4行があり、列の値が基準のとおりかを調べる。"""
    found = [table for table in section_tables(text, "リスク帯ごとの証拠") if table.header[0] == "帯"]
    if len(found) != 1:
        return ["帯の表が1つでない"]
    table = found[0]
    columns = {}
    for key in BAND_VALUES["Q0"]:
        hits = [index for index, name in enumerate(table.header) if key in name]
        if len(hits) != 1:
            return [f"帯の表に {key} の列が1つでない"]
        columns[key] = hits[0]
    problems = []
    if [row[0] for row in table.rows] != list(BAND_VALUES):
        problems.append(f"帯の行が Q0〜Q3 の4行でない: {[row[0] for row in table.rows]}")
    for row in table.rows:
        if len(row) != len(table.header):
            problems.append(f"帯 {row[0]} の列の数が見出しと違う")
            continue
        for key, value in BAND_VALUES.get(row[0], {}).items():
            if not re.match(value, row[columns[key]]):
                problems.append(f"帯 {row[0]} の {key} が {value} でない: {row[columns[key]]}")
    return problems


def evidence_id_problems(text):
    found = section_tables(text, "証拠のID")
    ids = [row[-1] for row in found[0].rows] if found else []
    return [] if sorted(ids) == sorted(EVIDENCE_IDS) else [f"証拠のIDが違う: {ids}"]


def canonical_table_problems(text):
    return layer_table_problems(text) + band_table_problems(text) + evidence_id_problems(text)


# ---- 正本の値と表の写し（AC-02） ----

def number(value):
    """目安の値としての数。版、ID、ほかの単位の数え（回、日など）に当たるものを除く。"""
    return rf"(?<![\d.\-]){value}(?![\d.%]|回|日|月|年|時|分|秒|行|件|章|節|版)"


VALUE_PATTERNS = {
    "分岐カバレッジの85%": r"(?<![\d.])85(%|パーセント)|(分岐|カバレッジ).{0,20}(?<!\d)0\.85(?!\d)",
    "複雑度の10": rf"(複雑度|complexity).*{number(10)}|{number(10)}.{{0,12}}(複雑度|complexity)",
    "複雑度の15": rf"(複雑度|complexity).*{number(15)}|{number(15)}.{{0,12}}(複雑度|complexity)",
    "引数の5個": rf"引数(?!不正|の誤り|列).{{0,12}}?{number(5)}|(?<![\d.])5(個|つ).{{0,8}}引数",
    "結合度の30": rf"結合度.*{number(30)}|{number(30)}.{{0,12}}結合度",
    "unit の5秒": r"(unit|試験|テスト|全体|合計).{0,20}(?<![\d.])5秒|(?<![\d.])5秒.{0,12}(unit|試験|テスト)",
    "unit の0.5秒": r"(unit|試験|テスト|全体|合計|1件|1つ).{0,20}((?<![\d.])0\.5秒|(?<!\d)500(ミリ秒|ms))",
}
BAND = r"Q[0-3]"
LAYER_NAME = r"(?<![a-z])(unit|integration|e2e|arch|conformance)(?![a-z])"
STRENGTH = r"必須|推奨|任意|不要|適用外"


def pieces(text):
    """目安の値を探す単位（見出し、文、箇条の行、表の行）に分ける。コードフェンスの中も含める。"""
    result, current = [], ""
    for line in text.splitlines():
        if not line.strip() or HEADING.match(line) or LIST_ITEM.match(line) or line.lstrip().startswith("|"):
            result.append(current)
            current = ""
        if TABLE_RULE.match(line):
            continue
        current += line
        if HEADING.match(line):
            result.append(current)
            current = ""
    result.append(current)
    return [value for chunk in result for value in normalize(chunk).split("。") if value]


def criteria_copies(text):
    """正本の目安の値と、リスク帯ごとの層の表の写しを返す。"""
    found = []
    units = pieces(text)
    # 項目の名前と値が、見出しと本文や、表の見出しと行に分かれる場合も見つける。
    windows = units[-1:] + [" ".join(pair) for pair in zip(units, units[1:])]
    windows += [" ".join((*table.header, *row)) for table in tables(text) for row in table.rows]
    for name, pattern in VALUE_PATTERNS.items():
        hit = next((value for value in windows if re.search(pattern, value)), None)
        if hit:
            found.append(f"{name}: {hit}")
    for table in tables(text):
        cells = [cell for row in (table.header, *table.rows) for cell in row]
        content = " ".join(cells)
        about_layers = re.search(LAYER_NAME, content) or (
            re.search(r"依存の向き|循環|分岐|結合試験|単体試験", content) and re.search(STRENGTH, content))
        if any(re.match(BAND, cell) for cell in cells) and about_layers:
            found.append(f"帯ごとの層の表: {content[:80]}")
    for value in units:
        if "|" not in value and all(re.search(pattern, value) for pattern in (BAND, LAYER_NAME, STRENGTH)):
            found.append(f"帯ごとの層の記述: {value}")
    return found


def directory_criteria_copies(plugins, skill):
    """スキルの全 .md を調べる。"""
    directory = plugins / SKILLS[skill] / "skills" / skill
    files = sorted(directory.rglob("*.md"))
    return [f"{path.relative_to(directory)}: {hit}" for path in files
            for hit in criteria_copies(path.read_text(encoding="utf-8"))]


# ---- リンク（AC-15） ----

MARKDOWN_LINK = re.compile(r"\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
URI_SCHEME = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*:")


def link_targets(text):
    return [target for target in MARKDOWN_LINK.findall(text) if not URI_SCHEME.match(target)]


def anchors(text):
    """GitHub と同じ規則で、見出しのアンカーを作る。"""
    counts, result = {}, set()
    for _start, _depth, title in headings(text):
        slug = re.sub(r"[^\w\- ]", "", INLINE_LINK.sub(r"\1", title).lower()).replace(" ", "-")
        count = counts.get(slug, 0)
        counts[slug] = count + 1
        result.add(f"{slug}-{count}" if count else slug)
    return result


def link_failures(directories, anchor_skills=CHANGED_SKILLS):
    """{スキル: (スキルのディレクトリ, リンクが出てはならない境界)} の全リンクを調べる。"""
    failures = []
    for skill, (directory, boundary) in directories.items():
        for path in sorted(directory.rglob("*.md")):
            for link in link_targets(path.read_text(encoding="utf-8")):
                where = f"{skill}/{path.relative_to(directory).as_posix()} のリンク {link}"
                relative, _, anchor = link.partition("#")
                if relative.startswith("/"):
                    failures.append(f"{where}: 絶対パス")
                    continue
                target = Path(os.path.normpath(path.parent / unquote(relative))) if relative else path
                if not target.is_relative_to(boundary):
                    failures.append(f"{where}: 配置の境界の外を指す")
                elif not target.is_file():
                    failures.append(f"{where}: 実在するファイルを指さない")
                elif anchor and skill in anchor_skills and unquote(anchor) not in anchors(target.read_text(encoding="utf-8")):
                    failures.append(f"{where}: 見出しがない")
    return failures


def layout_link_failures(plugins, workspace):
    """plugins/ の配置と、7つのスキルを並べた配置の両方で、リンクを調べる。

    別のプラグインは片方だけを導入できるので、plugins/ の配置では、リンクがプラグインの外へ出ないことも求める。
    """
    flat = flatten(plugins, workspace)
    return {
        "plugins": link_failures({
            skill: (plugins / plugin / "skills" / skill, plugins / plugin) for skill, plugin in SKILLS.items()}),
        "flat": link_failures({skill: (flat / "skills" / skill, flat) for skill in SKILLS}),
    }


# ---- 品質の記録 ----

def load_quality():
    """記録の形式の検査を読み込む。リポジトリに __pycache__ を作らない。"""
    spec = importlib.util.spec_from_file_location(
        "structure_quality_format", PLUGINS / "bitz-quality/scripts/validate_quality.py")
    module = importlib.util.module_from_spec(spec)
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


quality = load_quality()
SUBJECT = "a" * 40


def quality_example(name):
    return json.loads((PLUGINS / "bitz-quality/examples" / name).read_text(encoding="utf-8"))


def core_result(operation):
    raw = {"operation": operation, "status": "passed", "revision": {"commit": SUBJECT, "dirty": False}, "diagnostics": []}
    if operation == "context":
        raw.update(resolution={"complete": True}, contextDigest="b" * 64)
    return {
        "operation": operation, "status": "passed", "exitCode": 0, "source": "合成の入力。実際のCoreの結果ではない",
        "sha256": hashlib.sha256(json.dumps(raw).encode()).hexdigest(), "subjectCommit": SUBJECT,
        "role": "current_gate", "roleReason": "記録の形式の試験", "argv": ["bitz", operation], "cwd": "synthetic",
        "rawResult": raw, "stderr": "",
    }


def collected(evidence_id):
    return {"evidenceId": evidence_id, "source": "合成の入力", "subjectCommit": SUBJECT,
            "sha256": hashlib.sha256(evidence_id.encode()).hexdigest()}


def q2_review(structure_ids, missing=(), checks=("合成の記録を直接確認した",)):
    """Q2 の検分の合成の記録を作る。missing に挙げた証拠だけを不足とする。"""
    required = ["quality-plan", "unit-tests", "integration-tests", *structure_ids]
    value = quality_example("missing-evidence-review.json")
    value.update(
        subjectCommit=SUBJECT, riskBand="Q2", qualityPlanPresent=True,
        riskAssessment={"minimumBand": "Q2", "rationale": "複数のモジュールを変える合成の例"},
        requiredEvidenceIds=required,
        collectedEvidence=[collected(name) for name in required if name not in missing],
        missingEvidenceIds=list(missing),
        coreResults=[core_result("context"), core_result("check")],
        notRerun=[{"check": "不足した証拠の確認", "reason": "引渡しにない", "evidenceIds": list(missing),
                   "evidenceAvailable": False}] if missing else [],
        decision="unknown" if missing else "ready",
    )
    value["independence"].update(independent=True, freshContext=True, directChecks=list(checks))
    return value


class RuleTestCase(unittest.TestCase):
    def assert_rules(self, ac, rules=ALL_RULES):
        selected = [rule for rule in rules if rule.ac == ac]
        self.assertTrue(selected, f"{ac} の規則がない")
        unmet = unmet_rules(PLUGINS, selected)
        for rule in selected:
            with self.subTest(ac=ac, rule=rule.name, document=rule.document):
                self.assertFalse(rule in unmet, f"{rule.document} に、条件と義務のそろった文がない: {rule.patterns}")


class CanonicalTests(RuleTestCase):
    """REQ-014:AC-01"""

    @classmethod
    def setUpClass(cls):
        cls.text = skill_path(PLUGINS, CANONICAL).read_text(encoding="utf-8")

    def test_ac01_criteria_are_in_the_canonical_file(self):
        """AC-01 ADR-108 の Decision 1 の各基準の節と要点が、正本の1ファイルにある。"""
        self.assert_rules("AC-01")

    def test_ac01_layer_band_and_evidence_tables(self):
        """AC-01 層の表に5つの層の定義、帯の表に Q0〜Q3 の証拠、IDの表に証拠のIDがある。"""
        self.assertEqual([], canonical_table_problems(self.text))

    def test_ac01_table_checks_reject_weakened_tables(self):
        """AC-01 行を除くか、Q2 と Q3 の必須を弱めた写しで、表の判定が失敗する。"""
        lines = self.text.splitlines(keepends=True)
        for key in (*LAYERS, *BAND_VALUES):
            kept = [line for line in lines if not re.match(rf"\|\s*`?{key}`?\s*(（.*）)?\s*\|", line)]
            with self.subTest(removed=key):
                self.assertEqual(len(lines) - 1, len(kept))
                self.assertTrue(canonical_table_problems("".join(kept)))
        for band in ("Q2", "Q3"):
            row = next(index for index, line in enumerate(lines) if line.startswith(f"| {band} |"))
            cells = lines[row].split("|")
            for column, cell in enumerate(cells):
                if not cell.strip().startswith("必須"):
                    continue
                changed = [*lines]
                changed[row] = "|".join([*cells[:column], cell.replace("必須", "推奨"), *cells[column + 1:]])
                with self.subTest(band=band, column=column):
                    self.assertTrue(band_table_problems("".join(changed)))
        for evidence_id in sorted(EVIDENCE_IDS):
            with self.subTest(evidence_id=evidence_id):
                self.assertTrue(evidence_id_problems(self.text.replace(f"`{evidence_id}` |", "`other` |")))


class CriteriaCopyTests(RuleTestCase):
    """REQ-014:AC-02"""

    def test_ac02_sdd_skills_do_not_copy_criteria(self):
        """AC-02 sdd-plan と sdd-implement の全 .md に、目安の値と帯ごとの層の表がない。"""
        for skill in SDD_SKILLS:
            with self.subTest(skill=skill):
                self.assertEqual([], directory_criteria_copies(PLUGINS, skill))

    def test_ac02_sdd_skills_name_the_canonical_file(self):
        """AC-02 正本を、スキルとファイルの名前で示す。本文から、その参照を読む節へのリンクがある。"""
        self.assert_rules("AC-02")
        for document, link in (
            (SDD_PLAN, "references/planning.md#構造メモ"),
            (SDD_IMPLEMENT, "references/execution.md#構造と試験の層"),
        ):
            with self.subTest(document=document):
                self.assertIn(link, link_targets(skill_path(PLUGINS, document).read_text(encoding="utf-8")))

    def test_ac02_copied_criteria_are_detected(self):
        """AC-02 目安の値か帯ごとの表を書き加えた写しで、判定が違反を返す。"""
        additions = {
            "85%": "純粋核の変更した行の分岐カバレッジは85%を目安にする。",
            "85%（全角）": "分岐の網羅は８５％以上とする。",
            "複雑度10": "循環的複雑度が10を超えたら警告する。",
            "複雑度15": "複雑度は15を超えたら分割する。",
            "複雑度の表": "| 項目 | 目安 |\n|---|---|\n| 循環的複雑度 | 10 |",
            "複雑度の見出し": "### 複雑度\n\n10を超えたら警告する。",
            "複雑度の横の表": "| 複雑度 | 引数 |\n|---|---|\n| 15 | 4 |",
            "引数5個": "関数の引数は5個までにする。",
            "引数の表": "| 項目 | 目安 |\n|---|---|\n| 関数の引数 | 5 |",
            "引数5つ": "5つを超える引数は、型にまとめる。",
            "結合度30": "クラスの結合度は30で警告する。",
            "5秒": "`unit` は全体で5秒以内に終える。",
            "0.5秒": "試験は1件で0.5秒を超えたら警告する。",
            "500ミリ秒": "`unit` は1件500ミリ秒までとする。",
            "帯の表": "| 帯 | `unit` | `e2e` |\n|---|---|---|\n| Q1 | 必須 | 任意 |\n| Q2 | 必須 | 推奨 |",
            "層を行に置く表": "| 層 | Q1 | Q2 |\n|---|---|---|\n| `integration` | 推奨 | 必須 |",
            "依存と分岐の表": "| 帯 | 依存の向き | 分岐 |\n|---|---|---|\n| Q2以上 | 必須 | 必須 |",
            "端の線のない表": "帯 | unit\n--- | ---\nQ2 | 必須",
            "帯の箇条": "- Q2: `unit` と `integration` は必須",
        }
        with tempfile.TemporaryDirectory(prefix="bitz-structure-") as directory:
            plugins = copy_plugins(Path(directory))
            for skill in SDD_SKILLS:
                base = plugins / SKILLS[skill] / "skills" / skill
                # 書き加える先に、参照の下のファイルと、新しい examples のファイルも含める。
                targets = [base / "SKILL.md", next((base / "references").glob("*.md")), base / "examples/added.md"]
                for name, addition in additions.items():
                    for path in targets:
                        original = path.read_text(encoding="utf-8") if path.exists() else None
                        path.parent.mkdir(exist_ok=True)
                        path.write_text(f"{original or '# 例'}\n\n{addition}\n", encoding="utf-8")
                        with self.subTest(skill=skill, value=name, path=path.name):
                            self.assertTrue(directory_criteria_copies(plugins, skill))
                        if original is None:
                            path.unlink()
                        else:
                            path.write_text(original, encoding="utf-8")
                self.assertEqual([], directory_criteria_copies(plugins, skill))

    def test_ac02_unrelated_numbers_are_accepted(self):
        """AC-02 目安の値でない数と、帯だけの表を、違反としない。"""
        for text in (
            "同じ失敗が3回続くか、失敗した実行が合計10回に達するまで再試行する。",
            "引数不正は4で、結果のJSONがない場合がある。補助操作の成功は終了5とする。",
            "複合は0.15.0以降、単一は0.10.0以降を使う。REQ-001:AC-10とAC-15を確かめる。",
            "複雑度の目安は正本で確かめる。失敗した実行が合計10回に達したら止まる。",
            "タイムアウトは5秒とする。30日より古い記録は使わない。",
            "| 帯 | フロー |\n|---|---|\n| Q1 | 簡易 |\n| Q2 | 完全 |",
            "| 項目 | 記録 |\n|---|---|\n| risk | band Q0〜Q3 |",
            "Q2／Q3は品質計画と独立レビューが必須。",
            "規範文ごとに、`unit`、`integration`、`e2e`、`arch` のどれで確かめるかを書く。",
        ):
            with self.subTest(text=text):
                self.assertEqual([], criteria_copies(text))

    def test_ac02_detector_finds_values_in_the_canonical_file(self):
        """AC-02 同じ判定を正本に使うと、すべての値と帯の表を見つける。"""
        found = criteria_copies(skill_path(PLUGINS, CANONICAL).read_text(encoding="utf-8"))
        for name in (*VALUE_PATTERNS, "帯ごとの層の表"):
            with self.subTest(name=name):
                self.assertTrue(any(hit.startswith(name) for hit in found), found)


class SkillRuleTests(RuleTestCase):
    """REQ-014:AC-03〜AC-14、AC-16、AC-17。条件と義務のそろった文が、担当するスキルにある。"""

    def test_ac03_plan_writes_structure_memo_in_task(self):
        """AC-03 コードを変える TASK の本文に構造メモの3点を書く。"""
        self.assert_rules("AC-03")

    def test_ac03_task_example_has_structure_memo(self):
        """AC-03 TASK の例の本文に、構造メモの3点がある。"""
        text = skill_path(PLUGINS, "sdd-plan/examples/TASK-001.md").read_text(encoding="utf-8")
        items = [normalize(text[block.start:block.whole_end]) for block in blocks(text)]
        for patterns in (("責務:",), ("境界:", "純粋核", "外殻"), ("試験の層:", r"REQ-\d+:AC-\d+", LAYER_NAME)):
            with self.subTest(patterns=patterns):
                self.assertTrue(any(all(re.search(pattern, item) for pattern in patterns) for item in items))

    def test_ac04_implement_fills_missing_memo_before_writing(self):
        """AC-04 欠けた項目を作業計画に書いてから書込みへ進む。"""
        self.assert_rules("AC-04")

    def test_ac05_implement_follows_memo(self):
        """AC-05 構造メモの境界と層に従って配置する。"""
        self.assert_rules("AC-05")

    def test_ac06_regression_test_in_the_lowest_layer(self):
        """AC-06 再現できる最も下の層に回帰試験を加える。"""
        self.assert_rules("AC-06")

    def test_ac07_handoff_has_structure_evidence(self):
        """AC-07 Q2以上で、3つの証拠（道具がなければ代わりの確認）を取得済みか不足として残す。"""
        self.assert_rules("AC-07")

    def test_ac08_quality_plan_classifies_evidence(self):
        """AC-08 帯ごとの表に従い、理由を付けて必須、推奨、適用外に分ける。"""
        self.assert_rules("AC-08")

    def test_ac09_quality_review_checks_structure(self):
        """AC-09 劣化の兆候、層の逸脱、依存の向きと循環を確かめて所見にする。"""
        self.assert_rules("AC-09")

    def test_ac10_quality_review_rates_added_violations(self):
        """AC-10 変更が加えた違反と循環を major 以上の所見とする。"""
        self.assert_rules("AC-10")

    def test_ac11_quality_review_records_missing_evidence(self):
        """AC-11 欠けたものを必須の証拠の不足として記録する。"""
        self.assert_rules("AC-11")

    def test_ac12_quality_skills_record_absent_tools(self):
        """AC-12 道具がないことと、正本に定めた代わりの確認を記録する。"""
        self.assert_rules("AC-12")

    def test_ac13_substitutes_and_errors_are_not_passes(self):
        """AC-13 代わりの確認と、異常で終わった検査を、通過と扱わない。"""
        self.assert_rules("AC-13")

    def test_ac14_unread_canonical_is_handed_over(self):
        """AC-14 正本を読んでいないことを引渡しに残す。今の停止の条件は変えない。"""
        self.assert_rules("AC-14")

    def test_ac16_reading_code_does_not_replace_tests(self):
        """AC-16 試験の実行を、コードを読むことで代えない。"""
        self.assert_rules("AC-16")

    def test_ac17_bad_explanations_are_missing_evidence(self):
        """AC-17 分類を示さないか事実と合わない説明を、必須の証拠の不足とする。"""
        self.assert_rules("AC-17")


class RuleSensitivityTests(unittest.TestCase):
    """AC-01〜AC-14、AC-16、AC-17 の判定が空振りでないことを確かめる。"""

    def test_every_rule_fails_without_its_sentences(self):
        """規則に当たる文を取り除いた写しで、その規則が満たされなくなる。続く2文で見る規則は、どちらを除いても満たされない。"""
        with tempfile.TemporaryDirectory(prefix="bitz-structure-") as directory:
            plugins = copy_plugins(Path(directory))
            for rule in ALL_RULES:
                path = skill_path(plugins, rule.document)
                original = path.read_text(encoding="utf-8")
                found = rule_matches(rule, original)
                with self.subTest(ac=rule.ac, rule=rule.name, document=rule.document):
                    # 多くの文に当たる規則は、要点を絞れていない。
                    self.assertIn(len(found), (1, 2))
                    for index in range(len(found[0])):
                        path.write_text(remove_spans(original, [spans[index] for spans in found]), encoding="utf-8")
                        self.assertEqual([rule], unmet_rules(plugins, [rule]))
                path.write_text(original, encoding="utf-8")
            self.assertEqual([], unmet_rules(plugins, ALL_RULES))

    def test_rules_reject_sentences_without_the_duty(self):
        """語はあるが、条件が欠けるか、義務が逆か弱い文を、受け入れない。"""
        for rule in ALL_RULES:
            for sentence in rule.rejected:
                with self.subTest(ac=rule.ac, rule=rule.name, sentence=sentence):
                    self.assertFalse(matches(rule, sentence))

    def test_every_behavior_criterion_has_a_rejected_sentence(self):
        covered = {rule.ac for rule in SKILL_RULES if rule.rejected}
        self.assertEqual({f"AC-{number:02}" for number in (*range(3, 15), 16, 17)}, covered)

    def test_rules_ignore_code_fences_and_weak_wording(self):
        rule = next(rule for rule in SKILL_RULES if rule.ac == "AC-16")
        sentence = "試験の実行を、コードを読むことで代えない。"
        self.assertTrue(rule_matches(rule, f"# 例\n\n{sentence}\n"))
        self.assertEqual([], rule_matches(rule, f"# 例\n\n```text\n{sentence}\n```\n"))
        self.assertEqual([], rule_matches(rule, "# 例\n\n試験の実行を、コードを読むことで代えないことが望ましい。\n"))


class LinkTests(unittest.TestCase):
    """REQ-014:AC-15"""

    def check_changed_copy(self, document, change):
        with tempfile.TemporaryDirectory(prefix="bitz-structure-") as directory:
            root = Path(directory)
            plugins = copy_plugins(root / "plugins")
            path = skill_path(plugins, document)
            original = path.read_text(encoding="utf-8")
            changed = change(original)
            self.assertNotEqual(original, changed, "写しを変えられなかった")
            path.write_text(changed, encoding="utf-8")
            return layout_link_failures(plugins, root / "flat")

    def test_ac15_links_resolve_in_both_layouts(self):
        """AC-15 全リンクが、plugins/ の配置と、7つのスキルを並べた配置の両方で解決する。"""
        with tempfile.TemporaryDirectory(prefix="bitz-structure-") as directory:
            root = Path(directory)
            for layout, failures in layout_link_failures(PLUGINS, root).items():
                with self.subTest(layout=layout):
                    self.assertEqual([], failures)
            self.assertEqual(set(SKILLS), {path.name for path in (root / "skills").iterdir()})

    def test_ac15_only_quality_skills_link_to_the_canonical_file(self):
        """AC-15 quality-plan と quality-review は正本へリンクし、sdd の2つのスキルはリンクを張らない。"""
        expected = skill_path(PLUGINS, CANONICAL)
        for document in (QUALITY_PLAN, QUALITY_REVIEW):
            path = skill_path(PLUGINS, document)
            targets = [Path(os.path.normpath(path.parent / target.split("#")[0]))
                       for target in link_targets(path.read_text(encoding="utf-8"))]
            with self.subTest(document=document):
                self.assertIn(expected, targets)
        for skill in SDD_SKILLS:
            for path in sorted((PLUGINS / "bitz-sdd/skills" / skill).rglob("*.md")):
                links = link_targets(path.read_text(encoding="utf-8"))
                with self.subTest(path=path.name):
                    self.assertEqual([], [link for link in links if "structure-and-tests" in link or "quality-plan" in link])

    def test_ac15_broken_review_link_is_detected(self):
        """AC-15 quality-review の正本へのリンクを壊した写しでは、両方の配置で失敗する。"""
        failures = self.check_changed_copy(
            QUALITY_REVIEW, lambda text: text.replace("references/structure-and-tests.md)", "references/missing.md)"))
        for layout, found in failures.items():
            with self.subTest(layout=layout):
                self.assertEqual(1, len(found), found)
                self.assertIn("missing.md", found[0])

    def test_ac15_relative_link_from_sdd_plan_is_detected(self):
        """AC-15 sdd-plan から正本への相対リンクは、どちらの配置に合わせて書いても、もう片方で失敗する。"""
        for fails_in, link in (
            ("plugins", "../quality-plan/references/structure-and-tests.md"),
            ("flat", "../../../bitz-quality/skills/quality-plan/references/structure-and-tests.md"),
        ):
            failures = self.check_changed_copy(SDD_PLAN, lambda text: f"{text}\n[正本]({link})\n")
            with self.subTest(link=link):
                self.assertTrue(any(link in found for found in failures[fails_in]), failures)

    def test_ac15_missing_anchor_is_detected(self):
        """AC-15 見出しへのアンカーが実在しない写しでは失敗する。"""
        for document, heading in ((SDD_PLANNING, "## 構造メモ"), (SDD_EXECUTION, "## 構造と試験の層")):
            failures = self.check_changed_copy(document, lambda text: text.replace(heading, "## 別の見出し"))
            for layout, found in failures.items():
                with self.subTest(document=document, layout=layout):
                    self.assertTrue(any("見出しがない" in failure for failure in found), found)


class QualityRecordTests(unittest.TestCase):
    """AC-11、AC-12 の記録を、今の品質の記録の形式で表せることを確かめる（REQ-014 の Verification）。

    形式の検査は書き漏れを検出しない。道具がないことの記載と、代わりの確認の中身は、独立の検分で確かめる。
    """

    def assert_invalid(self, kind, value, text):
        errors = quality.validate(kind, value)
        self.assertTrue(any(text in error for error in errors), errors)

    def test_ac11_missing_explanation_is_unknown_and_never_ready(self):
        """AC-11 計測を取得済み、説明を不足とした記録は unknown で有効、ready では不正になる。"""
        value = q2_review(("dependency-check", "branch-measurement", "branch-explanation"), missing=("branch-explanation",))
        self.assertIn("branch-measurement", [item["evidenceId"] for item in value["collectedEvidence"]])
        self.assertEqual("unknown", value["decision"])
        self.assertEqual([], quality.validate("review", value))
        for decision in ("ready", "ready_with_conditions"):
            with self.subTest(decision=decision):
                self.assert_invalid("review", {**value, "decision": decision}, "expected unknown")

    def test_ac11_each_missing_evidence_is_unknown(self):
        """AC-11 層の試験、依存の確認、計測、説明、代わりの確認のどれが欠けても、不足として記録できる。"""
        for ids in (("dependency-check", "branch-measurement", "branch-explanation"),
                    ("dependency-review", "branch-test-map", "branch-explanation")):
            for missing in ("unit-tests", "integration-tests", *ids):
                value = q2_review(ids, missing=(missing,))
                with self.subTest(ids=ids, missing=missing):
                    self.assertEqual([], quality.validate("review", value))
                    self.assert_invalid("review", {**value, "decision": "ready"}, "expected unknown")

    def test_ac12_substitute_evidence_is_recorded(self):
        """AC-12 道具がないことと代わりの確認を、必須かつ取得済みの証拠として記録できる。"""
        value = q2_review(
            ("dependency-review", "branch-test-map", "branch-explanation"),
            checks=("依存の検査の道具がない。変更した3つのモジュールの import を直接読み、違反と循環がないことを確かめた",
                    "分岐の計測の道具がない。純粋核の変更した行の分岐と試験の対応表を、コードと試験に照らした"))
        self.assertEqual([], quality.validate("review", value))
        self.assertEqual("ready", value["decision"])

    def test_ac11_one_id_cannot_be_collected_and_missing(self):
        """AC-11 同じ ID を取得済みと不足の両方に入れた記録は、不正になる。"""
        ids = ("dependency-check", "branch-measurement", "branch-explanation")
        value = q2_review(ids)
        self.assertEqual([], quality.validate("review", value))
        for decision in ("ready", "unknown"):
            contradictory = copy.deepcopy(value)
            contradictory.update(missingEvidenceIds=["branch-explanation"], decision=decision)
            with self.subTest(decision=decision):
                self.assert_invalid("review", contradictory, "missing evidence ids must match")

    def test_ac12_plan_replaces_absent_tools(self):
        """AC-12 計画で、道具の ID を適用外、代わりの確認の ID を必須とした記録は有効である。"""
        value = quality_example("local-change-plan.json")
        value["risk"].update(band="Q2", rationale="複数のモジュールを変える合成の例")
        value.update(flow="full", independentReviewPlanned=True)
        template = value["evidencePlan"][0]
        for evidence_id, priority, reason in (
            ("dependency-check", "not_applicable", "依存の検査の道具がない"),
            ("dependency-review", "required", "道具の代わりに、変更した範囲の依存を直接読む"),
            ("branch-measurement", "not_applicable", "分岐の計測の道具がない"),
            ("branch-test-map", "required", "計測の代わりに、分岐と試験の対応表を作る"),
            ("branch-explanation", "required", "対応する試験のない分岐を説明する"),
        ):
            value["evidencePlan"].append({**template, "evidenceId": evidence_id, "priority": priority, "reason": reason})
        self.assertEqual([], quality.validate("plan", value))
        duplicated = copy.deepcopy(value)
        duplicated["evidencePlan"].append({**template, "evidenceId": "dependency-check", "priority": "required"})
        self.assert_invalid("plan", duplicated, "duplicate planned evidence id")


class DescriptionTests(unittest.TestCase):
    def test_descriptions_match_the_pinned_copies(self):
        """4つのスキルの description が、.agents/skills/ の固定した複製と同じである（ADR-108 の Decision 8）。"""
        def description(path):
            front = path.read_text(encoding="utf-8").split("---\n", 2)[1]
            return re.findall(r"^description:[ \t]*(\S.*)$", front, re.MULTILINE)

        for skill in CHANGED_SKILLS:
            with self.subTest(skill=skill):
                current = description(skill_path(PLUGINS, f"{skill}/SKILL.md"))
                self.assertEqual(1, len(current))
                self.assertEqual(description(ROOT / ".agents/skills" / skill / "SKILL.md"), current)


if __name__ == "__main__":
    unittest.main()
