"""3エージェント（Codex / Claude Code / Antigravity）のDriver層。"""

from .agy import AgyDriver
from .base import (
    AgentDriver,
    DriverProbe,
    ParsedTrace,
    ToolCallRecord,
    TurnResult,
    UsageMetrics,
    normalize_nullable_schema,
    strip_meta_schema,
)
from .claude import ClaudeDriver
from .codex import CodexDriver


def get_driver(name: str, **kwargs) -> AgentDriver:
    """Driver名から対応するAgentDriverインスタンスを返す。"""
    drivers = {
        "codex": CodexDriver,
        "claude": ClaudeDriver,
        "agy": AgyDriver,
    }
    if name not in drivers:
        raise ValueError(f"未対応のDriver名です: {name}")
    return drivers[name](**kwargs)


__all__ = [
    "AgentDriver",
    "AgyDriver",
    "ClaudeDriver",
    "CodexDriver",
    "DriverProbe",
    "ParsedTrace",
    "ToolCallRecord",
    "TurnResult",
    "UsageMetrics",
    "get_driver",
    "normalize_nullable_schema",
    "strip_meta_schema",
]
