"""拡張の設定 `.spec/extensions/bitz-sdd.yaml`（spec/01_共通契約.md §8）。"""

from __future__ import annotations

import copy
import os
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from bitz_sdd import yamlstrict
from bitz_sdd.diagnostics import Diagnostic
from bitz_sdd.schemas import Schemas
from bitz_sdd.textdoc import BOM

CONFIG_RELATIVE = ".spec/extensions/bitz-sdd.yaml"


@dataclass(frozen=True)
class SizeGuideline:
    chars: int
    lines: int


@dataclass(frozen=True)
class ExtensionConfig:
    values: dict[str, Any]

    def size(self, kind: str) -> SizeGuideline:
        entry = self.values["sizeGuidelines"][kind]
        return SizeGuideline(chars=int(entry["chars"]), lines=int(entry["lines"]))

    @property
    def note_days(self) -> int:
        return int(self.values["stale"]["noteDays"])

    @property
    def task_days(self) -> int:
        return int(self.values["stale"]["taskDays"])

    @property
    def journal_entries_since_summary(self) -> int:
        return int(self.values["journal"]["entriesSinceSummary"])

    @property
    def journal_chars(self) -> int:
        return int(self.values["journal"]["chars"])

    @property
    def protected_check_paths(self) -> list[str]:
        """検査の保護に足すパス（01 §8、08_plan_status §6.1）。スキーマに既定の値がないので、書かなければ空とする。"""
        value = self.values.get("protectedChecks")
        paths = value.get("paths") if isinstance(value, dict) else None
        return [path for path in paths if isinstance(path, str)] if isinstance(paths, list) else []

    @property
    def risk_floors(self) -> list[dict[str, Any]]:
        """最低帯の設定（01 §8、07_plan §6.1）。スキーマに既定の値がないので、書かなければ空とする。"""
        value = self.values.get("riskFloors")
        return [item for item in value if isinstance(item, dict)] if isinstance(value, list) else []


def _merge(defaults: dict[str, Any], given: dict[str, Any]) -> dict[str, Any]:
    """既定の値に、設定に書いた値を値ごとに重ねる（キーを省いた値は既定を使う）。"""
    result = copy.deepcopy(defaults)
    for key, value in given.items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _merge(result[key], value)
        else:
            result[key] = value
    return result


def default_config(schemas: Schemas) -> ExtensionConfig:
    """スキーマに基づく既定の拡張設定。"""
    return ExtensionConfig(copy.deepcopy(schemas.config_defaults))


def load_config(root: Path, schemas: Schemas) -> tuple[ExtensionConfig, list[Diagnostic]]:
    """設定を読む。ない場合と、誤りの場合（診断を1件返す）は、すべての値に既定の値を使う。"""
    defaults = default_config(schemas)
    path = root / ".spec" / "extensions" / "bitz-sdd.yaml"
    try:
        info = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return defaults, []
    except OSError as error:
        return defaults, [Diagnostic("EXT-YAML-INVALID", CONFIG_RELATIVE, None, f"拡張の設定を読めない: {error}")]
    if not stat.S_ISREG(info.st_mode):
        return defaults, [
            Diagnostic("EXT-YAML-INVALID", CONFIG_RELATIVE, None, "拡張の設定が通常のファイルでない（シンボリックリンクはたどらない）")
        ]
    if info.st_size > schemas.config_max_bytes:
        return defaults, [
            Diagnostic(
                "EXT-DOC-TOO-LARGE",
                CONFIG_RELATIVE,
                None,
                f"拡張の設定が上限の {schemas.config_max_bytes} バイトを超えている（{info.st_size} バイト）",
            )
        ]
    try:
        data = path.read_bytes()
    except OSError as error:
        return defaults, [Diagnostic("EXT-YAML-INVALID", CONFIG_RELATIVE, None, f"拡張の設定を読めない: {error}")]
    return parse_config(data, schemas)


def parse_config(data: bytes, schemas: Schemas) -> tuple[ExtensionConfig, list[Diagnostic]]:
    """設定の内容を解釈する。誤りがあれば診断を1件返し、すべての値に既定の値を使う。基準版の設定にも使う（08 §6.1）。"""
    defaults = ExtensionConfig(copy.deepcopy(schemas.config_defaults))
    if len(data) > schemas.config_max_bytes:
        return defaults, [
            Diagnostic("EXT-DOC-TOO-LARGE", CONFIG_RELATIVE, None, f"拡張の設定が上限の {schemas.config_max_bytes} バイトを超えている")
        ]
    try:
        text = data.decode("utf-8")
    except UnicodeDecodeError:
        return defaults, [Diagnostic("EXT-YAML-INVALID", CONFIG_RELATIVE, None, "拡張の設定を UTF-8 として読めない")]
    if text.startswith(BOM):
        return defaults, [Diagnostic("EXT-YAML-INVALID", CONFIG_RELATIVE, None, "拡張の設定の先頭に BOM がある")]
    try:
        value = yamlstrict.load_mapping(text)
    except yamlstrict.YamlInvalid as error:
        return defaults, [Diagnostic("EXT-YAML-INVALID", CONFIG_RELATIVE, None, f"拡張の設定を読めない: {error}")]
    errors = sorted(schemas.config_validator.iter_errors(value), key=lambda e: (list(map(str, e.absolute_path)), e.message))
    if errors:
        first = errors[0]
        where = "/".join(str(part) for part in first.absolute_path) or "(トップレベル)"
        return defaults, [
            Diagnostic("EXT-SCHEMA", CONFIG_RELATIVE, None, f"拡張の設定がスキーマに合わない: {where}: {first.message}")
        ]
    return ExtensionConfig(_merge(schemas.config_defaults, value)), []
