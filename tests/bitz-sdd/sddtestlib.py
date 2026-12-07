"""bitz-sdd の単体試験の補助（作業ツリーと、偽の Core を作る）。

単体試験は次で実行する（plugins/bitz-sdd の環境の Python が bitz_sdd を読む）:
    uv run --project plugins/bitz-sdd python -m unittest discover -s tests/bitz-sdd -p 'test_*.py'
"""

from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[2]
PLUGIN = REPO / "plugins" / "bitz-sdd"
SCHEMA_DIR = PLUGIN / "schemas"

BITZ_YAML = 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n'

GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "bitz-sdd-unit",
    "GIT_AUTHOR_EMAIL": "unit@example.invalid",
    "GIT_COMMITTER_NAME": "bitz-sdd-unit",
    "GIT_COMMITTER_EMAIL": "unit@example.invalid",
    "GIT_CONFIG_GLOBAL": os.devnull,
    "GIT_CONFIG_NOSYSTEM": "1",
}


def note_text(
    note_id: str = "NOTE-001",
    *,
    title: str = "検討",
    status: str = "open",
    kind: str = "discussion",
    question: str = "何を決めるか",
    extra_frontmatter: str = "",
    extra_body: str = "",
) -> str:
    """値を使える note の本文（discussion の必須の節をそろえる）。"""
    return (
        "---\n"
        f"id: {note_id}\n"
        f"title: {title}\n"
        f"status: {status}\n"
        f"kind: {kind}\n"
        f"question: {question}\n"
        f"{extra_frontmatter}"
        "---\n"
        "\n"
        f"# {note_id} {title}\n"
        "\n"
        "## 問いと背景\n\n背景。\n\n"
        "## 検討の内容\n\n内容。\n\n"
        "### 論点\n\n論点。\n\n"
        "### 各論点の立場\n\n立場。\n\n"
        "## 推奨と未解決の点\n\n推奨。\n"
        f"{extra_body}"
    )


class TempWorkspace:
    """一時ディレクトリの中のワークスペース（Git のリポジトリの外）。"""

    def __init__(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="bitz-sdd-unit-"))
        self.root = self.tmp / "ws"
        self.root.mkdir()
        self.write(".spec/bitz.yaml", BITZ_YAML)

    def cleanup(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, relative: str, content: str | bytes) -> Path:
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(content, bytes):
            path.write_bytes(content)
        else:
            path.write_bytes(content.encode("utf-8"))
        return path

    def git(self, *args: str) -> str:
        env = dict(os.environ)
        env.update(GIT_IDENTITY)
        env["GIT_CEILING_DIRECTORIES"] = str(self.tmp)
        result = subprocess.run(["git", *args], cwd=self.root, env=env, capture_output=True, text=True, check=True)
        return result.stdout

    def commit_all(self, message: str, date: str = "2026-01-01T00:00:00+00:00") -> None:
        """変更したパスを指定してステージし、コミットする（git add -A を使わない）。"""
        status = self.git("status", "--porcelain=v1", "-z", "--untracked-files=all", "--no-renames")
        paths = [entry[3:] for entry in status.split("\0") if entry]
        if paths:
            self.git("add", "--", *paths)
        env_date = {"GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        env = dict(os.environ)
        env.update(GIT_IDENTITY)
        env.update(env_date)
        subprocess.run(
            ["git", "commit", "-q", "--allow-empty", "--no-verify", "-m", message],
            cwd=self.root,
            env=env,
            check=True,
            capture_output=True,
        )


def make_fake_core(
    directory: Path,
    *,
    doctor: dict[str, Any] | None = None,
    check: dict[str, Any] | None = None,
    record: Path | None = None,
) -> str:
    """偽の Core の実行体を作り、BITZ_SDD_CORE に渡す argv の文字列を返す。"""
    doctor_result = doctor if doctor is not None else {"checks": [{"name": "plugin", "status": "passed"}]}
    check_result = check if check is not None else {"status": "passed"}
    script = directory / "fake_core.py"
    script.write_text(
        textwrap.dedent(
            f"""\
            import json, os, sys
            record = {str(record) if record else None!r}
            if record:
                with open(record, "a", encoding="utf-8") as stream:
                    stream.write(json.dumps({{"argv": sys.argv[1:], "cwd": os.getcwd()}}) + "\\n")
            command = next((a for a in sys.argv[1:] if a in ("doctor", "check")), None)
            if command == "doctor":
                print({json.dumps(json.dumps(doctor_result))})
            elif command == "check":
                print({json.dumps(json.dumps(check_result))})
            else:
                sys.exit(4)
            """
        ),
        encoding="utf-8",
    )
    return f"{sys.executable} {script}"


def run_cli(argv: list[str], cwd: Path, core: str, schemas: Any = None) -> tuple[int, str, str]:
    """CLI を同じプロセスで実行する。"""
    from bitz_sdd import cli

    out = io.StringIO()
    err = io.StringIO()
    code = cli.run(argv, cwd=cwd, environment={"BITZ_SDD_CORE": core}, schemas=schemas, stdout=out, stderr=err)
    return code, out.getvalue(), err.getvalue()


def lint_json(cwd: Path, core: str, schemas: Any = None, extra: list[str] | None = None) -> tuple[int, dict[str, Any]]:
    code, out, err = run_cli(["lint", "--format", "json", *(extra or [])], cwd, core, schemas)
    if not out:
        raise AssertionError(f"標準出力が空である: {err}")
    return code, json.loads(out)


def codes(result: dict[str, Any]) -> list[tuple[str, str | None, int | None]]:
    return [(d["code"], d["path"], d["line"]) for d in result["diagnostics"]]
