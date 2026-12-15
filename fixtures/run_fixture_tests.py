#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "ruamel.yaml==0.19.1", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""`fixtures/` 配下の検証基盤・道具の単体試験を一括実行する統一入口。

Core（`fixtures/core/tests/`）と `bitz-sdd`（`fixtures/bitz-sdd/tests/`）の単体試験を
まとめて、または `--target` で絞って実行する。
"""
from __future__ import annotations

import argparse
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent

TARGET_DIRS = {
    "core": HERE / "core" / "tests",
    "bitz-sdd": HERE / "bitz-sdd" / "tests",
}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="fixtures/ 配下の検証基盤・道具の単体試験を一括実行する。")
    parser.add_argument(
        "--target",
        choices=("all", *TARGET_DIRS),
        default="all",
        help="実行対象（既定: all）",
    )
    parser.add_argument("-p", "--pattern", default="test_*.py", help="探索パターン（既定: test_*.py）")
    parser.add_argument("-v", "--verbose", action="store_true", help="詳細出力を有効にする")
    args = parser.parse_args(argv)

    for entry in (str(REPO_ROOT), str(HERE / "core"), str(HERE / "bitz-sdd")):
        if entry not in sys.path:
            sys.path.insert(0, entry)

    selected = tuple(TARGET_DIRS) if args.target == "all" else (args.target,)
    suite = unittest.TestSuite()
    for target in selected:
        tests_dir = TARGET_DIRS[target]
        suite.addTests(
            unittest.defaultTestLoader.discover(
                start_dir=str(tests_dir),
                pattern=args.pattern,
                top_level_dir=str(tests_dir),
            )
        )

    runner = unittest.TextTestRunner(verbosity=2 if args.verbose else 1)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
