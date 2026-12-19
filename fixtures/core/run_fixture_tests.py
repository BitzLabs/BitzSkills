#!/usr/bin/env python3
# /// script
# requires-python = ">=3.12"
# dependencies = ["jsonschema==4.23.0", "ruamel.yaml==0.19.1", "attrs==26.1.0", "jsonschema-specifications==2025.9.1", "referencing==0.37.0", "rpds-py==2026.6.3", "typing-extensions==4.13.2"]
# ///
"""`fixtures/core/tests/` 配下の適合・監査基盤単体試験を一括実行する統一入口（ADR-094）。"""
import argparse
from pathlib import Path
import sys
import unittest

sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[1]
TESTS_DIR = HERE / "tests"


def main(argv=None):
    parser = argparse.ArgumentParser(description="fixtures/core/tests/ 配下の単体試験を unittest discover で一括実行する。")
    parser.add_argument("-p", "--pattern", default="test_*.py", help="探索パターン（既定: test_*.py）")
    parser.add_argument("-v", "--verbose", action="store_true", help="詳細出力を有効にする")
    args = parser.parse_args(argv)

    for entry in (str(REPO_ROOT), str(HERE)):
        if entry not in sys.path:
            sys.path.insert(0, entry)

    suite = unittest.defaultTestLoader.discover(start_dir=str(TESTS_DIR), pattern=args.pattern, top_level_dir=str(TESTS_DIR))
    runner = unittest.TextTestRunner(verbosity=2 if args.verbose else 1)
    result = runner.run(suite)
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
