"""AgentDriver の共通インターフェースと正規化データ型（ADR-092）。"""

from __future__ import annotations

from abc import ABC, abstractmethod
import copy
from dataclasses import dataclass, field
from pathlib import Path
import shutil
import subprocess
import time
from typing import Any

from ..contract import require
from ..stop_policy import HarnessFault


@dataclass(frozen=True)
class DriverProbe:
    """CLI の存在とバージョン確認結果。"""

    name: str
    executable: str
    version: str


@dataclass(frozen=True)
class UsageMetrics:
    """1ターンのトークン・コスト統計（取得できた項目のみ非0または非None）。"""

    input_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    cache_read_tokens: int = 0
    total_cost_usd: float | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "inputTokens": self.input_tokens,
            "outputTokens": self.output_tokens,
            "thinkingTokens": self.thinking_tokens,
            "cacheReadTokens": self.cache_read_tokens,
            "totalCostUsd": self.total_cost_usd,
        }


@dataclass(frozen=True)
class ToolCallRecord:
    """トレースから正規化したツール呼出し記録。"""

    name: str
    arguments: dict[str, Any] = field(default_factory=dict)
    read_path: str | None = None


@dataclass(frozen=True)
class ParsedTrace:
    """エージェント非依存の正規化トレース結果。"""

    decision: dict[str, Any] | None
    tool_calls: tuple[ToolCallRecord, ...] = ()
    read_paths: tuple[str, ...] = ()
    usage: UsageMetrics = field(default_factory=UsageMetrics)
    fault: HarnessFault | None = None
    event_count: int = 0


@dataclass(frozen=True)
class TurnResult:
    """1ターン実行の生出力と正規化結果。"""

    command: tuple[str, ...]
    returncode: int
    wall_ms: int
    stdout: str
    stderr: str
    parsed: ParsedTrace


def strip_meta_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """$schema メタ宣言を除いたコピーを返す（Claude Code CLI 互換用）。"""
    cloned = copy.deepcopy(schema)
    cloned.pop("$schema", None)
    return cloned


def _normalize_schema_node(node: Any) -> None:
    if isinstance(node, dict):
        if "enum" in node and "type" not in node:
            enum_values = node["enum"]
            if isinstance(enum_values, list) and None in enum_values:
                non_null_types = {type(v) for v in enum_values if v is not None}
                if non_null_types == {str}:
                    node["type"] = ["string", "null"]
        for key in ("properties", "$defs", "definitions"):
            sub = node.get(key)
            if isinstance(sub, dict):
                for child in sub.values():
                    _normalize_schema_node(child)
        for key in ("items", "additionalProperties"):
            if isinstance(node.get(key), dict):
                _normalize_schema_node(node[key])
        for key in ("anyOf", "oneOf", "allOf"):
            if isinstance(node.get(key), list):
                for child in node[key]:
                    _normalize_schema_node(child)


def normalize_nullable_schema(schema: dict[str, Any]) -> dict[str, Any]:
    """enum に null を含むプロパティへ再帰的に type: [string, null] を補う（Antigravity 互換用）。"""
    cloned = copy.deepcopy(schema)
    _normalize_schema_node(cloned)
    return cloned


class AgentDriver(ABC):
    """Codex / Claude Code / Antigravity の差分を吸収する抽象Driver。"""

    name: str
    skill_dir_relpath: str

    def __init__(self, executable: str | None = None) -> None:
        self.executable = executable or self.name

    def probe(self) -> DriverProbe:
        """CLI のバージョンを取得する。見つからない場合は HarnessFault(provider_drift) を送出する。"""
        resolved = shutil.which(self.executable)
        if resolved is None:
            raise HarnessFault("provider_drift", f"CLIが見つかりません: {self.executable}")
        try:
            proc = subprocess.run(
                [resolved, "--version"],
                capture_output=True,
                text=True,
                timeout=20,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            raise HarnessFault("provider_drift", f"CLIの起動に失敗しました: {error}") from error
        if proc.returncode != 0:
            raise HarnessFault("provider_drift", f"{self.executable} --version が失敗しました: {proc.stderr.strip()}")
        raw_lines = (proc.stdout.strip() or proc.stderr.strip()).splitlines()
        if not raw_lines:
            raise HarnessFault("provider_drift", f"{self.executable} --version の出力が空です")
        version = raw_lines[0]
        return DriverProbe(name=self.name, executable=resolved, version=version)

    def install_skills(self, workspace: Path, skills: dict[str, Path]) -> list[str]:
        """候補スキルディレクトリをエージェント固有の配置先へ複写し、相対パス一覧を返す。"""
        base = Path(workspace) / self.skill_dir_relpath
        base.mkdir(parents=True, exist_ok=True)
        installed: list[str] = []
        for skill_name, source_dir in sorted(skills.items()):
            require(
                isinstance(skill_name, str)
                and bool(skill_name)
                and "/" not in skill_name
                and "\\" not in skill_name
                and skill_name not in (".", ".."),
                f"不正なスキル名です: {skill_name}",
            )
            require(source_dir.is_dir(), f"候補スキルディレクトリが存在しません: {source_dir}")
            dest = base / skill_name
            if dest.exists():
                shutil.rmtree(dest)
            shutil.copytree(source_dir, dest)
            for file in sorted(p for p in dest.rglob("*") if p.is_file()):
                installed.append(file.relative_to(workspace).as_posix())
        return installed

    @abstractmethod
    def build_command(
        self,
        *,
        workspace: Path,
        prompt: str,
        schema_path: Path,
        output_dir: Path,
        model: str | None = None,
        timeout_seconds: int = 300,
        mcp_config_path: Path | None = None,
    ) -> tuple[list[str], str | None]:
        """実行コマンド配列と stdin 入力文字列（不要なら None）を返す。"""

    @abstractmethod
    def parse_trace(
        self,
        raw_stdout: str,
        *,
        stderr: str = "",
        returncode: int = 0,
        output_dir: Path | None = None,
    ) -> ParsedTrace:
        """エージェント固有の生トレースを共通の ParsedTrace へ正規化する。"""

    def run_turn(
        self,
        *,
        workspace: Path,
        prompt: str,
        schema_path: Path,
        output_dir: Path,
        model: str | None = None,
        timeout_seconds: int = 300,
        mcp_config_path: Path | None = None,
    ) -> TurnResult:
        """非対話1ターンを実行し、生出力と正規化結果を返す。"""
        cmd, stdin_text = self.build_command(
            workspace=workspace,
            prompt=prompt,
            schema_path=schema_path,
            output_dir=output_dir,
            model=model,
            timeout_seconds=timeout_seconds,
            mcp_config_path=mcp_config_path,
        )
        started = time.monotonic()
        try:
            proc = subprocess.run(
                cmd,
                cwd=workspace,
                input=stdin_text,
                capture_output=True,
                text=True,
                timeout=timeout_seconds + 30,
                check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise HarnessFault("provider_drift", f"{self.name} の実行がタイムアウトしました ({timeout_seconds}s)") from error
        except OSError as error:
            raise HarnessFault("provider_drift", f"{self.name} の起動に失敗しました: {error}") from error

        wall_ms = round((time.monotonic() - started) * 1000)
        parsed = self.parse_trace(
            proc.stdout,
            stderr=proc.stderr,
            returncode=proc.returncode,
            output_dir=output_dir,
        )
        return TurnResult(
            command=tuple(cmd),
            returncode=proc.returncode,
            wall_ms=wall_ms,
            stdout=proc.stdout,
            stderr=proc.stderr,
            parsed=parsed,
        )
