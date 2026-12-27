"""組合せのタグの時から変わったプラグインの、版の上げ忘れを判定する（REQ-037 AC-06、ADR-116 の Decision 5）。

値を受け取って値を返す関数だけを置く。Git と定義のファイルを読むのは `skills_release_check.py` である。
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
import re

SET_TAG = re.compile(r"skills-v(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}")
_VERSION = re.compile(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)")

# `bitz-sdd` の CLI は、`bitz-quality` のスキーマを同梱する（plugins/bitz-sdd/hatch_build.py）
BUNDLED_PATHS: Mapping[str, tuple[str, ...]] = {"bitz-sdd": ("plugins/bitz-quality/schemas/",)}


class ReleaseCheckError(Exception):
    """比べられない理由。上げ忘れがないことと区別する。"""


@dataclass(frozen=True)
class PluginVersions:
    """1つのプラグインの、前のタグの版と今の版。前になければ `before` は None。"""

    name: str
    before: str | None
    after: str


@dataclass(frozen=True)
class MissedBump:
    name: str
    before: str
    after: str
    changed: tuple[str, ...]


def parse_version(text: str) -> tuple[int, int, int]:
    match = _VERSION.fullmatch(text)
    if match is None:
        raise ReleaseCheckError(f"版の形が <major>.<minor>.<patch> でない: {text}")
    return int(match[1]), int(match[2]), int(match[3])


def installed_prefixes(name: str) -> tuple[str, ...]:
    """そのプラグインか、同じ版で配る CLI に入るファイルの置き場。"""
    return (f"plugins/{name}/", *BUNDLED_PATHS.get(name, ()))


def missed_bumps(plugins: Sequence[PluginVersions], changed_paths: Sequence[str]) -> list[MissedBump]:
    """導入されるファイルが変わったのに、版が大きくなっていないプラグインを返す。"""
    missed = []
    for plugin in plugins:
        after = parse_version(plugin.after)
        if plugin.before is None:
            continue
        before = parse_version(plugin.before)
        changed = tuple(sorted(path for path in changed_paths if path.startswith(installed_prefixes(plugin.name))))
        if changed and after <= before:
            missed.append(MissedBump(plugin.name, plugin.before, plugin.after, changed))
    return missed


def definition_tag(definition: object) -> str:
    """定義のすべてのプラグインが指す、1つの組合せのタグを返す。"""
    plugins = definition.get("plugins") if isinstance(definition, dict) else None
    if not isinstance(plugins, list) or not plugins:
        raise ReleaseCheckError("導入の定義に plugins の一覧がない")
    refs = set()
    for plugin in plugins:
        source = plugin.get("source") if isinstance(plugin, dict) else None
        # `sha` もあると、`ref` と違う内容を指しうるので認めない
        ref = source.get("ref") if isinstance(source, dict) and "sha" not in source else None
        if not isinstance(ref, str) or SET_TAG.fullmatch(ref) is None:
            raise ReleaseCheckError(f"導入の定義が、組合せのタグを指していない: {ref!r}")
        refs.add(ref)
    if len(refs) != 1:
        raise ReleaseCheckError(f"導入の定義が、違うタグを指している: {', '.join(sorted(refs))}")
    return refs.pop()
