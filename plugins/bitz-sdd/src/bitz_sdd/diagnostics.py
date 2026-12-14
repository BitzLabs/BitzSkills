"""診断と結果の状態（spec/01_共通契約.md §6）。"""

from __future__ import annotations

from dataclasses import dataclass

from bitz_sdd.schemas import Schemas

STATUS_EXIT = {"passed": 0, "passed_with_warnings": 0, "ready": 0, "failed": 1, "error": 3}


@dataclass(frozen=True)
class Diagnostic:
    code: str
    path: str | None
    line: int | None
    message: str


class Collector:
    """診断を集め、同じ path、line、code を1件にまとめ、§6.1 の順に並べる。"""

    def __init__(self, schemas: Schemas):
        self.schemas = schemas
        self._items: dict[tuple[str | None, int | None, str], Diagnostic] = {}

    def add(self, code: str, path: str | None, message: str, line: int | None = None) -> None:
        if code not in self.schemas.severity_by_code:
            raise KeyError(f"診断コードの一覧にないコード: {code}")
        key = (path, line, code)
        if key not in self._items:
            self._items[key] = Diagnostic(code=code, path=path, line=line, message=message)

    def extend(self, diagnostics: list[Diagnostic]) -> None:
        for item in diagnostics:
            self.add(item.code, item.path, item.message, item.line)

    def sorted(self) -> list[Diagnostic]:
        return sorted(self._items.values(), key=sort_key)

    def as_json(self) -> list[dict[str, object]]:
        return [to_json(self.schemas, item) for item in self.sorted()]

    def has_code(self, code: str) -> bool:
        return any(item.code == code for item in self._items.values())

    def has_severity(self, severity: str) -> bool:
        return any(self.schemas.severity(item.code) == severity for item in self._items.values())


def sort_key(item: Diagnostic) -> tuple[int, str, int, int, str]:
    """path（null を先にし、ほかはコードポイントの辞書順）、line（null を先にし、ほかは昇順）、code の順（§6.1）。"""
    return (
        0 if item.path is None else 1,
        item.path or "",
        0 if item.line is None else 1,
        item.line or 0,
        item.code,
    )


def to_json(schemas: Schemas, item: Diagnostic) -> dict[str, object]:
    return {
        "code": item.code,
        "severity": schemas.severity(item.code),
        "path": item.path,
        "line": item.line,
        "message": item.message,
    }


def lint_status(collector: Collector) -> str:
    if collector.has_severity("error"):
        return "failed"
    if collector.has_severity("warning"):
        return "passed_with_warnings"
    return "passed"
