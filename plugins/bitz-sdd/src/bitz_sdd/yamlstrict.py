"""YAML の厳格な読み方（spec/01_共通契約.md §5）。

スカラーはすべて文字列として読む（暗黙の型の変換をしない）。タグ、アンカー、エイリアス、マージキー（`<<`）、重複したキー、
スカラーでないキー、複数のドキュメントを拒否する。`ruamel.yaml` の構成の段（typ="base" など）はタグ、アンカー、エイリアス、
マージキーを黙って受け入れるので、構文の事象（イベント）から値を自分で組み立て、その途中で検出する。
"""

from __future__ import annotations

from typing import Any

from ruamel.yaml import YAML
from ruamel.yaml.events import (
    AliasEvent,
    DocumentEndEvent,
    DocumentStartEvent,
    MappingEndEvent,
    MappingStartEvent,
    ScalarEvent,
    SequenceEndEvent,
    SequenceStartEvent,
    StreamEndEvent,
    StreamStartEvent,
)

MERGE_KEY = "<<"
FOLD_MARK = "\a"  # ruamel.yaml（typ="rt"）が、折り返しの形の値の中に残す印


class YamlInvalid(Exception):
    """§5 の規則で読めない YAML。"""


_NO_KEY = object()


class _Frame:
    __slots__ = ("container", "key")

    def __init__(self, container: dict[str, Any] | list[Any]):
        self.container = container
        self.key: object = _NO_KEY


def parse_events(text: str) -> list[Any]:
    parser = YAML(typ="rt", pure=True)
    try:
        return list(parser.parse(text))
    except Exception as error:  # ruamel.yaml の構文の誤り（YAMLError）と、読み手の誤り（制御文字など）
        raise YamlInvalid(f"YAML として読めない: {error}") from error


def load(text: str) -> Any:
    """1つのドキュメントの YAML を読み、文字列、リスト、辞書の値を返す。ドキュメントがなければ YamlInvalid。"""
    events = parse_events(text)
    documents = 0
    stack: list[_Frame] = []
    root: Any = _NO_KEY

    def add(value: Any, *, scalar: bool, plain: bool) -> None:
        nonlocal root
        if not stack:
            root = value
            return
        frame = stack[-1]
        container = frame.container
        if isinstance(container, list):
            container.append(value)
            return
        if frame.key is _NO_KEY:
            if not scalar:
                raise YamlInvalid("スカラーでないキーがある")
            if plain and value == MERGE_KEY:
                raise YamlInvalid("マージキー（<<）がある")
            if value in container:
                raise YamlInvalid(f"重複したキーがある: {value}")
            frame.key = value
            return
        container[frame.key] = value  # type: ignore[index]
        frame.key = _NO_KEY

    for event in events:
        if isinstance(event, (StreamStartEvent, StreamEndEvent, DocumentEndEvent)):
            continue
        if isinstance(event, DocumentStartEvent):
            documents += 1
            if documents > 1:
                raise YamlInvalid("複数のドキュメントがある")
            continue
        if isinstance(event, AliasEvent):
            raise YamlInvalid("エイリアスがある")
        if getattr(event, "anchor", None) is not None:
            raise YamlInvalid("アンカーがある")
        if getattr(event, "tag", None) is not None:
            raise YamlInvalid("タグがある")
        if isinstance(event, ScalarEvent):
            # 折り返しの形（>）の値には、折った位置の印が入る。元の文書は制御文字を持てないので、取り違えない
            value = event.value.replace(FOLD_MARK, "") if event.style == ">" else event.value
            add(value, scalar=True, plain=event.style is None)
        elif isinstance(event, (MappingStartEvent, SequenceStartEvent)):
            if stack and isinstance(stack[-1].container, dict) and stack[-1].key is _NO_KEY:
                raise YamlInvalid("スカラーでないキーがある")
            stack.append(_Frame({} if isinstance(event, MappingStartEvent) else []))
        elif isinstance(event, (MappingEndEvent, SequenceEndEvent)):
            frame = stack.pop()
            add(frame.container, scalar=False, plain=False)
        else:
            raise YamlInvalid(f"想定しない YAML の事象: {type(event).__name__}")

    if root is _NO_KEY:
        raise YamlInvalid("YAML のドキュメントがない")
    return root


def load_mapping(text: str) -> dict[str, Any]:
    """トップレベルがマッピングの1つのドキュメントを読む。そうでなければ YamlInvalid。"""
    value = load(text)
    if not isinstance(value, dict):
        raise YamlInvalid("トップレベルがマッピングでない")
    return value
