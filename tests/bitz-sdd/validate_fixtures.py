#!/usr/bin/env python3
"""bitz-sdd の受入れの fixture の形と網羅を監査する。CLI と Core を呼び出さない。

契約は plugins/bitz-sdd/spec/03_fixtureの形式.md §5 による。§5 の1〜5に加えて、期待値が規範の結果の形
（01_共通契約 §3 の版、§6.1 の重大度、状態、並びとまとめ、行番号、§6.2 の終了コード、02_note §11 と 04_journal §8 の report の一覧）と
食い違わないことも確かめる。

実行の例:
    uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/validate_fixtures.py
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime
from pathlib import Path

import jsonschema
from referencing import Registry, Resource

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "bitz-sdd" / "fixtures"
SCHEMAS = REPO / "plugins" / "bitz-sdd" / "schemas"

ID_PATTERN = re.compile(r"^[A-Z][A-Z0-9]*(-[A-Z0-9]+)*-[0-9]{3}$")
MANIFEST_KEYS = {"schemaVersion", "id", "description", "covers", "git", "core", "workspace", "args", "steps"}
MANIFEST_REQUIRED = {"schemaVersion", "id", "description", "covers", "git", "args", "steps"}
STEP_KEYS = {"overlay", "delete", "generate", "symlinks", "commitDate"}
EXPECTED_KEYS = {"exitCode", "stdout", "result", "stderr"}
NEGATIVE_EXEMPT = {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-CORE-UNAVAILABLE", "EXT-GIT-UNAVAILABLE"}
LINE_CODES = {  # 01_共通契約 §6.1 の line の表
    "NOTE-FACT-EVIDENCE",
    "LINK-BROKEN",
    "SPIKE-REF",
    "JOURNAL-FORMAT",
    "JOURNAL-ENTRY",
    "JOURNAL-ORDER",
    "JOURNAL-CLOSED",
}
TOOL_VERSION = "0.6.0"  # 01_共通契約 §3（第3段の版）
EXIT_BY_STATUS = {"passed": 0, "passed_with_warnings": 0, "failed": 1, "error": 3}


RESULT_SCHEMAS = {  # 03 §4: operation ごとの結果のスキーマ
    "lint": "lint-result.schema.json",
    "report-stale": "report-stale.schema.json",
    "report-overdue": "report-overdue.schema.json",
}


def load_schemas():
    schemas = {name: json.loads((SCHEMAS / name).read_text(encoding="utf-8")) for name in RESULT_SCHEMAS.values()}
    registry = Registry().with_resources([(name, Resource.from_contents(body)) for name, body in schemas.items()])
    validators = {op: jsonschema.Draft202012Validator(schemas[name], registry=registry) for op, name in RESULT_SCHEMAS.items()}
    lint = schemas["lint-result.schema.json"]
    codes = lint["$defs"]["diagnostic"]["properties"]["code"]["enum"]
    severity = lint["$defs"]["severityByCode"]["const"]
    return validators, codes, severity


def relative_path_ok(value: object) -> bool:
    if not isinstance(value, str) or not value or value.startswith("/") or "\\" in value:
        return False
    return all(part not in ("", ".", "..") for part in value.split("/"))


def check_manifest(directory: Path, manifest: object, problems: list[str], codes: list[str]) -> None:
    name = directory.name
    if not isinstance(manifest, dict):
        problems.append(f"{name}: manifest.json がオブジェクトでない")
        return
    missing = MANIFEST_REQUIRED - manifest.keys()
    if missing:
        problems.append(f"{name}: manifest.json に必須のキーがない: {sorted(missing)}")
    unknown = manifest.keys() - MANIFEST_KEYS
    if unknown:
        problems.append(f"{name}: manifest.json に未知のキーがある: {sorted(unknown)}")
    if manifest.get("schemaVersion") != "1.0":
        problems.append(f"{name}: schemaVersion が 1.0 でない")
    if manifest.get("id") != name:
        problems.append(f"{name}: id がディレクトリ名と一致しない: {manifest.get('id')!r}")
    description = manifest.get("description")
    if not isinstance(description, str) or not description.strip() or "\n" in description:
        problems.append(f"{name}: description が1行の文字列でない")
    covers = manifest.get("covers")
    if not isinstance(covers, list) or not all(isinstance(c, str) for c in covers):
        problems.append(f"{name}: covers が文字列の配列でない")
    else:
        if len(set(covers)) != len(covers):
            problems.append(f"{name}: covers に重複がある")
        for code in covers:
            if code not in codes:
                problems.append(f"{name}: covers の {code} が診断コードの一覧にない（§5 の2）")
    if not isinstance(manifest.get("git"), bool):
        problems.append(f"{name}: git が真偽値でない")
    if manifest.get("core", "real") not in ("real", "unavailable"):
        problems.append(f"{name}: core が real か unavailable でない")
    workspace = manifest.get("workspace", ".")
    if workspace != "." and not relative_path_ok(workspace):
        problems.append(f"{name}: workspace が相対パスでない: {workspace!r}")
    args = manifest.get("args")
    if not isinstance(args, list) or not all(isinstance(a, str) for a in args):
        problems.append(f"{name}: args が文字列の配列でない")
    elif "--now" in args:
        problems.append(f"{name}: args に --now がある（§2）")
    steps = manifest.get("steps")
    if not isinstance(steps, list) or not steps:
        problems.append(f"{name}: steps が1件以上の配列でない")
        return
    overlays: set[str] = set()
    for index, step in enumerate(steps, start=1):
        where = f"{name}: steps[{index}]"
        if not isinstance(step, dict):
            problems.append(f"{where} がオブジェクトでない")
            continue
        unknown = step.keys() - STEP_KEYS
        if unknown:
            problems.append(f"{where} に未知のキーがある: {sorted(unknown)}")
        if "overlay" in step:
            overlay = step["overlay"]
            if not isinstance(overlay, str) or "/" in overlay or overlay in ("", ".", ".."):
                problems.append(f"{where}: overlay がディレクトリの名前でない")
            elif not (directory / overlay).is_dir():
                problems.append(f"{where}: overlay のディレクトリ {overlay} がない")
            else:
                overlays.add(overlay)
        for item in step.get("delete", []) if isinstance(step.get("delete", []), list) else [None]:
            if not relative_path_ok(item):
                problems.append(f"{where}: delete の要素が相対パスでない: {item!r}")
        generate = step.get("generate", [])
        if not isinstance(generate, list):
            problems.append(f"{where}: generate が配列でない")
            generate = []
        for item in generate:
            if not isinstance(item, dict) or set(item) != {"path", "bytes"} or not relative_path_ok(item.get("path")):
                problems.append(f"{where}: generate の要素の形が誤っている: {item!r}")
            elif not isinstance(item["bytes"], int) or isinstance(item["bytes"], bool) or item["bytes"] < 1:
                problems.append(f"{where}: generate の bytes が正の整数でない: {item!r}")
        symlinks = step.get("symlinks", [])
        if not isinstance(symlinks, list):
            problems.append(f"{where}: symlinks が配列でない")
            symlinks = []
        for item in symlinks:
            if not isinstance(item, dict) or set(item) != {"path", "target"} or not relative_path_ok(item.get("path")):
                problems.append(f"{where}: symlinks の要素の形が誤っている: {item!r}")
            elif not isinstance(item["target"], str) or not item["target"]:
                problems.append(f"{where}: symlinks の target が空でない文字列でない: {item!r}")
        if "commitDate" in step:
            if manifest.get("git") is False:
                problems.append(f"{where}: git: false で commitDate を使っている（§5 の1）")
            try:
                parsed = datetime.fromisoformat(step["commitDate"])
                if parsed.tzinfo is None:
                    raise ValueError("時差がない")
            except (TypeError, ValueError) as error:
                problems.append(f"{where}: commitDate が時差を含む ISO 8601 でない: {error}")
    # overlay に使わないディレクトリと、大きすぎるファイル（§2 の generate で作る）
    for child in directory.iterdir():
        if child.is_dir() and child.name not in overlays:
            problems.append(f"{name}: どの段の overlay でもないディレクトリ {child.name} がある")
        if child.is_symlink():
            problems.append(f"{name}: fixture のディレクトリにシンボリックリンクがある: {child.name}")
    for path in directory.rglob("*"):
        if path.is_symlink():
            problems.append(f"{name}: overlay にシンボリックリンクを置いている（symlinks を使う）: {path.relative_to(directory)}")
        elif path.is_file() and path.stat().st_size > 1048576:
            problems.append(f"{name}: 1 MiB を超えるファイルを置いている（generate で作る）: {path.relative_to(directory)}")


def sort_key(diagnostic: dict):
    path = diagnostic.get("path")
    line = diagnostic.get("line")
    return (path is not None, path or "", line is not None, line or 0, diagnostic.get("code", ""))


def check_expected(name: str, manifest: dict, expected: object, problems: list[str], validators, severity) -> None:
    if not isinstance(expected, dict):
        problems.append(f"{name}: expected.json がオブジェクトでない")
        return
    unknown = expected.keys() - EXPECTED_KEYS
    if unknown:
        problems.append(f"{name}: expected.json に未知のキーがある: {sorted(unknown)}")
    exit_code = expected.get("exitCode")
    if not isinstance(exit_code, int) or isinstance(exit_code, bool):
        problems.append(f"{name}: exitCode が整数でない")
    stdout = expected.get("stdout")
    if stdout not in ("json", "text", "empty"):
        problems.append(f"{name}: stdout が json、text、empty のどれでもない")
    if "stderr" in expected and expected["stderr"] != "nonempty":
        problems.append(f"{name}: stderr が nonempty でない")
    if stdout == "empty" and exit_code != 4:
        problems.append(f"{name}: stdout が empty なのに終了コードが4でない（§5 の5）")
    if stdout != "json":
        if "result" in expected:
            problems.append(f"{name}: stdout が json でないのに result がある")
        return
    result = expected.get("result")
    if not isinstance(result, dict):
        problems.append(f"{name}: stdout が json なのに result がない（§4）")
        return
    operation = result.get("operation")
    if operation not in validators:
        problems.append(f"{name}: result.operation が lint、report-stale、report-overdue のどれでもない")
        return
    diagnostics = result.get("diagnostics")
    if not isinstance(diagnostics, list):
        problems.append(f"{name}: result.diagnostics が配列でない")
        return
    for diagnostic in diagnostics:
        if isinstance(diagnostic, dict) and "message" in diagnostic:
            problems.append(f"{name}: diagnostics[] に message を書いている（§4）")
    # message は比べないので書かない。スキーマは message を必須とするので、空の文字列を補って検証する。
    probe = dict(result)
    probe["diagnostics"] = [dict(d, message="") if isinstance(d, dict) else d for d in diagnostics]
    for error in sorted(validators[operation].iter_errors(probe), key=lambda e: list(e.path))[:5]:
        problems.append(f"{name}: result がスキーマに合わない（§5 の1）: {list(error.path)}: {error.message}")
    if not all(isinstance(d, dict) for d in diagnostics):
        return
    # 01_共通契約 §6.1: 重大度、行、並びとまとめ
    for d in diagnostics:
        code = d.get("code")
        if code in severity and d.get("severity") != severity[code]:
            problems.append(f"{name}: {code} の severity が {severity[code]} でない")
        if code not in LINE_CODES and d.get("line") is not None:
            problems.append(f"{name}: {code} の line が null でない")
    keys = [(d.get("path"), d.get("line"), d.get("code")) for d in diagnostics]
    if len(set(keys)) != len(keys):
        problems.append(f"{name}: 同じ path・line・code の診断が2件以上ある（01 §6.1）")
    if diagnostics != sorted(diagnostics, key=sort_key):
        problems.append(f"{name}: 診断の並びが path・line・code の順でない（01 §6.1）")
    status = result.get("status")
    if operation == "lint":
        if status != "error":
            severities = {d.get("severity") for d in diagnostics}
            computed = "failed" if "error" in severities else "passed_with_warnings" if "warning" in severities else "passed"
            if status != computed:
                problems.append(f"{name}: status が診断から決まる {computed} でない（01 §6.1）")
        elif len(diagnostics) != 1:
            problems.append(f"{name}: status が error なのに診断が1件でない（01 §4.2）")
        if status in EXIT_BY_STATUS and exit_code != EXIT_BY_STATUS[status]:
            problems.append(f"{name}: 終了コードが status {status} の {EXIT_BY_STATUS[status]} でない（01 §6.2）")
    if result.get("toolVersion") != TOOL_VERSION:
        problems.append(f"{name}: toolVersion が {TOOL_VERSION} でない（01 §3）")
    if operation == "report-overdue":
        if status == "passed" and exit_code != 0:
            problems.append(f"{name}: report の passed の終了コードが0でない（06 §7 の6）")
        if status == "passed" and result.get("diagnostics"):
            problems.append(f"{name}: report --overdue の passed に診断がある（06 §7。設定を読まない）")
        if status == "passed" and result.get("reference") is None:
            problems.append(f"{name}: report の passed で reference が null である（06 §7）")
        if status == "error":
            if exit_code != 3:
                problems.append(f"{name}: report の error の終了コードが3でない（06 §7）")
            if result.get("reference") is not None or result.get("items") != []:
                problems.append(f"{name}: report の error で reference が null か items が空でない（06 §7）")
        items = result.get("items") or []
        order = sorted(items, key=lambda i: (-i.get("daysOverdue", 0), i.get("id", ""), i.get("path", "")))
        if items != order:
            problems.append(f"{name}: items の並びが超過の日数の降順、ID、パスの順でない（06 §7 の5）")
    if operation == "report-stale":
        if status == "passed" and exit_code != 0:
            problems.append(f"{name}: report の passed の終了コードが0でない（02 §11 の8）")
        if status == "error":
            if exit_code != 3:
                problems.append(f"{name}: report の error の終了コードが3でない（02 §11）")
            if result.get("reference") is not None or result.get("items") != []:
                problems.append(f"{name}: report の error で reference が null か items が空でない（02 §11）")
        if status == "passed" and result.get("reference") is None:
            problems.append(f"{name}: report の passed で reference が null である（02 §11）")
        items = result.get("items") or []
        order = sorted(items, key=lambda i: (-i.get("days", 0), i.get("id", ""), i.get("path", "")))
        if items != order:
            problems.append(f"{name}: items の並びが日数の降順、ID、パスの順でない（02 §11 の7）")
        thresholds = {"note": result.get("noteDays"), "task": result.get("taskDays")}
        for item in items:
            limit = thresholds.get(item.get("kind"))
            if isinstance(limit, int) and item.get("days", 0) < limit:
                problems.append(f"{name}: items に閾値より少ない日数の {item.get('id')} がある（02 §11 の6、04 §8 の5）")
        if (result.get("noteDays") is None) != (result.get("taskDays") is None):
            problems.append(f"{name}: noteDays と taskDays の一方だけが null である（02 §11 の結果のフィールド）")
        if status == "passed" and result.get("noteDays") is None:
            problems.append(f"{name}: report の passed で noteDays か taskDays が null である（02 §11）")


def main() -> int:
    validators, codes, severity = load_schemas()
    problems: list[str] = []
    if sorted(codes) != sorted(severity):
        problems.append("lint-result.schema.json の code の一覧と severityByCode のキーが一致しない")
    if not FIXTURES.is_dir():
        print(f"fixture のディレクトリがない: {FIXTURES}")
        return 1
    positive = {code: [] for code in codes}
    negative = {code: [] for code in codes}
    count = 0
    for directory in sorted(FIXTURES.iterdir()):
        if not directory.is_dir():
            continue
        count += 1
        name = directory.name
        if not ID_PATTERN.fullmatch(name):
            problems.append(f"{name}: fixture の ID の形でない（§1）")
        try:
            manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
            expected = json.loads((directory / "expected.json").read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            problems.append(f"{name}: manifest.json か expected.json を読めない: {error}")
            continue
        check_manifest(directory, manifest, problems, codes)
        if not isinstance(manifest, dict):
            continue
        check_expected(name, manifest, expected, problems, validators, severity)
        result = expected.get("result") if isinstance(expected, dict) else None
        if not isinstance(result, dict) or not isinstance(result.get("diagnostics"), list):
            continue
        present = {d.get("code") for d in result["diagnostics"] if isinstance(d, dict)}
        for code in manifest.get("covers", []) if isinstance(manifest.get("covers"), list) else []:
            if code in positive:
                (positive if code in present else negative)[code].append(name)
    for code in codes:
        if not positive[code]:
            problems.append(f"{code}: 陽性の例（covers に持ち、結果に現れる fixture）がない（§5 の3）")
        if code not in NEGATIVE_EXEMPT and not negative[code]:
            problems.append(f"{code}: 陰性の例（covers に持ち、結果に現れない fixture）がない（§5 の4）")

    print(f"fixture: {count} 件")
    print("コードごとの陽性と陰性の数:")
    for code in codes:
        mark = "（陰性は除外）" if code in NEGATIVE_EXEMPT else ""
        print(f"  {code}: 陽性 {len(positive[code])}、陰性 {len(negative[code])}{mark}")
    if problems:
        print(f"問題: {len(problems)} 件")
        for problem in problems:
            print("  " + problem)
        return 1
    print("問題: 0 件")
    return 0


if __name__ == "__main__":
    sys.exit(main())
