"""書込み操作の引数、ひな形、フロントマターの局所編集（操作仕様 05 §1〜3）。"""

from argparse import Namespace
import json
import re
import sys

from ruamel.yaml import YAML
from ruamel.yaml.error import YAMLError
from ruamel.yaml.nodes import MappingNode, ScalarNode, SequenceNode

from . import basecompare, frontmatter as fm, yamlsafe

_TEMPLATES = {
    "req": ("draft", ("Intent", "Acceptance Criteria", "Verification")),
    "tech": ("draft", ("Context", "Contract", "Verification")),
    "adr": ("proposed", ("Context", "Decision", "Consequences")),
    "task": ("open", ("Objective", "Completion Criteria")),
}
_ARRAYS = (*fm.RELATION_KEYS, "implements", "tests", "changes")
_SYNTAX = {
    "init": "init [--language <tag>]",
    "new": "new <req|tech|adr|task> --title <題>",
    "edit": "edit <ID>",
    "status": "status <ID> <状態>",
}

# BCP 47 の構文。レジストリへの照合は行わない。
_TAG = re.compile(
    r"(?:[a-z]{2,3}(?:-[a-z]{3}){0,3}|[a-z]{4,8})(?:-[a-z]{4})?(?:-[a-z]{2}|-[0-9]{3})?"
    r"(?P<variants>(?:-(?:[a-z0-9]{5,8}|[0-9][a-z0-9]{3}))*)"
    r"(?P<extensions>(?:-[0-9a-wy-z](?:-[a-z0-9]{2,8})+)*)"
    r"(?:-x(?:-[a-z0-9]{1,8})+)?|x(?:-[a-z0-9]{1,8})+"
    r"|en-gb-oed|i-(?:ami|bnn|default|enochian|hak|klingon|lux|mingo|navajo|pwn|tao|tay|tsu)"
    r"|sgn-(?:be-fr|be-nl|ch-de)",
    re.ASCII | re.I,
)


def _valid_language(tag):
    match = _TAG.fullmatch(tag)
    if not match:
        return False
    variants = (match["variants"] or "").lower().split("-")[1:]
    singles = [s for s in (match["extensions"] or "").lower().split("-") if len(s) == 1]
    return len(variants) == len(set(variants)) and len(singles) == len(set(singles))


def _test_input(value):
    def unique(items):
        obj = dict(items)
        if len(obj) != len(items):
            raise ValueError("試験の JSON に重複キーがあります")
        return obj

    try:
        item = json.loads(value, object_pairs_hook=unique)
    except (ValueError, RecursionError) as exc:
        raise ValueError("試験の JSON が不正です") from exc
    if not isinstance(item, dict) or not {"path", "covers"} <= item.keys() <= {"path", "covers", "command"}:
        raise ValueError("試験の項目が不正です")
    if not isinstance(item["covers"], list) or not item["covers"]:
        raise ValueError("covers には ID の配列を指定してください")
    for field in [item["path"], item.get("command", "default"), *item["covers"]]:
        if not isinstance(field, str) or not field.strip() or re.search(r"[\ud800-\udfff]", field):
            raise ValueError("試験の値が不正です")
    if any("::" in ref for ref in item["covers"]):
        raise ValueError("修飾 ID は使えません")
    return item


def _help(op):
    from .cli import _write_stdout_utf8

    lines = [f"bitz {_SYNTAX[op]} [--dry-run] [--format text|json]",
             "--dry-run  書き込まず変更案を表示    --format  出力形式を選択"]
    if op == "init":
        lines.append("--language  BCP 47 言語タグ（既定 ja）")
    else:
        lines.append("--base  基準版を指定（既定 HEAD）")
    if op in ("new", "edit"):
        lines.append("--title  題を指定" if op == "new" else "--add-F / --remove-F  項目を追加・削除")
        lines.append("配列項目（反復可） " + " ".join(("--" if op == "new" else "") + f for f in _ARRAYS))
        lines.append("--tests の値は path、covers、任意の command を含む JSON オブジェクト")
        lines.append("--verify  REQ・TECH の検証コマンド名を設定")
    _write_stdout_utf8("\n".join(lines) + "\n")


def parse_args(argv: list[str]) -> Namespace:
    op = argv[0] if argv else ""
    if op in _SYNTAX and "--help" in argv:
        _help(op)
        raise SystemExit(0)
    try:
        return _parse(op, argv[1:])
    except ValueError as exc:
        print(f"bitz: {op}: {exc}", file=sys.stderr)
        raise SystemExit(4) from None


def _parse(op, rest):
    if op not in _SYNTAX:
        raise ValueError("操作が不正です")
    singles = {"format", "language" if op == "init" else "base"}
    if op in ("new", "edit"):
        singles.add("verify")
    if op == "new":
        singles.add("title")
    prefixes = {"new": ("",), "edit": ("add-", "remove-")}.get(op, ())
    arrays = {prefix + name: name for name in _ARRAYS for prefix in prefixes}
    values, additions, removals, positionals = {}, {}, {}, []
    tokens = iter(rest)
    for token in tokens:
        if not token.startswith("-"):
            positionals.append(token)
            continue
        if not token.startswith("--") or "=" in token:
            raise ValueError("オプションの形式が不正です")
        key = token[2:]
        if key in values:
            raise ValueError(f"--{key} が重複しています")
        if key == "dry-run":
            values[key] = True
            continue
        if key not in singles and key not in arrays:
            raise ValueError("未知のオプションです")
        value = next(tokens, "")
        if not value.strip() or value.startswith("--") or re.search(r"[\r\n\x00\x85\u2028\u2029\ud800-\udfff]", value):
            raise ValueError(f"--{key} の値が不正です")
        if key in arrays:
            name = arrays[key]
            if name in ("implements", "changes") and fm._is_bad_path(value, allow_directory_prefix=name == "changes"):
                raise ValueError("パスが不正です")
            if name in fm.RELATION_KEYS and ("::" in value or not fm._ID_REF_RE.fullmatch(value)):
                raise ValueError("関係先 ID が不正です")
            target = removals if key.startswith("remove-") else additions
            target.setdefault(name, []).append(_test_input(value) if name == "tests" else value)
        else:
            values[key] = value
    args = Namespace(operation=op, format=values.get("format", "text"), dry_run=values.get("dry-run", False),
                     base=values.get("base"), language=values.get("language", "ja"), kind=None, identifier=None,
                     title=values.get("title"), status=None, verify=values.get("verify"),
                     additions=additions, removals=removals)
    if args.format not in ("text", "json") or not _valid_language(args.language):
        raise ValueError("形式または言語タグが不正です")
    if len(positionals) != {"init": 0, "new": 1, "edit": 1, "status": 2}[op]:
        raise ValueError("位置引数の数が不正です")
    if op == "init":
        return args
    if op == "new":
        args.kind = positionals[0]
        if args.kind not in _TEMPLATES or not args.title or len(args.title) > 120:
            raise ValueError("種別または題が不正です")
    else:
        args.identifier = positionals[0]
        kind = args.identifier.partition("-")[0]
        if kind not in fm.ID_PATTERN or not fm.ID_PATTERN[kind].fullmatch(args.identifier):
            raise ValueError("文書 ID が不正です")
        args.kind = kind.lower()
        if op == "status":
            args.status = positionals[1]
            if args.status not in fm.STATUS_ENUM[kind]:
                raise ValueError("状態が不正です")
        elif not (additions or removals or args.verify):
            raise ValueError("変更項目が必要です")

    allowed = fm.AVAILABLE_OPTIONAL_FIELDS[args.kind.upper()] | {"requires", "related"}
    if args.kind in ("req", "tech"):
        allowed.add("refines")
    allowed.add("addresses" if args.kind == "task" else "supersedes")
    if (additions.keys() | removals.keys()) - allowed or (args.verify and "verify" not in allowed):
        raise ValueError("この種別では指定できない項目です")
    if args.verify and not fm._COMMAND_NAME_RE.fullmatch(args.verify):
        raise ValueError("検証コマンド名が不正です")
    return args


def _inline(value):
    # JSON 文字列は YAML 1.2 の引用文字列でもある。型の暗黙の変換を避ける。
    return json.dumps(value, ensure_ascii=False)


def config(args) -> bytes:
    return f'schemaVersion: "1.0"\nearsAi: "1.0"\nlanguage: {_inline(args.language)}\n'.encode()


def _read(header, kind):
    try:
        fields = yamlsafe.parse_yaml_subset(header, label="フロントマター")
    except (yamlsafe.YamlSyntaxError, yamlsafe.YamlForbiddenError, RecursionError) as exc:
        raise ValueError("フロントマターを安全に読み取れません") from exc
    outcome = fm.validate(fields, kind.upper())
    if outcome.hard:
        raise ValueError(outcome.hard[0].summary)
    return fields


def _changes(args, fields):
    """指定された配列ごとに、変更後の値と残す元の要素の添字を求める。"""
    for key in dict.fromkeys([*args.additions, *args.removals]):
        relation = key in fm.RELATION_KEYS
        current = (fields.get("relations", {}) if relation else fields).get(key, [])
        added, removed = args.additions.get(key, []), args.removals.get(key, [])
        if any(item in added for item in removed):
            raise ValueError(f"{key} の追加と削除が競合しています")
        keep = list(range(len(current)))
        for item in removed:
            if item not in current or current.index(item) not in keep:
                raise ValueError(f"{key} の削除対象がありません")
            keep.remove(current.index(item))
        updated = [current[i] for i in keep]
        for item in added:
            if item in updated:
                raise ValueError(f"{key} に重複した要素があります")
            updated.append(item)
        yield key, updated, keep
    if args.verify is not None:
        yield "verify", args.verify, None


def _container(fields, key):
    return fields.setdefault("relations", {}) if key in fm.RELATION_KEYS else fields


def create(args, identifier: str) -> bytes:
    initial, headings = _TEMPLATES[args.kind]
    fields = {"id": identifier, "title": args.title, "status": initial}
    for key, value, _ in _changes(args, fields):
        _container(fields, key)[key] = value
    header = "".join(f"{key}: {_inline(value)}\n" for key, value in fields.items())
    if _read(header, args.kind) != fields:
        raise ValueError("ひな形の項目を保持できません")
    body = [f"# {identifier} {args.title}"]
    for heading in headings:
        body.append(f"## {heading}")
        if args.kind == "req":
            body.append("未記入")
    return ("---\n" + header + "---\n\n" + "\n\n".join(body) + "\n").encode()


def _members(mapping):
    if not isinstance(mapping, MappingNode):
        raise ValueError("マッピングが必要です")
    return {key.value: value for key, value in mapping.value}


def _add_field(header, mapping, key, value, nl):
    entry = f"{key}: {_inline(value)}"
    if mapping.flow_style:
        if mapping.value:
            offset = mapping.value[-1][1].end_mark.index
            entry = ", " + entry
        else:
            offset = mapping.start_mark.index + 1
    else:
        offset = mapping.end_mark.index - mapping.end_mark.column
        entry = " " * mapping.start_mark.column + entry + nl
    return header[:offset] + entry + header[offset:]


def _sequence(header, node, value, keep, nl):
    """YAML の元の要素を再出力せずに残す。削除対象のコメントを移せない場合は拒否。"""
    if not isinstance(node, SequenceNode):
        raise ValueError("配列が必要です")
    start, end = node.start_mark.index, node.end_mark.index
    additions = [_inline(item) for item in value[len(keep):]]
    if node.flow_style:
        if len(keep) == len(node.value):
            pos = node.value[-1].end_mark.index if node.value else start + 1
            return header[:pos] + (", " if node.value else "") + ", ".join(additions) + header[pos:]
        if "#" in header[start:end]:
            raise ValueError("コメントを保持できないため削除できません")
        original = [header[item.start_mark.index:item.end_mark.index] for item in node.value]
        replacement = "[" + ", ".join([original[i] for i in keep] + additions) + "]"
        return header[:start] + replacement + header[end:]

    # ブロック形式は同じインデントの各ダッシュで区切る。次のキーの字下げを巻き込まない。
    indent = " " * node.start_mark.column
    start -= len(indent)
    end -= node.end_mark.column
    block = header[start:end]
    rows = [m.start() for m in re.finditer(r"(?:^|(?<=[\r\n]))" + indent + r"-(?=\s)", block)]
    if len(rows) != len(node.value) or not rows or rows[0] != 0:
        raise ValueError("配列の表記を保持できません")
    rows.append(len(block))
    chunks = [block[left:right] for left, right in zip(rows, rows[1:])]
    if any("#" in chunk for i, chunk in enumerate(chunks) if i not in keep):
        raise ValueError("コメントを保持できないため削除できません")
    replacement = "".join(chunks[i] for i in keep) + "".join(indent + "- " + item + nl for item in additions)
    if not value:
        # 字下げなしのブロック配列を空にするときも親キーより深い行に置く。
        replacement = indent + "  []" + nl
    return header[:start] + replacement + header[end:]


def _patch(header, key, value, keep, nl):
    try:
        mapping = YAML(typ="base", pure=True).compose(header)
    except (YAMLError, RecursionError) as exc:
        raise ValueError("フロントマターの表記を保持できません") from exc
    if key in fm.RELATION_KEYS:
        relations = _members(mapping).get("relations")
        if relations is None:
            return _add_field(header, mapping, "relations", {key: value}, nl)
        mapping = relations
    node = _members(mapping).get(key)
    if node is None:
        return _add_field(header, mapping, key, value, nl)
    if keep is not None:
        return _sequence(header, node, value, keep, nl)
    if not isinstance(node, ScalarNode) or node.style in ("|", ">"):
        raise ValueError("値の表記を保持できません")
    # 状態とコマンド名は ASCII の列挙値・識別子。元の引用符を引き継ぐ。
    quote = node.style or ""
    return header[:node.start_mark.index] + quote + value + quote + header[node.end_mark.index:]


def update(args, before: bytes) -> bytes:
    text = before.decode("utf-8")
    match = re.match(r"\ufeff?---(\r\n|\r|\n)(.*?)(?:(?<=\n)|(?<=\r))---(?:\r\n|\r|\n|$)", text, re.S)
    if not match:
        raise ValueError("フロントマターの区切りが不正です")
    nl, header = match.groups()
    body = text[match.end():]
    fields = _read(header, args.kind)
    if fields["id"] != args.identifier:
        raise ValueError("文書 ID が一致しません")
    if args.operation == "status":
        if args.kind == "adr" and (
            args.status == "superseded"
            or (args.status == "accepted" and fields.get("relations", {}).get("supersedes"))
        ):
            raise ValueError("ADR の置換には複数文書の変更が必要です")
        transitions = basecompare._transition_table(args.kind.upper())
        if args.status not in transitions[fields["status"]]:
            raise ValueError("許可されない状態遷移です")
        if args.kind == "req" and args.status == "approved" and any(
            line.strip() == "未記入" for line in body.splitlines()
        ):
            raise ValueError("本文に未記入の行が残っています")
        changes = [("status", args.status, None)]
    else:
        if args.kind == "adr" and fields["status"] == "accepted" and (
            "supersedes" in args.additions or "supersedes" in args.removals
        ):
            raise ValueError("採用済み ADR の置換関係を単独では変更できません")
        changes = list(_changes(args, fields))
    changed = False
    for key, value, keep in changes:
        container = _container(fields, key)
        if container.get(key) != value:
            header = _patch(header, key, value, keep, nl)
            container[key] = value
            changed = True
    if not changed:
        raise ValueError("変更がありません")
    if _read(header, args.kind) != fields:
        raise ValueError("指定外の項目を保持できません")
    return (text[:match.start(2)] + header + text[match.end(2):]).encode()
