#!/usr/bin/env python3
"""bitz-sdd の受入れの fixture を、実際の CLI で実行して期待値と比べる。

契約は plugins/bitz-sdd/spec/03_fixtureの形式.md §3 と §4 による。

実行の例:
    uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/run_fixtures.py
    uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/run_fixtures.py --only PASS-001
    uv run --no-project --with jsonschema==4.23.0 python tests/bitz-sdd/run_fixtures.py --core-status

--core-status は CLI を起動しない補助の確認である。各 fixture の最後の作業ツリーで、Core の
`check --full --format json`（args の --base があれば同じ --base を加える）だけを実行し、Core の status を一覧にする。
EXT-CORE-CHECK-FAILED を期待する fixture では Core が通過状態でないこと、期待しない fixture では通過状態であることを確かめる。
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
FIXTURES = REPO / "tests" / "bitz-sdd" / "fixtures"
SCHEMAS = REPO / "plugins" / "bitz-sdd" / "schemas"
DEFAULT_CLI = f"uv run --project {REPO / 'plugins' / 'bitz-sdd'} bitz-sdd"
DEFAULT_CORE = f"uv run --project {REPO / 'plugins' / 'bitz-core'} bitz"
AUTHOR_NAME = "bitz-sdd-fixture"
AUTHOR_EMAIL = "fixture@example.invalid"
TIMEOUT_SECONDS = 600
COMMIT_PLACEHOLDER = re.compile(r"\{\{commit:([1-9][0-9]*)\}\}")  # 03 §2 のコミットの ID の差し込み


def substitute(text: str, commits: dict[int, str]) -> str:
    """{{commit:N}} を、N 番目の段のコミットの ID に置き換える。"""

    def commit_id(match: re.Match[str]) -> str:
        number = int(match.group(1))
        if number not in commits:
            raise ValueError(f"{match.group(0)} の段のコミットがない")
        return commits[number]

    return COMMIT_PLACEHOLDER.sub(commit_id, text)


def load_fixture(fixture_id: str) -> tuple[Path, dict, dict]:
    directory = FIXTURES / fixture_id
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    expected = json.loads((directory / "expected.json").read_text(encoding="utf-8"))
    return directory, manifest, expected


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


def git(work: Path, env: dict[str, str], *args: str, stdin: bytes | None = None, extra_env: dict[str, str] | None = None) -> bytes:
    run_env = dict(env)
    if extra_env:
        run_env.update(extra_env)
    result = subprocess.run(["git", *args], cwd=work, env=run_env, input=stdin, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(f"git {' '.join(args)} が失敗した: {result.stderr.decode('utf-8', 'replace')}")
    return result.stdout


def safe_join(root: Path, relative: str) -> Path:
    if relative.startswith("/") or "\\" in relative:
        raise ValueError(f"相対パスでない: {relative}")
    parts = relative.split("/")
    if any(part in ("", ".", "..") for part in parts):
        raise ValueError(f"相対パスの形でない: {relative}")
    return root.joinpath(*parts)


def apply_overlay(source: Path, work: Path, commits: dict[int, str]) -> set[str]:
    """段のファイルを作業ツリーへ重ね、書いたファイルの相対パスを返す。"""
    written: set[str] = set()
    for path in sorted(source.rglob("*")):
        relative = substitute(path.relative_to(source).as_posix(), commits)
        target = work / relative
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


def prepare(directory: Path, manifest: dict, tmp: Path, commits: dict[int, str] | None = None) -> Path:
    """一時ディレクトリの中に作業ツリーを作り、段をすべて行う（03 §3 の1〜3）。作業ツリーのルートを返す。

    commits を渡すと、段の番号からコミットの ID への対応を書き込む（期待値の {{commit:N}} の置き換えに使う）。
    """
    if commits is None:
        commits = {}
    work = tmp / "work"
    work.mkdir()
    (tmp / "home").mkdir()
    env = base_environment(tmp)
    use_git = manifest["git"]
    if use_git:
        git(work, env, "init", "-q")
    for number, step in enumerate(manifest["steps"], start=1):
        touched: set[str] = set()  # この段で書いたか消したファイルの相対パス
        if "overlay" in step:
            touched |= apply_overlay(directory / step["overlay"], work, commits)
        for item in step.get("delete", []):
            relative = substitute(item, commits)
            target = safe_join(work, relative)
            if target.is_dir() and not target.is_symlink():
                raise ValueError(f"delete はファイルだけを消す: {relative}")
            target.unlink()
            touched.add(relative)
        for item in step.get("generate", []):
            target = safe_join(work, item["path"])
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(b"A" * item["bytes"])
            touched.add(item["path"])
        for item in step.get("symlinks", []):
            relative = substitute(item["path"], commits)
            target = safe_join(work, relative)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(substitute(item["target"], commits), target)
            touched.add(relative)
        if step.get("stage"):
            if not use_git or "commitDate" in step:
                raise ValueError("stage は git: false と commitDate のある段で使えない")
            stage_changes(work, env, touched)
        if "commitDate" in step:
            if not use_git:
                raise ValueError("git: false で commitDate は使えない")
            commit_step(work, env, number, step["commitDate"])
            commits[number] = git(work, env, "rev-parse", "HEAD").decode("ascii").strip()
    return work


def stage_changes(work: Path, env: dict[str, str], only: set[str] | None = None) -> None:
    """変更されたパスを個別に指定してステージする（git add -A を使わない）。only があれば、その中のパスだけにする。"""
    status = git(work, env, "status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")
    paths = [entry[3:] for entry in status.split(b"\0") if entry]
    if only is not None:
        paths = [path for path in paths if os.fsdecode(path) in only]
    if paths:
        git(work, env, "add", "--pathspec-from-file=-", "--pathspec-file-nul", stdin=b"\0".join(paths) + b"\0")


def commit_step(work: Path, env: dict[str, str], number: int, date: str) -> None:
    """変更されたパスをステージし、指定の日時でコミットする。"""
    stage_changes(work, env)
    git(
        work,
        env,
        "commit",
        "-q",
        "--allow-empty",
        "--no-verify",
        "-m",
        f"step {number}",
        extra_env={
            "GIT_AUTHOR_NAME": AUTHOR_NAME,
            "GIT_AUTHOR_EMAIL": AUTHOR_EMAIL,
            "GIT_COMMITTER_NAME": AUTHOR_NAME,
            "GIT_COMMITTER_EMAIL": AUTHOR_EMAIL,
            "GIT_AUTHOR_DATE": date,
            "GIT_COMMITTER_DATE": date,
        },
    )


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
}


def schema_validator(operation: str):
    import jsonschema
    from referencing import Registry, Resource

    names = {ref.partition("#")[0] for ref in RESULT_SCHEMAS.values()}
    schemas = {name: json.loads((SCHEMAS / name).read_text(encoding="utf-8")) for name in names}
    registry = Registry().with_resources([(name, Resource.from_contents(body)) for name, body in schemas.items()])
    return jsonschema.Draft202012Validator({"$ref": RESULT_SCHEMAS[operation]}, registry=registry)


def strip_wording(result: dict) -> dict:
    """比べない文言（diagnostics[].message と、plan-status の phases[].conditions[].reasons）を除く（03 §4）。"""
    stripped = json.loads(json.dumps(result))
    for diagnostic in stripped.get("diagnostics") or []:
        if isinstance(diagnostic, dict):
            diagnostic.pop("message", None)
    if stripped.get("operation") == "plan-status":
        for phase in stripped.get("phases") or []:
            for condition in (phase.get("conditions") or []) if isinstance(phase, dict) else []:
                if isinstance(condition, dict):
                    condition.pop("reasons", None)
    return stripped


def compare(expected: dict, exit_code: int, stdout: bytes, stderr: bytes) -> list[str]:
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
                if stripped != expected["result"]:
                    problems.append(
                        "結果が一致しない:\n  期待: "
                        + json.dumps(expected["result"], ensure_ascii=False)
                        + "\n  実際: "
                        + json.dumps(stripped, ensure_ascii=False)
                    )
    if expected.get("stderr") == "nonempty" and not stderr.strip():
        problems.append("標準エラー出力が空である")
    return problems


def run_one(fixture_id: str, cli_argv: str, core_argv: str, hash_seed: str | None) -> tuple[str, list[str]]:
    directory, manifest, expected = load_fixture(fixture_id)
    tmp = Path(tempfile.mkdtemp(prefix="bitz-sdd-fixture-"))
    try:
        commits: dict[int, str] = {}
        work = prepare(directory, manifest, tmp, commits)
        expected = json.loads(substitute(json.dumps(expected, ensure_ascii=False), commits))
        cwd = work / manifest.get("workspace", ".")
        env = cli_environment(tmp, manifest, core_argv, hash_seed)
        try:
            result = subprocess.run(
                cli_argv.split() + manifest["args"],
                cwd=cwd,
                env=env,
                capture_output=True,
                timeout=TIMEOUT_SECONDS,
            )
        except FileNotFoundError as error:
            return fixture_id, [f"CLI を起動できない: {error}"]
        problems = compare(expected, result.returncode, result.stdout, result.stderr)
        if problems and result.stderr:
            problems.append("標準エラー出力: " + result.stderr.decode("utf-8", "replace")[-1500:])
        return fixture_id, problems
    except Exception as error:  # 準備の失敗も一致しない fixture として報告する
        return fixture_id, [f"準備または実行に失敗した: {error!r}"]
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def core_status_one(fixture_id: str, core_argv: str) -> tuple[str, str]:
    directory, manifest, expected = load_fixture(fixture_id)
    args = manifest["args"]
    if not args or args[0] not in ("lint", "plan") or manifest.get("core", "real") != "real" or expected["stdout"] != "json":
        return fixture_id, "対象外（lint と plan の JSON で、Core が real の fixture だけを見る）"
    diagnostics = expected["result"]["diagnostics"]
    codes = {d["code"] for d in diagnostics}
    if codes & {"EXT-WORKSPACE-MISSING", "EXT-MULTI-UNSUPPORTED", "EXT-CORE-UNAVAILABLE"}:
        return fixture_id, "対象外（Core を呼ぶ前に error で止まる）"
    tmp = Path(tempfile.mkdtemp(prefix="bitz-sdd-core-"))
    try:
        work = prepare(directory, manifest, tmp)
        cwd = work / manifest.get("workspace", ".")
        if "--workspace" in args:
            cwd = cwd / args[args.index("--workspace") + 1]
        argv = core_argv.split() + ["check", "--full", "--format", "json"]
        if "--base" in args:
            argv += ["--base", args[args.index("--base") + 1]]
        env = base_environment(tmp)
        result = subprocess.run(argv, cwd=cwd, env=env, capture_output=True, timeout=TIMEOUT_SECONDS)
        try:
            data = json.loads(result.stdout.decode("utf-8"))
            status = data.get("status")
            core_codes = sorted({d.get("code") for d in data.get("diagnostics", [])})
        except (UnicodeDecodeError, json.JSONDecodeError):
            status = None
            core_codes = []
        passing = status in ("passed", "passed_with_warnings")
        expects_failure = "EXT-CORE-CHECK-FAILED" in codes
        verdict = "OK" if passing != expects_failure else "MISMATCH"
        return fixture_id, f"{verdict} exit={result.returncode} status={status} codes={','.join(core_codes)}"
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
    parser.add_argument("--core-status", action="store_true", help="CLI を起動せず、各 fixture の Core の check の状態を一覧にする")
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
            for fixture_id, line in pool.map(lambda i: core_status_one(i, options.core), ids):
                print(f"{fixture_id}: {line}")
                if line.startswith("MISMATCH"):
                    mismatches += 1
        print(f"Core の状態が意図と食い違う fixture: {mismatches} 件")
        return 1 if mismatches else 0

    failures = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, options.jobs)) as pool:
        for fixture_id, problems in pool.map(lambda i: run_one(i, options.cli, options.core, options.hash_seed), ids):
            if problems:
                failures += 1
                print(f"不一致 {fixture_id}")
                for problem in problems:
                    print("  " + problem.replace("\n", "\n  "))
    print(f"{len(ids)} 件中 {len(ids) - failures} 件が一致した")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
