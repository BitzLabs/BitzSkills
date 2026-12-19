"""Core 1.1 の初期16件で、操作仕様 §1〜4 と入出力の対応を検査する。"""

import json
import re

CONFIG = ".spec/bitz.yaml"
# §2 の作成先、初期状態、必須節。
TEMPLATES = {
    "req": ("requirements", "draft", ("Intent", "Acceptance Criteria", "Verification")),
    "tech": ("technical", "draft", ("Context", "Contract", "Verification")),
    "adr": ("decisions", "proposed", ("Context", "Decision", "Consequences")),
    "task": ("tasks", "open", ("Objective", "Completion Criteria")),
}

# 初期集合の各行が担う最低限の条件。期待する文書と差分は入力から組み立てる。
# 操作、種別、終了コード、下見
COVERAGE = {
    "WRITE-001": ("init", None, 0, False),
    "WRITE-002": ("init", None, 2, False),
    "WRITE-003": ("init", None, 0, True),
    "WRITE-004": ("new", "req", 0, False),
    "WRITE-005": ("new", "tech", 0, False),
    "WRITE-006": ("new", "adr", 0, False),
    "WRITE-007": ("new", "task", 0, False),
    "WRITE-008": ("new", "req", 0, True),
    "WRITE-009": ("new", "task", 2, False),
    "WRITE-010": ("edit", "task", 0, False),
    "WRITE-011": ("edit", "task", 0, True),
    "WRITE-012": ("status", "req", 1, False),
    "WRITE-013": ("status", "req", 0, False),
    "WRITE-014": ("status", "task", 0, True),
    "WRITE-015": ("status", "task", 0, False),
    "WRITE-016": ("status", "task", 1, False),
}
SECTION = {"init": 1, "new": 2, "edit": 1, "status": 3}


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _text(value):
    return (isinstance(value, str) and bool(value.strip()) and "\0" not in value
            and not re.search(r"[\ud800-\udfff]", value))


def _document(text, identifier, state, headings):
    """初期集合で使う、1行1項目のフロントマターの前提を確認する。"""
    lines = text.splitlines()
    _require(lines[0] == "---" and "---" in lines[1:], "フロントマターがありません")
    end = lines.index("---", 1)
    header, body = lines[1:end], lines[end + 1:]
    for key, value in (("id", identifier), ("status", state)):
        _require([line for line in header if line.startswith(key + ":")] == [f"{key}: {value}"],
                 f"setup の {key} が対象と一致しません")
    _require([line[3:] for line in body if line.startswith("## ")] == list(headings),
             "setup の節が種別と一致しません")
    return header, body


def _check_input(op, kind, code, dry, args, setup):
    """入力の前提を検査し、対象パスと成功時の期待項目を求める。"""
    if op == "init":
        _require(set(setup) == ({CONFIG} if code else set()), "既存設定の有無が不正です")
        _require(args == (["--language", "en"] if code else []), "初期化の引数が不正です")
        return CONFIG, {"config": {"schemaVersion": "1.0", "earsAi": "1.0", "language": "ja"}}

    directory, state, headings = TEMPLATES[kind]
    identifier = kind.upper() + "-001"
    path = f".spec/{directory}/{identifier}.md"
    if op == "new":
        _require(set(setup) == {CONFIG}, "初回採番には設定だけが必要です")
        _require(len(args) >= 3 and args[:2] == [kind, "--title"]
                 and len(args[2].splitlines(keepends=True)) == 1 and not re.search(r"[\r\n]", args[2])
                 and args[3:] == (["--base", "missing"] if code else []), "作成の引数が不正です")
        return path, {
            "fields": {"id": identifier, "title": args[2], "status": state},
            "h1": f"{identifier} {args[2]}",
            "sections": [[heading, "未記入" if kind == "req" else ""] for heading in headings],
        }

    _require(set(setup) == {CONFIG, path}, "設定と対象文書だけを指定してください")
    _require(args[:1] == [identifier], "対象 ID が一致しません")
    if kind == "task" and code:
        state = "done"
    header, body = _document(setup[path], identifier, state, headings)
    if op == "edit":
        _require("changes: [src/save.py]" in header and any("#" in line for line in header)
                 and any(line.startswith("x-") for line in header), "保持を検査する入力がありません")
        additions = args[2::2]
        _require(args[1::2] == ["--add-changes"] * (1 if dry else 2)
                 and len(additions) == len(args[1::2])
                 and all(re.fullmatch(r"tests/[a-z]+\.py", value) for value in additions)
                 and (dry or additions[0] > additions[1]), "追加順を検査する引数が不正です")
        return path, {"fields": {"changes": ["src/save.py", *additions]}}

    target = "approved" if kind == "req" else ("open" if code else "done")
    _require(args == [identifier, target], "遷移先が不正です")
    if kind == "req":
        _require(any("[REQ-001:AC-01]" in line and "[MUST]" in line for line in body),
                 "承認対象に規範文がありません")
        markers = [line for line in body if line.strip() == "未記入"]
        _require((bool(markers) == bool(code))
                 and (any(line != line.strip() for line in markers) if code
                      else any("未記入" in line for line in body)), "未記入の検査条件が不正です")
    return path, {"fields": {"status": target}}


def expected_content(case) -> dict:
    """監査済みの入力から、下見の場合も本実行で期待する文書の項目を返す。"""
    op, kind, code, dry = COVERAGE[case["fixtureId"]]
    invocation = case["invocation"]
    args = invocation[1:-1] if dry else invocation[1:]
    return _check_input(op, kind, code, dry, args, case["setup"])[1]


def validate_case(case) -> list[str]:
    """単独ケースも実行前に検査できるよう、入出力パスを操作から一意に制限する。"""
    if not isinstance(case, dict) or not isinstance(case.get("fixtureId"), str):
        return ["fixtureId がありません"]
    name = case["fixtureId"]
    if name not in COVERAGE:
        return [f"未登録の fixtureId {name!r}"]
    op, kind, code, dry = COVERAGE[name]
    try:
        _require(set(case) == {"fixtureId", "description", "sections", "setup", "invocation", "expect"}
                 and _text(case["description"]), "項目または説明が不正です")
        sections = case["sections"]
        _require(sections == [SECTION[op], 4] and all(type(s) is int for s in sections),
                 "仕様の参照節が不正です")
        setup = case["setup"]
        _require(isinstance(setup, dict) and all(_text(text) for text in setup.values()),
                 "setup が不正です")
        if CONFIG in setup:
            _require(setup[CONFIG].splitlines() == ['schemaVersion: "1.0"', 'earsAi: "1.0"', "language: ja"],
                     "初期設定が不正です")
        invocation = case["invocation"]
        _require(isinstance(invocation, list) and invocation[:1] == [op]
                 and all(_text(arg) for arg in invocation)
                 and invocation.count("--dry-run") == int(dry)
                 and (not dry or invocation[-1] == "--dry-run"), "操作または下見の指定が不正です")
        args = invocation[1:-1] if dry else invocation[1:]
        path, fields = _check_input(op, kind, code, dry, args, setup)
        expected = {"exitCode": code, "writtenPaths": [] if code or dry else [path]}
        if dry:
            expected["preview"] = path
        elif not code:
            expected.update(fields)
        actual = case["expect"]
        _require(isinstance(actual, dict) and type(actual.get("exitCode")) is int,
                 "expect.exitCode は整数で指定してください")
        _require(actual == expected, "expect が操作、対象または期待する内容と一致しません")
    except ValueError as error:
        return [f"{name} {error}"]
    return []


def validate(vectors) -> list[str]:
    """全件の構造検査に加え、必須 ID の欠落と重複を検出する。"""
    if not isinstance(vectors, list):
        return ["書込み試験データは配列で指定してください"]
    seen = set()
    errors = []
    for case in vectors:
        errors.extend(validate_case(case))
        name = case.get("fixtureId") if isinstance(case, dict) else None
        if isinstance(name, str):
            if name in seen:
                errors.append(f"{name} が重複しています")
            seen.add(name)
    errors.extend(f"{name} がありません" for name in sorted(COVERAGE.keys() - seen))
    return errors

def loads(text):
    """同じキーで先の値を上書きする JSON を拒否する。"""
    def unique(pairs):
        obj = {}
        for key, value in pairs:
            if key in obj:
                raise ValueError(f"JSON のキー {key!r} が重複しています")
            obj[key] = value
        return obj

    def invalid(value):
        raise ValueError(f"JSON にない値です {value}")

    return json.loads(text, object_pairs_hook=unique, parse_constant=invalid)
