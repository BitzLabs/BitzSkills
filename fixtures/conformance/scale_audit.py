"""実寸上限生成 fixture（MULTI-020-* / MULTI-021-* / MULTI-041-* の 28 件）の縮小監査および実寸照合ロジック。

ADR-048 / ADR-066 / ADR-076 に従い、既定の監査（`validate_conformance.py`）では縮小した生成計画で
生成器の決定論と次元計数を照合し、実寸の生成とハッシュ照合は手動の `fixtures/validate_scale.py` が行う。
"""
import json
from pathlib import Path
import subprocess
import tempfile

from jsonschema import Draft202012Validator, ValidationError

from . import multi_crosscheck, multi_generator
from .canonical import canonical_digest
from .harness import setup, tree_digest_bytes, write_generated
from .schemas import schema_path

HERE = Path(__file__).resolve().parent
COMMIT = "0" * 40
LIMITS = multi_generator.LIMITS
ORDER = (
    "memberCount",
    "specFileCount",
    "inputBytes",
    "statementCount",
    "relationEdgeCount",
    "traceEntryCount",
    "commandDefinitionCount",
    "verifyBindingCount",
)
VERIFY_DIMENSION = "verifyBindingCount"
COMPANIONS = {"MULTI-021-08": ["commandDefinitionCount"]}
LABELS = {
    "memberCount": "member数",
    "specFileCount": "SPEC file数",
    "inputBytes": "入力byte数",
    "statementCount": "規範文数",
    "relationEdgeCount": "relation edge数",
    "traceEntryCount": "trace項目数",
    "commandDefinitionCount": "command定義数",
    "verifyBindingCount": "verify binding数",
}
SUMMARY_LABELS = {
    "memberCount": "メンバー数",
    "specFileCount": "仕様文書のファイル数",
    "inputBytes": "入力バイト数",
    "statementCount": "規範文数",
    "relationEdgeCount": "関係のエッジ数",
    "traceEntryCount": "トレースのエントリ数",
    "commandDefinitionCount": "コマンド定義数",
    "verifyBindingCount": "テスト割当て数",
}

LIMIT = LIMITS["verifyBindingCount"]
UNKNOWN_WORKSPACE = "nope"


def _build_all_ws_cases():
    entries = {}
    for index, dimension in enumerate(ORDER):
        limit = LIMITS[dimension]
        entries[f"MULTI-020-{index * 2 + 1:02d}"] = (dimension, limit - 1, False)
        entries[f"MULTI-020-{index * 2 + 2:02d}"] = (dimension, limit, False)
    for index, dimension in enumerate(ORDER):
        entries[f"MULTI-021-{index + 1:02d}"] = (dimension, LIMITS[dimension] + 1, True)
    return entries


CASES = _build_all_ws_cases()

SINGLE_VERIFY_CASES = {
    "MULTI-041-01": dict(
        form="targets",
        dimension="verifyBindingCount",
        bindings=LIMIT + 1,
        commands=LIMIT + 1,
        outcome="blocked",
        companions=["commandDefinitionCount"],
        description="単独のverifyで実行計画のテスト割当てが10,001件、コマンド定義数も10,001件のとき、テスト割当て数を優先して超過を報告する",
    ),
    "MULTI-041-02": dict(
        form="targets",
        dimension="commandDefinitionCount",
        bindings=LIMIT,
        commands=LIMIT + 1,
        outcome="blocked",
        companions=[],
        description="単独のverifyで実行計画のテスト割当てが上限内の10,000件で、コマンド定義数だけが10,001件のとき、コマンド定義数の超過を報告する",
    ),
    "MULTI-041-03": dict(
        form="targets",
        dimension="verifyBindingCount",
        bindings=LIMIT,
        commands=LIMIT,
        outcome="passed",
        companions=[],
        description="単独のverifyで実行計画のテスト割当てもコマンド定義数も境界値の10,000件のとき、誤って遮断せず全件を実行する",
    ),
    "MULTI-041-04": dict(
        form="unknown-workspace",
        dimension="commandDefinitionCount",
        bindings=1,
        commands=LIMIT + 1,
        outcome="argument",
        companions=[],
        description="コマンド定義数だけが超過しカタログにない--workspaceを指定した単独のverifyは、全体事前検査が成功するので上限ではなく引数不正として拒否する",
    ),
}


def operation(dimension):
    return "verify" if dimension == VERIFY_DIMENSION else "check"


def limit_diagnostic(dimension, value):
    return {
        "code": "SPEC-MULTI-LIMIT-001",
        "severity": "error",
        "resultStatus": "blocked",
        "summary": f"{SUMMARY_LABELS[dimension]}が上限{LIMITS[dimension]:,}を超過しました",
        "source": {"kind": "file", "workspaceId": "platform", "path": ".spec/bitz.yaml"},
        "evidence": {"dimension": dimension, "limit": LIMITS[dimension], "observedAtLeast": value},
    }


def blocked_result(identifier):
    dimension, value, _ = CASES[identifier]
    name = operation(dimension)
    revision = (
        {"commit": COMMIT, "dirty": False}
        if name == "verify"
        else {"base": COMMIT, "commit": COMMIT, "dirty": False}
    )
    return {
        "schemaVersion": "1.0",
        "operation": name,
        "scope": "all-workspaces",
        "status": "blocked",
        "multiWorkspace": {"id": "platform", "path": "."},
        "workspaces": [],
        "revision": revision,
        "durationMs": 0,
        "diagnostics": [limit_diagnostic(dimension, value)],
    }


def passed_check_result(counts):
    workspaces = []
    for workspace in sorted(counts, key=lambda path: ("" if path == "." else path)):
        documents, statements = counts[workspace]
        workspaces.append({
            "id": "platform" if workspace == "." else workspace.rsplit("/", 1)[-1],
            "path": workspace,
            "status": "passed",
            "checkedDocumentCount": documents,
            "checkedStatementCount": statements,
            "durationMs": 0,
            "diagnostics": [],
        })
    return {
        "schemaVersion": "1.0",
        "operation": "check",
        "scope": "all-workspaces",
        "status": "passed",
        "multiWorkspace": {"id": "platform", "path": "."},
        "workspaces": workspaces,
        "revision": {"base": COMMIT, "commit": COMMIT, "dirty": False},
        "durationMs": 0,
        "diagnostics": [],
    }


def binding_documents(entries):
    documents = {}
    for path, content in entries:
        if not path.endswith(".md"):
            continue
        workspace = path.rsplit("/.spec/", 1)[0] if "/.spec/" in path else "."
        text = content.decode("utf-8")
        head, _, body = text.partition("\n---\n")
        tests = []
        for line in head.split("\n"):
            if line.startswith("  - path: "):
                tests.append({"path": line[len("  - path: "):]})
            elif line.startswith("    covers: ["):
                tests[-1]["covers"] = line[len("    covers: ["):-1]
            elif line.startswith("    command: "):
                tests[-1]["command"] = line[len("    command: "):]
        if not tests:
            continue
        identifier = head.split("\nid: ", 1)[1].split("\n", 1)[0]
        statements = [
            line[3:].split("]", 1)[0]
            for line in body.split("\n")
            if multi_generator.STATEMENT.match(line)
        ]
        documents.setdefault(workspace, []).append(
            {"id": identifier, "statements": statements, "tests": tests}
        )
    return documents


def passed_binding_result(entries, digests):
    documents = binding_documents(entries)
    workspaces = []
    for workspace in sorted(documents, key=lambda path: ("" if path == "." else path)):
        workspace_id = "platform" if workspace == "." else workspace.rsplit("/", 1)[-1]
        target_results = []
        commands = []
        for document in documents[workspace]:
            target = f"{workspace_id}::{document['id']}"
            document_commands = [
                {
                    "bindingId": f"{workspace_id}::{entry['command']}",
                    "workspaceId": workspace_id,
                    "name": entry["command"],
                    "status": "passed",
                    "termination": "exit",
                    "cwd": ".",
                    "argv": ["/bin/true", entry["path"]],
                    "tests": [entry["path"]],
                    "covers": [f"{workspace_id}::{entry['covers']}"],
                    "exitCode": 0,
                    "timeoutSeconds": 300,
                    "stdoutExcerpt": "",
                    "stderrExcerpt": "",
                    "stdoutTruncated": False,
                    "stderrTruncated": False,
                    "durationMs": 0,
                }
                for entry in sorted(document["tests"], key=lambda item: item["command"])
            ]
            target_results.append({
                "target": target,
                "status": "passed",
                "contextDigest": digests[target],
                "statements": [f"{workspace_id}::{statement}" for statement in document["statements"]],
                "bindingRefs": [command["bindingId"] for command in document_commands],
                "diagnostics": [],
            })
            commands.extend(document_commands)
        workspaces.append({
            "id": workspace_id,
            "path": workspace,
            "status": "passed",
            "targetResults": target_results,
            "commands": commands,
            "durationMs": 0,
            "diagnostics": [],
        })
    return {
        "schemaVersion": "1.0",
        "operation": "verify",
        "scope": "all-workspaces",
        "status": "passed",
        "multiWorkspace": {"id": "platform", "path": "."},
        "workspaces": workspaces,
        "revision": {"commit": COMMIT, "dirty": False},
        "durationMs": 0,
        "diagnostics": [],
    }


def check_passed_result(result, dataset):
    dimensions = dataset["dimensions"]
    if result["scope"] != "all-workspaces" or result["status"] != "passed" or result["diagnostics"]:
        raise ValueError("境界内のケースは遮断も警告も持ちません")
    if len(result["workspaces"]) != dimensions["memberCount"] + 1:
        raise ValueError("メンバーの結果の件数がカタログと一致しません")
    if sum(entry["checkedDocumentCount"] for entry in result["workspaces"]) != dimensions["specFileCount"]:
        raise ValueError("検査した文書数の合計が仕様文書のファイル数と一致しません")
    if sum(entry["checkedStatementCount"] for entry in result["workspaces"]) != dimensions["statementCount"]:
        raise ValueError("検査した規範文数の合計が規範文数と一致しません")
    if any(entry["status"] != "passed" or entry["diagnostics"] for entry in result["workspaces"]):
        raise ValueError("境界内のケースは全ワークスペースが成功します")


def check_binding_result(result, dataset):
    dimensions = dataset["dimensions"]
    if result["scope"] != "all-workspaces" or result["status"] != "passed" or result["diagnostics"]:
        raise ValueError("境界内のケースは遮断も警告も持ちません")
    if len(result["workspaces"]) != dimensions["memberCount"] + 1:
        raise ValueError("メンバーの結果の件数がカタログと一致しません")
    executed = {command["bindingId"] for entry in result["workspaces"] for command in entry["commands"]}
    if len(executed) != dimensions["verifyBindingCount"]:
        raise ValueError("実行したテスト割当ての件数がデータセットと一致しません")
    referenced = {
        binding
        for entry in result["workspaces"]
        for target in entry["targetResults"]
        for binding in target["bindingRefs"]
    }
    if referenced != executed:
        raise ValueError("参照したテスト割当てと実行したテスト割当てが一致しません")
    for entry in result["workspaces"]:
        for command in entry["commands"]:
            if command["workspaceId"] != entry["id"] or command["status"] != "passed":
                raise ValueError("コマンド実体は所有ワークスペースへ置き、成功する必要があります")
        for target in entry["targetResults"]:
            if target["status"] != "passed" or target["contextDigest"] is None:
                raise ValueError("境界内のケースは全検証対象が成功しハッシュ値を持ちます")


# --- 単独 verify 上限（MULTI-041-*） -------------------------------------------------------


def single_verify_crosses(identifier):
    return SINGLE_VERIFY_CASES[identifier]["outcome"] in {"blocked", "argument"}


def single_verify_dataset_value(identifier):
    case = SINGLE_VERIFY_CASES[identifier]
    return case["bindings"] if case["dimension"] == "verifyBindingCount" else case["commands"]


def _single_result(status, target_results, commands, diagnostics):
    return {
        "schemaVersion": "1.0",
        "operation": "verify",
        "scope": "selected",
        "status": status,
        "workspace": {"id": "platform", "path": "."},
        "targetResults": target_results,
        "commands": commands,
        "revision": {"commit": COMMIT, "dirty": False},
        "durationMs": 0,
        "diagnostics": diagnostics,
    }


def single_verify_blocked_result(identifier):
    case = SINGLE_VERIFY_CASES[identifier]
    return _single_result("blocked", [], [], [limit_diagnostic(case["dimension"], LIMIT + 1)])


def _refining_documents(entries):
    documents = []
    for path, content in entries:
        if "/.spec/technical/" not in path:
            continue
        workspace_id = path.split("/.spec/", 1)[0].rsplit("/", 1)[-1]
        head = content.decode("utf-8").partition("\n---\n")[0]
        tests, refined = [], None
        for line in head.split("\n"):
            if line.startswith("  refines: ["):
                refined = line[len("  refines: ["):-1]
            elif line.startswith("  - path: "):
                tests.append({"path": line[len("  - path: "):]})
            elif line.startswith("    covers: ["):
                tests[-1]["covers"] = line[len("    covers: ["):-1].split(", ")
            elif line.startswith("    command: "):
                tests[-1]["command"] = line[len("    command: "):]
        documents.append({"workspace": workspace_id, "refines": refined, "tests": tests})
    return documents


def _requirements(entries):
    found = {}
    for path, content in entries:
        if not path.startswith(".spec/requirements/"):
            continue
        body = content.decode("utf-8").partition("\n---\n")[2]
        identifier = path.rsplit("/", 1)[-1][:-3]
        found[f"platform::{identifier}"] = [
            f"platform::{line[3:].split(']', 1)[0]}"
            for line in body.split("\n")
            if multi_generator.STATEMENT.match(line)
        ]
    return found


def _context_digests(entries, repository):
    loaded = multi_crosscheck.load_workspaces(repository)
    return {
        target: multi_crosscheck.digest(
            multi_crosscheck.canonical_bytes(multi_crosscheck.build(repository, target, loaded=loaded))
        )
        for target in _requirements(entries)
    }


def single_verify_passed_result(entries, digests):
    statements = _requirements(entries)
    documents = _refining_documents(entries)
    refs = {target: [] for target in statements}
    runs = {}
    for document in documents:
        target = document["refines"]
        for entry in document["tests"]:
            binding = f"{document['workspace']}::{entry['command']}"
            refs[target].append(binding)
            run = runs.setdefault(
                binding,
                {"workspace": document["workspace"], "name": entry["command"], "tests": set(), "covers": set()},
            )
            run["tests"].add(entry["path"])
            run["covers"].update(entry["covers"])
    target_results = [
        {
            "target": target,
            "status": "passed",
            "contextDigest": digests[target],
            "statements": sorted(statements[target]),
            "bindingRefs": sorted(set(refs[target])),
            "diagnostics": [],
        }
        for target in sorted(statements)
    ]
    commands = []
    for binding in sorted(runs, key=lambda value: (runs[value]["workspace"], runs[value]["name"])):
        run = runs[binding]
        tests = sorted(run["tests"])
        commands.append({
            "bindingId": binding,
            "workspaceId": run["workspace"],
            "name": run["name"],
            "status": "passed",
            "termination": "exit",
            "cwd": ".",
            "argv": ["/bin/true", *tests],
            "tests": tests,
            "covers": sorted(run["covers"]),
            "exitCode": 0,
            "timeoutSeconds": 300,
            "stdoutExcerpt": "",
            "stderrExcerpt": "",
            "stdoutTruncated": False,
            "stderrTruncated": False,
            "durationMs": 0,
        })
    return _single_result("passed", target_results, commands, [])


def single_verify_expected_body(identifier, entries, repository):
    outcome = SINGLE_VERIFY_CASES[identifier]["outcome"]
    if outcome == "argument":
        return None
    if outcome == "blocked":
        return single_verify_blocked_result(identifier)
    return single_verify_passed_result(entries, _context_digests(entries, repository))


def check_single_verify_passed_result(result, dataset):
    dimensions = dataset["dimensions"]
    if result["scope"] != "selected" or result["status"] != "passed" or result["diagnostics"]:
        raise ValueError("境界値のケースは遮断も警告も持ちません")
    executed = [command["bindingId"] for command in result["commands"]]
    if len(executed) != dimensions["verifyBindingCount"] or len(set(executed)) != len(executed):
        raise ValueError("実行したテスト割当ての件数がデータセットと一致しません")
    referenced = {binding for target in result["targetResults"] for binding in target["bindingRefs"]}
    if referenced != set(executed):
        raise ValueError("参照したテスト割当てと実行したテスト割当てが一致しません")
    if len(result["targetResults"]) != dimensions["statementCount"]:
        raise ValueError("検証対象の件数が規範文の件数と一致しません")
    for target in result["targetResults"]:
        if target["status"] != "passed" or target["contextDigest"] is None or not target["statements"]:
            raise ValueError("境界値のケースは全検証対象が成功しハッシュ値を持ちます")
    for command in result["commands"]:
        if command["status"] != "passed" or command["bindingId"].split("::")[0] != command["workspaceId"]:
            raise ValueError("コマンド実体は所有ワークスペースへ置き、成功する必要があります")


# --- 既定監査（縮小生成計画の照合） ---------------------------------------------------------


def _reduced_single_verify_profile(identifier):
    case = SINGLE_VERIFY_CASES[identifier]
    scaled = LIMIT // 100

    def shrink(value):
        return value - LIMIT + scaled if value > scaled else value

    return {"bindings": shrink(case["bindings"]), "commands": shrink(case["commands"]), "limit": scaled}


def validate_scaled(root=HERE, identifiers=None):
    """生成 fixture 全 28 件について、マニフェスト・データセット・縮小計画の決定論と次元計数を検証する。"""
    errors, prepared = [], []
    validators = {
        name: Draft202012Validator(json.loads(schema_path(root, name).read_text()))
        for name in ("manifest", "result", "side-effects")
    }
    for identifier, (dimension, value, crosses) in CASES.items():
        if identifiers is not None and identifier not in identifiers:
            continue
        fixture = root / "multi" / identifier
        try:
            manifest = json.loads((fixture / "manifest.json").read_text())
            dataset = json.loads((fixture / "dataset.json").read_text())
            effects = json.loads((fixture / "side-effects.json").read_text())
            validators["manifest"].validate(manifest)
            validators["side-effects"].validate(effects)
            if (fixture / "repo").exists() or (fixture / "expected").exists():
                raise ValueError("生成fixtureは`repo`と期待結果のファイルを持ちません")
            if "resultFile" in manifest["expect"] or "resultDigest" not in manifest["expect"]:
                raise ValueError("生成fixtureの期待結果はハッシュ値で固定します")
            if "stateDigest" not in effects or effects["policy"] != "read-only":
                raise ValueError("生成fixtureの副作用の期待値は状態のハッシュ値で固定します")
            if [
                dataset["schemaVersion"],
                dataset["fixtureId"],
                dataset["dimension"],
                dataset["value"],
                dataset["limit"],
                dataset["crosses"],
            ] != ["1.0", identifier, dimension, value, LIMITS[dimension], crosses]:
                raise ValueError("データセットのマニフェストの宣言がレビュー済みのケースと異なります")
            if set(dataset["dimensions"]) != set(multi_generator.DIMENSIONS):
                raise ValueError("データセットのマニフェストの次元が8つそろっていません")
            if dataset["dimensions"][dimension] != value:
                raise ValueError("データセットが狙った次元と異なります")
            companions = COMPANIONS.get(identifier, [])
            if dataset.get("companionDimensions", []) != companions:
                raise ValueError("同時に超過する次元の宣言がレビュー済みのケースと異なります")
            for name, observed in dataset["dimensions"].items():
                if name != dimension and observed > LIMITS[name] and name not in companions:
                    raise ValueError(f"{name}も上限を超えています")
            if crosses and manifest["expect"]["resultDigest"] != canonical_digest(blocked_result(identifier)):
                raise ValueError("完全結果がレビュー済みの期待値と異なります")
            reduced = multi_generator.reduced(dataset)
            first = multi_generator.emit(multi_generator.plan(reduced["dimension"], reduced["value"]))
            second = multi_generator.emit(multi_generator.plan(reduced["dimension"], reduced["value"]))
            if first != second or tree_digest_bytes(first) != tree_digest_bytes(second):
                raise ValueError("縮小した生成計画の生成が2回で一致しません")
            counted = multi_generator.count(first)
            if counted[dimension] != reduced["value"]:
                raise ValueError("縮小した生成計画の計数が計画の値と異なります")
            if (counted[dimension] > reduced["limit"]) != crosses:
                raise ValueError("縮小した生成計画が越える側と越えない側を保っていません")
            if len(multi_generator.workspace_counts(first)) != counted["memberCount"] + 1:
                raise ValueError("生成したワークスペース数がカタログと一致しません")
            prepared.append(identifier)
        except (OSError, ValueError, KeyError, TypeError, IndexError, ValidationError, subprocess.SubprocessError) as error:
            errors.append(f"{identifier}: {str(error).split(chr(10))[0]}")

    for identifier, case in SINGLE_VERIFY_CASES.items():
        if identifiers is not None and identifier not in identifiers:
            continue
        fixture = root / "multi" / identifier
        try:
            manifest = json.loads((fixture / "manifest.json").read_text())
            dataset = json.loads((fixture / "dataset.json").read_text())
            effects = json.loads((fixture / "side-effects.json").read_text())
            validators["manifest"].validate(manifest)
            validators["side-effects"].validate(effects)
            if (fixture / "repo").exists() or (fixture / "expected").exists():
                raise ValueError("生成fixtureは`repo`と期待結果のファイルを持ちません")
            if "resultFile" in manifest["expect"]:
                raise ValueError("生成fixtureの期待結果はハッシュ値で固定します")
            if "stateDigest" not in effects or effects["policy"] != "read-only":
                raise ValueError("生成fixtureの副作用の期待値は状態のハッシュ値で固定します")
            if set(dataset["dimensions"]) != set(multi_generator.DIMENSIONS):
                raise ValueError("データセットのマニフェストの次元が8つそろっていません")
            if (
                dataset["dimensions"]["verifyBindingCount"] != case["bindings"]
                or dataset["dimensions"]["commandDefinitionCount"] != case["commands"]
            ):
                raise ValueError("データセットがテスト割当て数とコマンド定義数を宣言どおりに持ちません")
            if case["outcome"] == "blocked":
                result = single_verify_blocked_result(identifier)
                validators["result"].validate(result)
                if manifest["expect"]["resultDigest"] != canonical_digest(result):
                    raise ValueError("完全結果がレビュー済みの期待値と異なります")
            if case["outcome"] == "argument":
                cli_output = json.loads((fixture / "cli-output.json").read_text())
                if cli_output.get("exitCode") != 4:
                    raise ValueError("標準エラーの期待値が終了コード4ではありません")
            elif (fixture / "cli-output.json").exists():
                raise ValueError("結果を返すfixtureは`cli-output.json`を持ちません")
            reduced = _reduced_single_verify_profile(identifier)
            first = multi_generator.emit(
                multi_generator.single_verify_plan(reduced["bindings"], reduced["commands"], case["dimension"])
            )
            second = multi_generator.emit(
                multi_generator.single_verify_plan(reduced["bindings"], reduced["commands"], case["dimension"])
            )
            if first != second or tree_digest_bytes(first) != tree_digest_bytes(second):
                raise ValueError("縮小した生成計画の生成が2回で一致しません")
            counted = multi_generator.count(first)
            if (
                counted["verifyBindingCount"] != reduced["bindings"]
                or counted["commandDefinitionCount"] != reduced["commands"]
            ):
                raise ValueError("縮小した生成計画の計数が計画の値と異なります")
            if (counted[case["dimension"]] > reduced["limit"]) != single_verify_crosses(identifier):
                raise ValueError("縮小した生成計画が越える側と越えない側を保っていません")
            with tempfile.TemporaryDirectory(prefix="bitz-single-verify-reduced-") as temporary:
                repository = Path(temporary)
                write_generated(first, repository)
                reduced_result = single_verify_passed_result(first, _context_digests(first, repository))
            check_single_verify_passed_result(reduced_result, {"dimensions": counted})
            prepared.append(identifier)
        except (OSError, ValueError, KeyError, TypeError, IndexError, ValidationError, subprocess.SubprocessError) as error:
            errors.append(f"{identifier}: {str(error).split(chr(10))[0]}")

    return {
        "prepared": sorted(prepared),
        "generated_profiles": "reduced",
        "core_execution": "Not run",
        "status": "Passed" if not errors else "Failed",
        "errors": sorted(errors),
    }
