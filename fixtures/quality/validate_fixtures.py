#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = []
# ///
"""品質管理スキル評価用 fixture（fixtures/quality/）の読取り専用静的監査。

モデルや Core CLI を起動せず、fixtures/quality/ 配下にシンボリックリンクや .git がないこと、
すべてのファイルが正規化相対パスであること、および evals/skills/quality/ の全ケース・プロトコル JSON が
参照する fixture・baseFiles・additionalReadFiles が実在することを検証する。
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path, PurePosixPath
import sys

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
QUALITY_EVAL_DIR = REPO_ROOT / "evals" / "skills" / "quality"


def _is_normalized_relative(value: str) -> bool:
    return (
        isinstance(value, str)
        and bool(value)
        and not PurePosixPath(value).is_absolute()
        and all(part not in {".", "..", ".git", "resources"} for part in value.split("/"))
        and PurePosixPath(value).as_posix() == value
    )


def _resolve_fixture_path(value: str, *, directory: bool) -> Path | None:
    if not _is_normalized_relative(value) or not value.startswith("fixtures/"):
        return None
    target = HERE / value.removeprefix("fixtures/")
    try:
        resolved = target.resolve()
    except OSError:
        return None
    if not resolved.is_relative_to(HERE.resolve()):
        return None
    if any(p.is_symlink() for p in [target, *target.parents] if p.is_relative_to(HERE)):
        return None
    if directory and not target.is_dir():
        return None
    if not directory and not target.is_file():
        return None
    return target


def validate() -> dict:
    errors: list[str] = []
    fixture_dirs = sorted(p.name for p in HERE.iterdir() if p.is_dir() and not p.name.startswith("__"))
    file_count = 0

    for path in sorted(HERE.rglob("*")):
        rel = path.relative_to(HERE).as_posix()
        if path.name == "validate_fixtures.py" or "__pycache__" in path.parts:
            continue
        if path.is_symlink():
            errors.append(f"シンボリックリンクは許可されません: fixtures/quality/{rel}")
            continue
        if not _is_normalized_relative(rel):
            errors.append(f"不正な相対パスです: fixtures/quality/{rel}")
        if path.is_file():
            file_count += 1

    checked_specs: list[str] = []
    checked_cases = 0
    if not QUALITY_EVAL_DIR.is_dir():
        errors.append(f"評価定義ディレクトリが見つかりません: {QUALITY_EVAL_DIR}")
    else:
        spec_files = sorted(
            [*QUALITY_EVAL_DIR.glob("*-cases.json"), *QUALITY_EVAL_DIR.glob("*-protocol.json"), QUALITY_EVAL_DIR / "protocol.json"]
        )
        seen: set[Path] = set()
        for spec_path in spec_files:
            if not spec_path.is_file() or spec_path in seen:
                continue
            seen.add(spec_path)
            checked_specs.append(spec_path.name)
            try:
                data = json.loads(spec_path.read_text(encoding="utf-8"))
            except (OSError, ValueError) as exc:
                errors.append(f"{spec_path.name}: JSON の読み込みに失敗しました（{exc}）")
                continue
            for case in data.get("cases", []):
                checked_cases += 1
                case_id = case.get("caseId", "<unknown>")
                fixture_ref = case.get("fixture")
                fixture_dir = _resolve_fixture_path(fixture_ref, directory=True) if isinstance(fixture_ref, str) else None
                if fixture_dir is None:
                    errors.append(f"{spec_path.name} ({case_id}): fixture が見つからないか不正です（{fixture_ref!r}）")
                    continue
                base_files = case.get("baseFiles", {})
                if not isinstance(base_files, dict):
                    errors.append(f"{spec_path.name} ({case_id}): baseFiles が辞書ではありません")
                else:
                    for target_name, source_ref in base_files.items():
                        if not _is_normalized_relative(target_name) or not (fixture_dir / target_name).is_file():
                            errors.append(f"{spec_path.name} ({case_id}): baseFiles の対象が fixture 内にありません（{target_name!r}）")
                        if not isinstance(source_ref, str) or _resolve_fixture_path(source_ref, directory=False) is None:
                            errors.append(f"{spec_path.name} ({case_id}): baseFiles の比較元が見つかりません（{source_ref!r}）")
                for extra in case.get("additionalReadFiles", []):
                    if not isinstance(extra, str) or not _is_normalized_relative(extra) or not (fixture_dir / extra).is_file():
                        errors.append(f"{spec_path.name} ({case_id}): additionalReadFiles が fixture 内にありません（{extra!r}）")

    return {
        "status": "Passed" if not errors else "Failed",
        "fixtureDirs": fixture_dirs,
        "fileCount": file_count,
        "checkedSpecs": checked_specs,
        "checkedCases": checked_cases,
        "errors": errors,
    }


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="fixtures/quality/ の読取り専用静的監査を実行する。")
    parser.parse_args(argv)
    report = validate()
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if not report["errors"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
