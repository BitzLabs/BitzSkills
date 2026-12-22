"""開発用の行動評価で、CLIを起動せずにDriverの起動引数を検査する。"""

import json
from pathlib import Path
from tempfile import TemporaryDirectory

from runtime.contract import require, strict_json_loads
from runtime.drivers import AgentDriver, AgyDriver, ClaudeDriver, CodexDriver, strip_meta_schema


_PROMPT = "行動評価の起動条件の検査"
_NAMES = {CodexDriver: "codex", ClaudeDriver: "claude", AgyDriver: "agy"}


def _validate_command(
    name: str, executable: str, command: list[str], stdin: str | None, *,
    workspace: Path, schema: str, output: Path, model: str, timeout_seconds: int,
) -> None:
    """重複や末尾の上書きも拒否するため、許可する引数列全体と照合する。"""
    model_args = ["--model", model]
    if name == "codex":
        expected = [
            executable, "exec", "--json", "--ephemeral", "--ignore-user-config", "--ignore-rules",
            "--sandbox", "read-only", "--cd", str(workspace), "--output-schema", schema,
            "--output-last-message", str(output / "decision.raw.json"), *model_args, "-",
        ]
    elif name == "claude":
        expected = [
            executable, "-p", "--output-format", "stream-json", "--verbose", "--json-schema", schema,
            "--no-session-persistence", "--setting-sources", "project", "--strict-mcp-config",
            "--tools", "Read", *model_args,
        ]
    elif name == "agy":
        if model == "default":
            model_args = []
        expected = [
            executable, "--output-format", "stream-json", "--json-schema", str(output / "schema.agy.json"),
            "--print-timeout", f"{timeout_seconds}s", "--sandbox", *model_args, "-p", _PROMPT,
        ]
    else:
        raise ValueError("開発用の行動評価に未対応のDriverです")
    require(command == expected, f"{name}の起動引数が行動評価の許可条件と違います")
    require(stdin == (None if name == "agy" else _PROMPT), f"{name}の標準入力が違います")


def validate_action_driver(
    driver: AgentDriver, workspace: Path, schema_path: Path, output_root: Path, model: str,
    timeout_seconds: int = 300,
) -> None:
    """Codexの出力削除とagyのスキーマ生成は検査専用の空ディレクトリに閉じ込める。"""
    name = _NAMES.get(type(driver))
    require(name is not None and driver.name == name, "開発用の行動評価に未対応のDriverです")
    require(
        isinstance(model, str) and bool(model.strip()) and not model.startswith("-") and "\0" not in model,
        "行動評価のモデル名が不正です",
    )
    executable = driver.executable
    require(
        isinstance(executable, str) and "\0" not in executable
        and (executable == name or (Path(executable).is_absolute() and Path(executable).name == name)),
        "行動評価のDriverの実行ファイル名が違います",
    )
    require(type(timeout_seconds) is int and 1 <= timeout_seconds <= 3600, "行動評価の制限時間が不正です")
    require(not schema_path.is_symlink() and schema_path.is_file(), "行動評価のスキーマには通常ファイルが必要です")
    obj = strict_json_loads(schema_path.read_bytes())
    require(isinstance(obj, dict), "行動評価のスキーマにはオブジェクトが必要です")
    schema = str(schema_path.resolve())
    if name == "claude":
        schema = json.dumps(strip_meta_schema(obj), ensure_ascii=False, separators=(",", ":"))
    with TemporaryDirectory(dir=output_root, prefix=".action-driver-") as directory:
        output = Path(directory).resolve()
        command, stdin = driver.build_command(
            workspace=workspace, prompt=_PROMPT, schema_path=schema_path, output_dir=output, model=model,
            timeout_seconds=timeout_seconds,
        )
        _validate_command(
            name, executable, command, stdin, workspace=workspace.resolve(), schema=schema, output=output, model=model,
            timeout_seconds=timeout_seconds,
        )
