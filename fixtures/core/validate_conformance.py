#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""適合fixtureの読取り専用の監査（ADR-094）。

仕様文書のリンク・公開JSON例・EBNF・matrix・診断レジストリ網羅・target vectors・書込み試験ベクトル・
全1,070件の適合fixture（汎用データ駆動監査＋独立オラクル）・実行ビット・性能/比較監査・
step割当てを一貫して検査し、全項目が通過した場合は終了コード0を返す。
単体試験は `fixtures/core/run_fixture_tests.py` に分離している。
"""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote

from jsonschema import Draft202012Validator, ValidationError

sys.dont_write_bytecode = True
from conformance.audit import (
    base_option_errors,
    check_environment_contract,
    merge_sequence_errors,
    validate_all as validate_fixtures_all,
)
from conformance.diagnostic_coverage import validate as validate_diagnostic_coverage
from conformance.schemas import CONTRACT as CONTRACT_SCHEMAS, schema_path
from conformance.step_assignment import validate as validate_step_assignment
from conformance.target_vectors import validate as validate_target_vectors
from write import additional as write_additional, audit as write_audit

ROOT = Path(__file__).resolve().parents[2]
DETAIL = ROOT / "docs/03.詳細設計"
COMMON = DETAIL / "00_共通契約"
FIXTURES = ROOT / "fixtures/core/conformance"


def blocks(path, language):
    return re.findall(r"^```" + language + r"\s*\n(.*?)^```\s*$", path.read_text(encoding="utf-8"), re.M | re.S)


def slug(heading):
    heading = heading.replace("`", "").lower()
    return "".join(c for c in heading if not unicodedata.category(c).startswith("P") or c in "-_").replace(" ", "-")


def links():
    paths = list(DETAIL.rglob("*.md"))
    paths += list((ROOT / "docs/02.設計書").glob("*.md"))
    paths += [
        p
        for p in (ROOT / "docs/02.設計書/10_決定記録").glob("*.md")
        if re.search(r"^status: accepted\s*$", p.read_text(encoding="utf-8"), re.M | re.I)
    ]
    errors = []
    checked = 0
    for path in sorted(set(paths)):
        for link in re.findall(r"\[[^\]\n]+\]\(([^)\n]+)\)", path.read_text(encoding="utf-8")):
            if re.match(r"[a-z]+://", link):
                continue
            target, _, anchor = unquote(link.strip("<>")).partition("#")
            destination = (path.parent / target).resolve() if target else path
            checked += 1
            if not destination.exists():
                errors.append(f"{path.relative_to(ROOT)}: リンク先がありません {link}")
            elif anchor and destination.suffix == ".md":
                headings = re.findall(r"^#{1,6}\s+(.+)$", destination.read_text(encoding="utf-8"), re.M)
                if anchor not in {slug(h) for h in headings}:
                    errors.append(f"{path.relative_to(ROOT)}: アンカーがありません {link}")
    return {"checked": checked, "errors": errors}


def public_json():
    schema = json.loads(schema_path(FIXTURES, "result").read_text(encoding="utf-8"))
    for path in sorted(FIXTURES.glob("*.schema.json")) + sorted(CONTRACT_SCHEMAS.glob("*.schema.json")):
        Draft202012Validator.check_schema(json.loads(path.read_text(encoding="utf-8")))
    validators = {
        "result": Draft202012Validator(schema),
        "diagnostic": Draft202012Validator({"$ref": "#/$defs/diagnostic", "$defs": schema["$defs"]}),
        "manifest": Draft202012Validator(json.loads((FIXTURES / "manifest.schema.json").read_text(encoding="utf-8"))),
    }
    checked, other, errors = [], [], []
    for path in sorted(DETAIL.rglob("*.md")):
        for index, source in enumerate(blocks(path, "json"), 1):
            label = f"{path.relative_to(ROOT)}:json-{index}"
            try:
                value = json.loads(source)
                kind = (
                    "result"
                    if isinstance(value.get("operation"), str)
                    else "diagnostic"
                    if "code" in value
                    else "manifest"
                    if "fixtureId" in value
                    else None
                )
                if kind:
                    validators[kind].validate(value)
                    checked.append(label)
                else:
                    other.append(label)
            except (ValueError, ValidationError) as error:
                errors.append({"example": label, "error": str(error).split("\n")[0]})
    return {"checked": checked, "non_public_result_examples": other, "errors": errors}


def grammar():
    path = DETAIL / "01_EARS-AI/01_EARS-AI言語・意味中間表現仕様.md"
    source = "\n".join(blocks(path, "ebnf"))
    definitions = re.findall(r"^([A-Za-z][A-Za-z0-9-]*)\s*=", source, re.M)
    unquoted = re.sub(r'"[^"]*"|\x27[^\x27]*\x27', "", source)
    references = set(re.findall(r"[A-Za-z][A-Za-z0-9-]*", unquoted))
    lexical = {"plain-char", "qchar", "code-char"}
    errors = sorted(references - set(definitions) - lexical)
    if len(definitions) != len(set(definitions)):
        errors.append("定義が重複しています")
    return {"definitions": len(definitions), "prose_lexical_definitions": sorted(lexical), "errors": errors}


def matrix_rows():
    text = (COMMON / "04_適合fixture仕様.md").read_text(encoding="utf-8")
    return re.findall(r"^\| `(SINGLE-\d{3}(?:-\d{2})?|MULTI-\d{3}(?:-\d{2})?)` \|(.*)$", text, re.M)


def matrix():
    rows = matrix_rows()
    ids = [identifier for identifier, _ in rows]
    errors = []
    if len(ids) != len(set(ids)):
        errors.append("matrixのIDが重複しています")
    for identifier, row in rows:
        if identifier.rsplit("-", 1)[0] in ids:
            errors.append(f"{identifier}: ファミリーのIDと接尾辞付きのIDが併存しています")
        if re.search(r"元status|passed/0、failed/1", row):
            errors.append(f"{identifier}: 期待結果が曖昧です")
    found = {p.parent.name for p in FIXTURES.glob("*/*/manifest.json")}
    without_effects = sorted(
        p.parent.name for p in FIXTURES.glob("*/*/manifest.json") if not (p.parent / "side-effects.json").is_file()
    )
    missing = sorted(set(ids) - found)
    for identifier in sorted(found - set(ids)):
        errors.append(f"{identifier}: matrixに行がありません")
    return {
        "matrix_ids": len(ids),
        "missing_fixtures": missing,
        "fixtures_without_side_effects": without_effects,
        "errors": errors,
    }


def fixture_coverage(fixtures_result):
    ids = {identifier for identifier, _ in matrix_rows()}
    verified = set(fixtures_result.get("prepared", []))
    errors = [f"{identifier}: 入力と期待値を検証したfixture検査がありません" for identifier in sorted(ids - verified)]
    errors += [f"{identifier}: matrixに行がありません" for identifier in sorted(verified - ids)]
    return {
        "matrix_ids": len(ids),
        "verified": len(ids & verified),
        "status": "Passed" if ids and not errors else "Failed",
        "errors": errors,
    }


def executable_bits():
    """fixture の `repo/` 内通常ファイルの実行ビットが Git インデックスと一致することを確かめる。

    シンボリックリンク（モード `120000`）は除外する。`core.fileMode=false` 環境での期待ビット不一致は
    `audit.py` の `setup()` 後 `stateDigest` 照合で捕捉する（ADR-094）。
    """
    expected, errors = {}, []
    for repo_dir in sorted(FIXTURES.glob("*/*/repo")):
        for source in sorted(repo_dir.rglob("*")):
            if source.is_symlink() or not source.is_file():
                continue
            expected[str(source.relative_to(ROOT))] = bool(source.stat().st_mode & 0o111)
    listing = subprocess.run(
        ["git", "ls-files", "-s", "--", str(FIXTURES.relative_to(ROOT))],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if listing.returncode != 0:
        return {"checked": 0, "errors": [listing.stderr.strip() or "`git ls-files`が失敗しました"]}
    modes = {}
    for line in listing.stdout.splitlines():
        mode, _, _, name = line.replace("\t", " ").split(None, 3)
        modes[name] = mode
    for name, executable in sorted(expected.items()):
        if name not in modes:
            errors.append(f"{name}: fixtureの入力がバージョン管理されていません")
        elif modes[name] != "120000" and (modes[name] == "100755") != executable:
            errors.append(f"{name}: Gitのインデックスの実行ビットが作業ツリーと異なります")
    return {"checked": len(expected), "errors": errors}


def registry():
    path = COMMON / "05_診断レジストリ.md"
    rows = re.findall(
        r"^\| `([^`]+)` \| ([^|]+) \| `([^`]+)` \| ([^|]+) \| ([^|]+) \| ([^|]+) \| `([^`]+)` \| (\d+) \| (.*)\|$",
        path.read_text(encoding="utf-8"),
        re.M,
    )
    ids = [r[0] for r in rows]
    errors = []
    if not rows or len(ids) != len(set(ids)):
        errors.append("診断レジストリが空か、`conditionId`が重複しています")
    for row in rows:
        if row[3].strip() not in {"info", "warning", "error"} or row[4].strip() not in {
            "passed",
            "passed_with_warnings",
            "failed",
            "blocked",
            "error",
        }:
            errors.append(f"{row[0]}: 語彙が不正です")
    coverage = validate_diagnostic_coverage()
    coverage["errors"] = errors + coverage["errors"]
    return coverage


def write_vectors():
    path = ROOT / "fixtures/core/write/vectors.json"
    try:
        vectors = write_audit.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError, RecursionError) as exc:
        errors = [f"write/vectors.json を読み込めません（{type(exc).__name__}）"]
        count = 0
    else:
        count = len(vectors) if isinstance(vectors, list) else 0
        errors = sorted(write_audit.validate(vectors) + write_additional.validate())
        count += sum(1 for _ in write_additional.cases())
    return {"status": "Failed" if errors else "Passed", "cases": count, "errors": errors}


def benchmarks():
    perf = subprocess.run(
        [sys.executable, str(ROOT / "fixtures/core/validate_benchmarks.py")],
        capture_output=True,
        text=True,
        timeout=120,
    )
    return json.loads(perf.stdout) if perf.returncode == 0 else {"errors": [perf.stderr]}


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="適合fixture・仕様文書・診断網羅・性能基準の読取り専用監査（ADR-094）。")
    parser.add_argument("--jobs", type=int, default=None, help="通常fixture準備監査の並列ワーカー数（省略時は自動）")
    parser.add_argument(
        "--check",
        action="append",
        dest="selected_checks",
        choices=(
            "public_json",
            "grammar",
            "matrix",
            "registry",
            "links",
            "environment_contract",
            "target_vectors",
            "write_vectors",
            "fixtures",
            "executable_bits",
            "benchmarks",
            "step_assignment",
        ),
        help="特定の検査のみ実行する（開発時の部分確認用・反復可能）",
    )
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    selected = set(args.selected_checks) if args.selected_checks else None

    def want(name):
        return selected is None or name in selected

    checks = {}
    if want("public_json"):
        checks["public_json"] = public_json()
    if want("grammar"):
        checks["grammar"] = grammar()
    if want("matrix"):
        checks["matrix"] = matrix()
    if want("registry"):
        checks["registry"] = registry()
    if want("links"):
        checks["links"] = links()
    if want("environment_contract"):
        checks["environment_contract"] = check_environment_contract(ROOT)
    if want("target_vectors"):
        checks["target_vectors"] = validate_target_vectors()
    if want("write_vectors"):
        checks["write_vectors"] = write_vectors()
    if want("fixtures"):
        checks["fixtures"] = validate_fixtures_all(root=FIXTURES, jobs=args.jobs)
        checks["fixture_coverage"] = fixture_coverage(checks["fixtures"])
    if want("executable_bits"):
        checks["executable_bits"] = executable_bits()
    if want("benchmarks"):
        checks["benchmarks"] = benchmarks()
    if want("step_assignment"):
        checks["step_assignment"] = validate_step_assignment()

    pending = []
    if "fixture_coverage" in checks and checks["fixture_coverage"]["status"] != "Passed":
        pending.append("conformance inputs and expectations")
    if "matrix" in checks and (checks["matrix"]["missing_fixtures"] or checks["matrix"]["fixtures_without_side_effects"]):
        pending.append("per-fixture side-effect expectations")
    if "registry" in checks and checks["registry"]["semantic_coverage"] != "Passed":
        pending.append("Diagnostic semantic coverage")
    if "target_vectors" in checks and checks["target_vectors"]["status"] != "Passed":
        pending.append("target expansion vectors")
    if "write_vectors" in checks and checks["write_vectors"]["status"] != "Passed":
        pending.append("write vectors")

    passed = not pending and all(not result.get("errors") for result in checks.values())
    report = {
        "status": "Passed" if passed else "Failed",
        "checks": checks,
        "pending": pending,
    }
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
