#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""bitz-sdd の受入れの fixture を、実際の CLI で実行して期待値と比べる。

契約は plugins/bitz-sdd/spec/03_fixtureの形式.md §3 と §4 による。パスの検査、準備の Git、書き換えの観測は、Core の適合 fixture と
同じ関数（fixtures/core/conformance/harness.py）を使う（同 §1）。段の操作の手順は Core と形が違うので、ここで持つ。

実行の例:
    uv run fixtures/bitz-sdd/run_fixtures.py --jobs 6
    uv run fixtures/bitz-sdd/run_fixtures.py --only PASS-001
    uv run fixtures/bitz-sdd/run_fixtures.py --core-status

--core-status は CLI を起動しない補助の確認である。lint、plan status、plan next、plan pass の fixture では、最後の作業ツリーで、Core の
`check --full --format json`（args の --base があれば同じ --base を加える）だけを実行し、Core の status を一覧にする。
EXT-CORE-CHECK-FAILED を期待する fixture では Core が通過状態でないこと、期待しない fixture では通過状態であることを確かめる。
scope の fixture でも同じことを確かめるが、scope は Core の check に --base を渡さない（14_scope §1 の1）ので、--base を加えない。
record verify の fixture では、TASK ごとに Core の `verify` を実行し、期待する記録の status、終了コード、revision が、Core の結果と合い、
failed なら commands に failed の項目があること（09_write_commands §3.4 の4）を確かめる。--plan の fixture では、期待する結果の TASK を実行する。
links と graph の fixture では、Core の `index --format json` を実行し、EXT-CORE-INDEX-FAILED を期待する fixture では索引が通過状態でないこと、
期待しない fixture では通過状態であること（11_links §2.1 の2）を確かめる。
"""

from __future__ import annotations

import argparse
import ast
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[2]
if str(REPO / "fixtures" / "core") not in sys.path:
    sys.path.append(str(REPO / "fixtures" / "core"))
from conformance import harness  # noqa: E402

FIXTURES = REPO / "fixtures" / "bitz-sdd" / "cases"
SCHEMAS = REPO / "plugins" / "bitz-sdd" / "schemas"
RECORD_SCHEMA = REPO / "plugins" / "bitz-quality" / "schemas" / "core-observation.schema.json"
DEFAULT_CLI = f"uv run --project {REPO / 'plugins' / 'bitz-sdd'} bitz-sdd"
DEFAULT_CORE = f"uv run --project {REPO / 'plugins' / 'bitz-core'} bitz"
AUTHOR_NAME = "bitz-sdd-fixture"
AUTHOR_EMAIL = "fixture@example.invalid"
INITIAL_BRANCH = "master"  # Git の版で既定の名前が変わっても、ids の place.name（17_ids §3）を期待値に書けるように固定する
TIMEOUT_SECONDS = 600
COMMIT_PLACEHOLDER = re.compile(r"\{\{commit:([1-9][0-9]*)\}\}")  # 03 §2 のコミットの ID の差し込み
TOOL_VERSION_PLACEHOLDER = "{{toolVersion}}"  # 03 §4 の版プレースホルダ
CLI_VERSION_PATTERN = re.compile(r"bitz-sdd ((?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*))\r?\n?")


def parse_cli_version(stdout: str) -> str:
    """`bitz-sdd --version` の標準出力（01 §3）から厳密な semver 版文字列を抽出する。"""
    match = CLI_VERSION_PATTERN.fullmatch(stdout)
    if match is None:
        raise ValueError(f"CLI の --version 出力の形式が不正である: {stdout!r}")
    return match.group(1)


def substitute_tool_version(expected: dict, tool_version: str) -> dict:
    """expected['result']['toolVersion'] の {{toolVersion}} を版文字列へ差し込んだ写しを返す（03 §3・§4）。"""
    result = expected.get("result")
    if isinstance(result, dict) and result.get("toolVersion") == TOOL_VERSION_PLACEHOLDER:
        return expected | {"result": result | {"toolVersion": tool_version}}
    return expected


def fetch_cli_version(cli_argv: str) -> str:
    """`--cli --version` を 1 回実行し、検証済みの版文字列を返す（03 §3 の4）。"""
    try:
        result = subprocess.run(
            cli_argv.split() + ["--version"],
            capture_output=True,
            text=True,
            timeout=TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"CLI を起動できない: {error}") from error
    if result.returncode != 0:
        detail = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"CLI の --version が終了コード {result.returncode} で失敗した: {detail}")
    try:
        return parse_cli_version(result.stdout)
    except ValueError as error:
        raise RuntimeError(str(error)) from error


def substitute(text: str, commits: dict[int, str]) -> str:
    """{{commit:N}} を、N 番目の段のコミットの ID に置き換える。"""

    def commit_id(match: re.Match[str]) -> str:
        number = int(match.group(1))
        if number not in commits:
            raise ValueError(f"{match.group(0)} の段のコミットがない")
        return commits[number]

    return COMMIT_PLACEHOLDER.sub(commit_id, text)


def load_fixture(directory: Path) -> tuple[dict, dict]:
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    expected = json.loads((directory / "expected.json").read_text(encoding="utf-8"))
    return manifest, expected


def list_fixture_ids() -> list[str]:
    return sorted(p.name for p in FIXTURES.iterdir() if p.is_dir())


def uv_environment() -> dict[str, str]:
    """uv の環境変数を引き継ぐ。HOME を変えても uv のキャッシュと Python を使い直せるよう、未設定なら今の場所を渡す。"""
    env = {k: v for k, v in os.environ.items() if k.startswith("UV_")}
    if "UV_CACHE_DIR" not in env:
        result = subprocess.run(["uv", "cache", "dir"], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            env["UV_CACHE_DIR"] = result.stdout.strip()
    if "UV_PYTHON_INSTALL_DIR" not in env:
        result = subprocess.run(["uv", "python", "dir"], capture_output=True, text=True)
        if result.returncode == 0 and result.stdout.strip():
            env["UV_PYTHON_INSTALL_DIR"] = result.stdout.strip()
    return env


UV_ENV: dict[str, str] | None = None


def base_environment(tmp: Path) -> dict[str, str]:
    global UV_ENV
    if UV_ENV is None:
        UV_ENV = uv_environment()
    env = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "TZ": "UTC",
        "LANG": "C.UTF-8",
        "HOME": str(tmp / "home"),
        "GIT_CONFIG_GLOBAL": "/dev/null",
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_CEILING_DIRECTORIES": str(tmp),
    }
    env.update(UV_ENV)
    return env


def git(work: Path, *args: str, date: str | None = None) -> bytes:
    """準備の Git。作者、記録者、日時だけを fixture の値にして、共通の関数で起動する（03 §3 の2と3）。"""
    environment = {"GIT_CEILING_DIRECTORIES": str(work.parent)}
    if date is not None:
        environment |= {
            "GIT_AUTHOR_NAME": AUTHOR_NAME, "GIT_AUTHOR_EMAIL": AUTHOR_EMAIL, "GIT_AUTHOR_DATE": date,
            "GIT_COMMITTER_NAME": AUTHOR_NAME, "GIT_COMMITTER_EMAIL": AUTHOR_EMAIL, "GIT_COMMITTER_DATE": date,
        }
    try:
        return harness.git(work, *args, environment=environment)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(f"git {' '.join(args)} が失敗した: {error.stderr.decode('utf-8', 'replace')}") from error


def apply_overlay(source: Path, work: Path, commits: dict[int, str]) -> set[str]:
    """段のファイルを作業ツリーへ重ね、書いたファイルの相対パスを返す。"""
    written: set[str] = set()
    for path in sorted(source.rglob("*")):
        relative = substitute(path.relative_to(source).as_posix(), commits)
        target = harness.safe_path(work, relative)
        if path.is_symlink():
            raise ValueError(f"overlay にシンボリックリンクを置かない（symlinks を使う）: {path}")
        if path.is_dir():
            target.mkdir(parents=True, exist_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_symlink() or target.exists():
            target.unlink()
        content = path.read_bytes()
        if b"{{commit:" in content:
            try:
                content = substitute(content.decode("utf-8"), commits).encode("utf-8")
            except UnicodeDecodeError:
                pass  # UTF-8 として読めないファイルは置き換えない（03 §2）
        target.write_bytes(content)
        written.add(relative)
    return written


def apply_step(directory: Path, step: dict, work: Path, commits: dict[int, str]) -> set[str]:
    """1つの段の操作を、03 §2 の順に行い、書いたか消したファイルの相対パスを返す。"""
    touched: set[str] = set()
    if "overlay" in step:
        touched |= apply_overlay(directory / step["overlay"], work, commits)
    for item in step.get("delete", []):
        relative = substitute(item, commits)
        target = harness.safe_path(work, relative)
        if target.is_dir() and not target.is_symlink():
            target.rmdir()  # 中のファイルを消して空になったディレクトリを消す（空でなければ失敗する）
        else:
            target.unlink()
        touched.add(relative)
    for item in step.get("generate", []):
        target = harness.safe_path(work, item["path"])
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"A" * item["bytes"])
        touched.add(item["path"])
    for item in step.get("symlinks", []):
        relative = substitute(item["path"], commits)
        target = harness.safe_path(work, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.is_dir() and not target.is_symlink():
            target.rmdir()  # 前の段で中のファイルを消して空になったディレクトリを、リンクに替える（空でなければ失敗する）
        os.symlink(substitute(item["target"], commits), target)
        touched.add(relative)
    return touched


def prepare(directory: Path, manifest: dict, tmp: Path, commits: dict[int, str] | None = None) -> Path:
    """一時ディレクトリの中に作業ツリーを作り、段をすべて行う（03 §3 の1〜3）。作業ツリーのルートを返す。

    commits を渡すと、段の番号からコミットの ID への対応を書き込む（期待値の {{commit:N}} の置き換えに使う）。
    """
    commits = {} if commits is None else commits
    work = tmp / "work"
    work.mkdir()
    (tmp / "home").mkdir()
    if manifest["git"]:
        git(work, "-c", f"init.defaultBranch={INITIAL_BRANCH}", "init", "-q")
    for number, step in enumerate(manifest["steps"], start=1):
        touched = apply_step(directory, step, work, commits)
        date = step.get("commitDate")
        if (date is not None or step.get("stage")) and not manifest["git"]:
            raise ValueError("git: false で commitDate と stage は使えない")
        if date is not None and step.get("stage"):
            raise ValueError("commitDate と stage は一緒に使えない")
        if step.get("stage"):
            stage_changes(work, touched)
        if date is not None:
            stage_changes(work)
            git(work, "commit", "-q", "--allow-empty", "--no-verify", "-m", f"step {number}", date=date)
            commits[number] = git(work, "rev-parse", "HEAD").decode("ascii").strip()
    return work


def substitute_commits(value, commits: dict[int, str]):
    """JSON の値の中の {{commit:N}} を置き換えた写し。"""
    return json.loads(substitute(json.dumps(value, ensure_ascii=False), commits))


def prepare_expected(directory: Path, manifest: dict, expected: dict, tmp: Path) -> tuple[Path, dict, dict]:
    """作業ツリーを作り、args と期待値の {{commit:N}} を置き換えた manifest と expected を、合わせて返す（03 §2）。"""
    commits: dict[int, str] = {}
    work = prepare(directory, manifest, tmp, commits)
    return work, manifest | {"args": substitute_commits(manifest["args"], commits)}, substitute_commits(expected, commits)


def stage_changes(work: Path, only: set[str] | None = None) -> None:
    """変更されたパスを個別に指定してステージする（git add -A を使わない）。only があれば、その中のパスだけにする。"""
    status = git(work, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")
    paths = [os.fsdecode(entry[3:]) for entry in status.split(b"\0") if entry]
    if only is not None:
        paths = [path for path in paths if path in only]
    if paths:
        git(work, "--literal-pathspecs", "add", "--", *paths)


def cli_environment(tmp: Path, manifest: dict, core_argv: str, hash_seed: str | None) -> dict[str, str]:
    env = base_environment(tmp)
    if manifest.get("core", "real") == "real":
        env["BITZ_SDD_CORE"] = core_argv
    else:
        env["BITZ_SDD_CORE"] = str(tmp / "no-such-core" / "bitz")
    if hash_seed is not None:
        env["PYTHONHASHSEED"] = hash_seed
    return env


RESULT_SCHEMAS = {  # 03 §4: operation ごとの結果のスキーマ
    "lint": "lint-result.schema.json",
    "report-stale": "report-stale.schema.json",
    "report-overdue": "report-overdue.schema.json",
    "plan-status": "plan-status.schema.json",
    "plan-next": "plan-status.schema.json#/$defs/planNext",
    "record-verify": "write-result.schema.json#/$defs/recordVerify",
    "journal-add": "write-result.schema.json#/$defs/journalAdd",
    "plan-new": "write-result.schema.json#/$defs/planNew",
    "plan-pass": "plan-pass-result.schema.json",
    "links": "links-result.schema.json",
    "graph": "graph-result.schema.json",
    "doc-build": "doc-build-result.schema.json",
    "scope": "scope-result.schema.json",
    "task-done": "task-done-result.schema.json",
    "ids-next": "ids-result.schema.json#/$defs/idsNext",
    "ids-check": "ids-result.schema.json#/$defs/idsCheck",
}
REFERENCED_SCHEMAS = ("plan-frontmatter.schema.json", "doc-config.schema.json", "doc-manifest.schema.json")  # 結果のスキーマが参照する、ほかのスキーマ
# 09_write_commands §3.5: 記録のキーの順と、値が決まっているキー
RECORD_KEYS = ("operation", "status", "exitCode", "source", "sha256", "subjectCommit", "role", "roleReason", "argv", "cwd", "rawResult", "stderr")
RECORD_FIXED = {
    "operation": "verify",
    "source": "stdout",
    "role": "current_gate",
    "roleReason": "bitz-sdd record verify が subjectCommit の作業ツリーで実行した結果",
    "cwd": ".",
}


def load_result_schemas() -> dict[str, dict]:
    names = {ref.partition("#")[0] for ref in RESULT_SCHEMAS.values()} | set(REFERENCED_SCHEMAS)
    return {name: json.loads((SCHEMAS / name).read_text(encoding="utf-8")) for name in sorted(names)}


def schema_validator(operation: str):
    import jsonschema
    from referencing import Registry, Resource

    schemas = load_result_schemas()
    registry = Registry().with_resources([(name, Resource.from_contents(body)) for name, body in schemas.items()])
    return jsonschema.Draft202012Validator({"$ref": RESULT_SCHEMAS[operation]}, registry=registry)


def result_conditions(result: dict) -> list[dict]:
    """reasons を持つ、plan-status の phases[].conditions[] と plan-pass の phase.conditions[]（03 §4）。"""
    phases = {"plan-status": result.get("phases"), "plan-pass": [result.get("phase")]}.get(result.get("operation"))
    lists = [phase.get("conditions") for phase in phases or [] if isinstance(phase, dict)]
    return [condition for conditions in lists for condition in conditions or [] if isinstance(condition, dict)]


def strip_wording(result: dict) -> dict:
    """比べない文言（diagnostics[].message、conditions[].reasons、task-done の tasks[].message・coreDiagnostics の自然文）を除く（03 §4、16 §5）。"""
    stripped = json.loads(json.dumps(result))
    for diagnostic in stripped.get("diagnostics") or []:
        if isinstance(diagnostic, dict):
            diagnostic.pop("message", None)
    for condition in result_conditions(stripped):
        condition.pop("reasons", None)
    if stripped.get("operation") == "task-done":
        for task in stripped.get("tasks") or []:
            if isinstance(task, dict):
                task.pop("message", None)
                for core_diag in task.get("coreDiagnostics") or []:
                    if isinstance(core_diag, dict):
                        core_diag.pop("summary", None)
                        core_diag.pop("suggestedAction", None)
    return stripped


def task_done_matches(expected_result: dict, actual_stripped: dict) -> list[str]:
    """task-done の結果を比べる。tasks[].coreDiagnostics は配列長と期待値に書いたキーだけを部分一致で比べ、ほかは完全に比べる。"""
    exp_copy = json.loads(json.dumps(expected_result))
    act_copy = json.loads(json.dumps(actual_stripped))
    exp_tasks = exp_copy.get("tasks")
    act_tasks = act_copy.get("tasks")
    diag_problems: list[str] = []
    if isinstance(exp_tasks, list) and isinstance(act_tasks, list) and len(exp_tasks) == len(act_tasks):
        for index, (exp_task, act_task) in enumerate(zip(exp_tasks, act_tasks, strict=True)):
            if isinstance(exp_task, dict) and isinstance(act_task, dict) and "coreDiagnostics" in exp_task and "coreDiagnostics" in act_task:
                exp_diags = exp_task.pop("coreDiagnostics")
                act_diags = act_task.pop("coreDiagnostics")
                if not isinstance(exp_diags, list) or not isinstance(act_diags, list) or len(exp_diags) != len(act_diags):
                    diag_problems.append(
                        f"tasks[{index}].coreDiagnostics の件数が一致しない:\n  期待: "
                        + json.dumps(exp_diags, ensure_ascii=False)
                        + "\n  実際: "
                        + json.dumps(act_diags, ensure_ascii=False)
                    )
                else:
                    for d_index, (exp_d, act_d) in enumerate(zip(exp_diags, act_diags, strict=True)):
                        diag_problems += partial_differences(exp_d, act_d, f"tasks[{index}].coreDiagnostics[{d_index}]")
    problems: list[str] = []
    if act_copy != exp_copy:
        problems.append(
            "結果が一致しない:\n  期待: "
            + json.dumps(expected_result, ensure_ascii=False)
            + "\n  実際: "
            + json.dumps(actual_stripped, ensure_ascii=False)
        )
    return problems + diag_problems


def compare(expected: dict, exit_code: int, stdout: bytes, stderr: bytes, *, tool_version: str | None = None) -> list[str]:
    if tool_version is not None:
        expected = substitute_tool_version(expected, tool_version)
    problems: list[str] = []
    if exit_code != expected["exitCode"]:
        problems.append(f"終了コード: 期待 {expected['exitCode']}、実際 {exit_code}")
    kind = expected["stdout"]
    if kind == "empty":
        if stdout != b"":
            problems.append(f"標準出力が空でない: {stdout[:200]!r}")
    elif kind == "text":
        if not stdout.strip():
            problems.append("標準出力が空である（text を期待）")
        elif "text" in expected and stdout != expected["text"].encode("utf-8"):
            problems.append(f"標準出力が text と一致しない:\n  期待: {expected['text'].encode('utf-8')!r}\n  実際: {stdout!r}")
    else:
        try:
            actual = json.loads(stdout.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            problems.append(f"標準出力を JSON として読めない: {error}: {stdout[:300]!r}")
            actual = None
        if actual is not None:
            operation = actual.get("operation") if isinstance(actual, dict) else None
            if operation not in RESULT_SCHEMAS:
                problems.append(f"operation が {'、'.join(RESULT_SCHEMAS)} のどれでもない: {operation!r}")
            else:
                errors = sorted(schema_validator(operation).iter_errors(actual), key=lambda e: list(e.path))
                for error in errors[:5]:
                    problems.append(f"スキーマに合わない: {list(error.path)}: {error.message}")
            if isinstance(actual, dict):
                stripped = strip_wording(actual)
                if operation == "task-done" and isinstance(expected.get("result"), dict):
                    problems += task_done_matches(expected["result"], stripped)
                elif stripped != expected["result"]:
                    problems.append(
                        "結果が一致しない:\n  期待: "
                        + json.dumps(expected["result"], ensure_ascii=False)
                        + "\n  実際: "
                        + json.dumps(stripped, ensure_ascii=False)
                    )
    if expected.get("stderr") == "nonempty" and not stderr.strip():
        problems.append("標準エラー出力が空である")
    return problems


def observe(work: Path, manifest: dict) -> dict:
    """書き換えの検査（03 §3 の6）の観測。作業ツリー、Git の状態とインデックス、HOME を見る。"""
    return harness.observe(work, {"home": work.parent / "home"}, use_git=manifest["git"])


def partial_differences(expected: object, actual: object, where: str) -> list[str]:
    """オブジェクトは書いたキーだけを入れ子の中も比べ、配列は件数を合わせて要素ごとに比べる（03 §4.1 の record の2）。"""
    if isinstance(expected, dict) and isinstance(actual, dict):
        problems = [f"{where}.{key} がない" for key in expected if key not in actual]
        return problems + [line for key in expected if key in actual for line in partial_differences(expected[key], actual[key], f"{where}.{key}")]
    if isinstance(expected, list) and isinstance(actual, list) and len(expected) == len(actual):
        return [line for i, (e, a) in enumerate(zip(expected, actual, strict=True)) for line in partial_differences(e, a, f"{where}[{i}]")]
    if type(expected) is not type(actual) or expected != actual:  # True と 1 を区別する
        return [f"{where}: 期待 {json.dumps(expected, ensure_ascii=False)}、実際 {json.dumps(actual, ensure_ascii=False)}"]
    return []


def record_differences(expected: dict, content: bytes) -> list[str]:
    """verify の記録を、03 §4.1 の record の比べ方で比べる。"""
    import jsonschema

    try:
        value = json.loads(content.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        return [f"記録を JSON として読めない: {error}"]
    if not isinstance(value, dict):
        return ["記録が JSON のオブジェクトでない"]
    validator = jsonschema.Draft202012Validator(json.loads(RECORD_SCHEMA.read_text(encoding="utf-8")))
    problems = [f"記録がスキーマに合わない: {list(e.path)}: {e.message}" for e in sorted(validator.iter_errors(value), key=lambda e: list(e.path))[:5]]
    if tuple(value) != RECORD_KEYS:
        problems.append(f"記録のキーの順が違う: {list(value)}")
    if (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode("utf-8") != content:
        problems.append("記録の整形が違う（2文字の字下げ、ASCII でない文字をそのまま、末尾に LF が1つ）")
    return problems + partial_differences(RECORD_FIXED | expected, value, "記録")


def status_codes(status: str) -> dict[str, str]:
    """観測した `git status --porcelain=v1` を、パスから2文字の状態への対応にする。"""
    codes = {}
    for line in status.splitlines():
        path = line[3:]
        if path.startswith('"'):  # Git は ASCII でない名前などを、C の文字列の形で引用符に入れる
            path = os.fsdecode(ast.literal_eval("b" + path))
        codes[path] = line[:2]
    return codes


def explained_status(before: dict, after: dict, paths: set[str], deleted_paths: set[str] | None = None) -> bool:
    """Git の状態の違いが、期待する変更で説明できるか（03 §3 の6）。インデックスは変わってはいけない。"""
    if before is None or after is None:
        return before == after
    if before["index"] != after["index"]:
        return False
    deleted = deleted_paths or set()
    old, new = status_codes(before["status"]), status_codes(after["status"])
    for path in old.keys() | new.keys():
        b, a = old.get(path), new.get(path)
        if a == b:
            continue
        staged = " " if b in (None, "??") else b[0]
        allowed_wt = " MD" if path in deleted else " M"
        if path not in paths or (a is None and staged != " ") or (a not in (None, "??") and (a[0] != staged or a[1] not in allowed_wt)):
            return False
    return True


def doc_generated_marker() -> str:
    """生成 Markdown の先頭生成マーカー（doc-config.schema.json の $defs/rules）。"""
    return load_result_schemas()["doc-config.schema.json"]["$defs"]["rules"]["const"]["generatedMarker"]


def generated_markdown_differences(content: bytes) -> list[str]:
    """text を省いた doc build 生成 Markdown の規範要件（UTF-8、LF、末尾改行、先頭生成マーカー。13 §1.2・§3）を確かめる。"""
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as error:
        return [f"UTF-8 として読めない: {error}"]
    if text.startswith("\ufeff"):
        return ["BOM が付いている"]
    if "\r" in text:
        return ["改行が LF でない（CR を含む）"]
    if not text.endswith("\n"):
        return ["末尾に改行がない"]
    first_line = text.split("\n", 1)[0]
    marker = doc_generated_marker()
    if first_line != marker:
        return [f"1行目が先頭生成マーカー {marker!r} でない: {first_line!r}"]
    return []


def compare_files(expected: list[dict], before: dict, after: dict, work: Path) -> tuple[list[str], list[str]]:
    """作業ツリーの違いを files と比べる（03 §4.1、13 §3）。files との食い違いと、files にない変更のパスを返す。"""
    problems: list[str] = []
    paths = {item["path"] for item in expected}
    created_or_modified = {item["path"] for item in expected if item["change"] != "deleted"}
    deleted = {item["path"] for item in expected if item["change"] == "deleted"}
    parents = {parent.as_posix() for path in created_or_modified for parent in Path(path).parents}
    deleted_parents = {parent.as_posix() for path in deleted for parent in Path(path).parents}
    for item in expected:
        path, change = item["path"], item["change"]
        old, new = before.get(path), after.get(path)
        if change == "deleted":
            if old is None:
                problems.append(f"files の {path} が実行の前にない（期待 deleted）")
            elif new is not None:
                problems.append(f"files の {path} が消えていない（期待 deleted）")
            continue
        if new is None or new == old:
            problems.append(f"files の {path} が{'ない' if new is None else '変わっていない'}（期待 {change}）")
            continue
        if new["kind"] != "file" or new["executable"]:
            problems.append(f"files の {path} が、実行の権限のない通常のファイルでない: {new}")
            continue
        if change != ("created" if old is None else "modified"):
            problems.append(f"files の {path} の変更が {change} でない（実行の前に{'なかった' if old is None else 'あった'}）")
        if old is not None and (old["kind"] != "file" or old["executable"]):
            problems.append(f"files の {path} の種類か権限が変わった: {old}")
        content = (work / path).read_bytes()
        if "record" in item:
            problems += [f"files の {path}: {line}" for line in record_differences(item["record"], content)]
        elif "text" in item:
            if content != item["text"].encode("utf-8"):
                problems.append(f"files の {path} の中身が違う:\n  期待: {item['text'].encode('utf-8')!r}\n  実際: {content!r}")
        else:
            problems += [f"files の {path}: {line}" for line in generated_markdown_differences(content)]
    unexpected = [
        path
        for path in harness.differences(before, after)
        if path not in paths
        and not (path in parents and path not in before and after[path]["kind"] == "directory")
        and not (path in deleted_parents and path in before and before[path]["kind"] == "directory" and path not in after)
    ]
    return problems, unexpected


def describe_changes(before: dict, after: dict, files: list[dict], work: Path) -> list[str]:
    """書き換えの検査（03 §3 の6）。files がなければ、どこも変わらないことを求める。"""
    problems, unexpected = compare_files(files, before["repository"], after["repository"], work)
    for name in harness.compare_state(before, after):
        if name == "repository":
            if unexpected:
                problems.append("CLI が作業ツリーを書き換えた（03 §3 の6）: " + "、".join(unexpected[:10]))
        elif name == "git":
            deleted_paths = {item["path"] for item in files if item.get("change") == "deleted"}
            if not explained_status(before["git"], after["git"], {item["path"] for item in files}, deleted_paths):
                problems.append("CLI がGit の状態かインデックスを書き換えた（03 §3 の6）")
        else:
            problems.append("CLI がHOMEを書き換えた（03 §3 の6）: " + "、".join(harness.differences(before[name], after[name])[:10]))
    return problems


def run_one(
    directory: Path,
    cli_argv: str,
    core_argv: str,
    hash_seed: str | None = None,
    *,
    tool_version: str | None = None,
) -> tuple[str, list[str]]:
    tmp = Path(tempfile.mkdtemp(prefix="bitz-sdd-fixture-"))
    try:
        manifest, expected = load_fixture(directory)
        work, manifest, expected = prepare_expected(directory, manifest, expected, tmp)
        resolved_version = tool_version
        if (
            resolved_version is None
            and isinstance(expected.get("result"), dict)
            and expected["result"].get("toolVersion") == TOOL_VERSION_PLACEHOLDER
        ):
            try:
                resolved_version = fetch_cli_version(cli_argv)
            except RuntimeError as error:
                return directory.name, [str(error)]
        if resolved_version is not None:
            expected = substitute_tool_version(expected, resolved_version)
        env = cli_environment(tmp, manifest, core_argv, hash_seed)
        before = observe(work, manifest)
        try:
            result = subprocess.run(
                cli_argv.split() + manifest["args"],
                cwd=work / manifest.get("workspace", "."),
                env=env,
                capture_output=True,
                timeout=TIMEOUT_SECONDS,
            )
        except FileNotFoundError as error:
            return directory.name, [f"CLI を起動できない: {error}"]
        changes = describe_changes(before, observe(work, manifest), expected.get("files", []), work)
        problems = compare(expected, result.returncode, result.stdout, result.stderr) + changes
        if problems and result.stderr:
            problems.append("標準エラー出力: " + result.stderr.decode("utf-8", "replace")[-1500:])
        return directory.name, problems
    except Exception as error:  # 準備の失敗も一致しない fixture として報告する
        return directory.name, [f"準備または実行に失敗した: {error!r}"]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def core_verify_status(args: list[str], expected: dict, run) -> str:
    """record verify の fixture の前提（Core の verify の結果と、期待する記録）を確かめる。

    --plan があれば、期待する記録の TASK を実行する。どの TASK を選ぶかは plan_reference.py が確かめる。
    """
    records = {item["record"]["argv"][2]: item["record"] for item in expected.get("files", []) if "record" in item}
    tasks = {arg for arg in args if arg.startswith("TASK-")} | records.keys()
    if "--plan" in args and not tasks:
        return "OK 確かめる TASK がない"
    extra = ["--timeout", args[args.index("--timeout") + 1]] if "--timeout" in args else []
    lines, matched = [], True
    for task in sorted(tasks):
        code, data = run(["verify", task, "--format", "json", *extra])
        status, revision = data.get("status"), data.get("revision")
        failed = sum(command.get("status") == "failed" for command in data.get("commands", []))
        lines.append(f"{task} exit={code} status={status} dirty={(revision or {}).get('dirty')} failed の試験={failed}")
        if task in records:
            record = records[task]
            matched &= (status, code) == (record["status"], record["exitCode"]) and revision == {"commit": record["subjectCommit"], "dirty": False}
            matched &= status != "failed" or failed > 0
    return f"{'OK' if matched else 'MISMATCH'} {'、'.join(lines)}"


def index_status(data: dict, *, all_workspaces: bool = False) -> tuple[bool, str]:
    """Core の索引の結果を、11_links §2.1・13_doc_build §7.2 で確かめる。通過したかと、表示する要約を返す。"""
    documents = data.get("documents")
    workspaces = data.get("workspaces") or []
    readable = data.get("operation") == "index" and data.get("schemaVersion") == "1.1"
    scope_ok = (data.get("scope") == "all-workspaces" and len(workspaces) >= 2) if all_workspaces else (data.get("scope") == "workspace" and len(workspaces) == 1)
    passing = (
        readable
        and data.get("status") in ("passed", "passed_with_warnings")
        and isinstance(documents, list)
        and scope_ok
        and data.get("documentCount") == len(documents)
    )
    codes = sorted({d.get("code") for d in data.get("diagnostics", []) if isinstance(d, dict)}, key=str)
    return passing, f"readable={readable} status={data.get('status')} scope={data.get('scope')} documentCount={data.get('documentCount')} codes={','.join(map(str, codes))}"


def core_status_one(directory: Path, core_argv: str) -> tuple[str, str]:
    fixture_id = directory.name
    manifest, expected = load_fixture(directory)
    args = manifest["args"]
    command = " ".join(args[: 1 if args[:1] in (["lint"], ["links"], ["graph"], ["scope"]) else 2])
    if command not in ("lint", "plan status", "plan next", "plan pass", "record verify", "links", "graph", "doc build", "scope") or manifest.get("core", "real") != "real" or expected["stdout"] != "json":
        return fixture_id, "対象外（Core を呼ぶコマンドの JSON で、Core が real の fixture だけを見る）"
    diagnostics = expected["result"]["diagnostics"]
    codes = {d["code"] for d in diagnostics}
    stopped_before = {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-CORE-UNAVAILABLE"}
    if command != "scope":  # scope は、Core の check の後に Git と指定した TASK を見る（14_scope §1）
        stopped_before |= {"EXT-GIT-UNAVAILABLE", "EXT-TARGET-UNAVAILABLE"}
    if codes & stopped_before:
        return fixture_id, "対象外（Core の check か verify の前に error で止まる）"
    if (command == "plan pass" and "EXT-TREE-DIRTY" in codes) or (command == "record verify" and "EXT-PLAN-UNAVAILABLE" in codes):
        return fixture_id, "対象外（Core の check か verify の前に error で止まる）"
    tmp = Path(tempfile.mkdtemp(prefix="bitz-sdd-core-"))
    try:
        work, manifest, expected = prepare_expected(directory, manifest, expected, tmp)
        args = manifest["args"]
        cwd = work / manifest.get("workspace", ".")
        if "--workspace" in args:
            cwd = cwd / args[args.index("--workspace") + 1]
        env = base_environment(tmp)

        def run(arguments: list[str]) -> tuple[int, dict]:
            result = subprocess.run(core_argv.split() + arguments, cwd=cwd, env=env, capture_output=True, timeout=TIMEOUT_SECONDS)
            try:
                return result.returncode, json.loads(result.stdout.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError):
                return result.returncode, {}

        if command == "record verify":
            return fixture_id, core_verify_status(args, expected, run)
        if command in ("links", "graph"):
            code, data = run(["index", "--format", "json"])
            passing, summary = index_status(data)
            expects_failure = codes & {"EXT-CORE-INDEX-FAILED", "EXT-CORE-INDEX-UNAVAILABLE"}
            return fixture_id, f"{'OK' if passing != bool(expects_failure) else 'MISMATCH'} exit={code} {summary}"
        if command == "doc build":
            check_code, check_data = run(["check", "--all-workspaces", "--format", "json"])
            is_multi = not (check_code == 4 and not check_data)
            if not is_multi:
                check_code, check_data = run(["check", "--full", "--format", "json"])
            check_status = check_data.get("status")
            check_codes = sorted({d.get("code") for d in check_data.get("diagnostics", [])})
            check_passing = check_status in ("passed", "passed_with_warnings")
            if "EXT-CORE-CHECK-FAILED" in codes:
                verdict = "OK" if not check_passing else "MISMATCH"
                return fixture_id, f"{verdict} multi={is_multi} check_exit={check_code} check_status={check_status} codes={','.join(check_codes)}"
            idx_args = ["index", "--all-workspaces", "--format", "json"] if is_multi else ["index", "--format", "json"]
            idx_code, idx_data = run(idx_args)
            idx_passing, idx_summary = index_status(idx_data, all_workspaces=is_multi)
            expects_idx_failure = bool(codes & {"EXT-CORE-INDEX-FAILED", "EXT-CORE-INDEX-UNAVAILABLE"})
            verdict = "OK" if check_passing and (idx_passing != expects_idx_failure) else "MISMATCH"
            return fixture_id, f"{verdict} multi={is_multi} check_status={check_status} index_exit={idx_code} {idx_summary}"
        base = ["--base", args[args.index("--base") + 1]] if "--base" in args and command != "scope" else []
        code, data = run(["check", "--full", "--format", "json", *base])
        status = data.get("status")
        core_codes = sorted({d.get("code") for d in data.get("diagnostics", [])})
        passing = status in ("passed", "passed_with_warnings")
        expects_failure = "EXT-CORE-CHECK-FAILED" in codes
        verdict = "OK" if passing != expects_failure else "MISMATCH"
        return fixture_id, f"{verdict} exit={code} status={status} codes={','.join(core_codes)}"
    except Exception as error:
        return fixture_id, f"MISMATCH 準備に失敗した: {error!r}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="bitz-sdd の fixture を実行して期待値と比べる（spec/03 §3）")
    parser.add_argument("--cli", default=DEFAULT_CLI, help="CLI の argv（空白で区切る）")
    parser.add_argument("--core", default=DEFAULT_CORE, help="Core の argv（空白で区切る）")
    parser.add_argument("--only", action="append", default=[], help="指定した fixture だけを実行する（複数回指定できる）")
    parser.add_argument("--hash-seed", default=None, help="CLI の PYTHONHASHSEED")
    parser.add_argument("--jobs", type=int, default=1, help="同時に実行する fixture の数（既定は1）")
    parser.add_argument("--core-status", action="store_true", help="CLI を起動せず、各 fixture の Core の check、verify、index の状態を一覧にする")
    options = parser.parse_args(argv)

    ids = list_fixture_ids()
    if options.only:
        unknown = [i for i in options.only if i not in ids]
        if unknown:
            print(f"未知の fixture: {', '.join(unknown)}")
            return 1
        ids = [i for i in ids if i in options.only]

    if options.core_status:
        mismatches = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, options.jobs)) as pool:
            for fixture_id, line in pool.map(lambda i: core_status_one(FIXTURES / i, options.core), ids):
                print(f"{fixture_id}: {line}")
                if line.startswith("MISMATCH"):
                    mismatches += 1
        print(f"Core の状態が意図と食い違う fixture: {mismatches} 件")
        return 1 if mismatches else 0

    try:
        tool_version = fetch_cli_version(options.cli)
    except RuntimeError as error:
        print(f"CLI の版を取得できない: {error}")
        return 1

    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, options.jobs)) as pool:
        for fixture_id, problems in pool.map(
            lambda i: run_one(FIXTURES / i, options.cli, options.core, options.hash_seed, tool_version=tool_version),
            ids,
        ):
            if problems:
                failures += 1
                print(f"不一致 {fixture_id}")
                for problem in problems:
                    print("  " + problem.replace("\n", "\n  "))
    print(f"{len(ids)} 件中 {len(ids) - failures} 件が一致した")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
