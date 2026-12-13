"""配布物にスキーマが入ること（ADR-091 の Decision 1、spec/08_plan_status.md §3）。

拡張のスキーマの実体は plugins/bitz-sdd/schemas/ だけに、記録の形の正本は plugins/bitz-quality/schemas/ だけに置く。
リポジトリから直接 wheel を作る経路と、sdist を作ってその sdist から wheel を作る経路の両方で、同じバイト列が入ることを確かめる。
uv がない環境では飛ばす。
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from bitz_sdd.schemas import SCHEMA_FILES, Schemas

from sddtestlib import PLUGIN, REPO, SCHEMA_DIR

QUALITY_SCHEMA_DIR = REPO / "plugins" / "bitz-quality" / "schemas"
QUALITY_FILES = sorted(Schemas.load().plan_status_rules["qualitySchemas"].values())


@unittest.skipIf(shutil.which("uv") is None, "uv がない")
class WheelContainsSchemas(unittest.TestCase):
    def setUp(self) -> None:
        self.out = Path(tempfile.mkdtemp(prefix="bitz-sdd-build-"))
        self.addCleanup(shutil.rmtree, self.out, ignore_errors=True)

    def build(self, source: Path, name: str, *options: str) -> Path:
        out = self.out / name
        result = subprocess.run(["uv", "build", *options, "--out-dir", str(out), str(source)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        return out

    def one(self, directory: Path, pattern: str) -> Path:
        found = sorted(directory.glob(pattern))
        self.assertEqual(len(found), 1, found)
        return found[0]

    def test_list_of_schemas(self) -> None:
        """実装が読むスキーマの一覧が、置き場のファイルと過不足なく一致する。"""
        self.assertEqual(sorted(SCHEMA_FILES), sorted(path.name for path in SCHEMA_DIR.glob("*.json")))

    def check_wheel(self, wheel: Path) -> None:
        expected = {f"bitz_sdd/schemas/{name}": SCHEMA_DIR / name for name in SCHEMA_FILES}
        expected |= {f"bitz_sdd/quality_schemas/{name}": QUALITY_SCHEMA_DIR / name for name in QUALITY_FILES}
        with zipfile.ZipFile(wheel) as archive:
            names = archive.namelist()
            self.assertEqual(sorted(name for name in names if name.endswith(".json")), sorted(expected))
            for member, file in expected.items():
                with self.subTest(member=member):
                    self.assertEqual(archive.read(member), file.read_bytes())
            entry_points = next(name for name in names if name.endswith("entry_points.txt"))
            self.assertIn("bitz-sdd = bitz_sdd.cli:main", archive.read(entry_points).decode("utf-8"))
            unpacked = self.out / f"unpacked-{wheel.parent.name}"
            archive.extractall(unpacked)
        # 配布物のコードは、リポジトリのファイルではなく、同梱したスキーマを読む
        code = (
            "from bitz_sdd.schemas import *; default_schemas();"
            "print(default_schema_dir()); print(default_quality_schema_dir('quality-plan.schema.json'))"
        )
        done = subprocess.run(
            [sys.executable, "-c", code],
            cwd=self.out,
            env={**os.environ, "PYTHONPATH": str(unpacked)},
            capture_output=True,
            text=True,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.split(), [str(unpacked / "bitz_sdd/schemas"), str(unpacked / "bitz_sdd/quality_schemas")])

    def test_wheel_from_the_repository(self) -> None:
        self.check_wheel(self.one(self.build(PLUGIN, "direct", "--wheel"), "bitz_sdd-*.whl"))

    def test_wheel_from_the_sdist(self) -> None:
        sdist = self.one(self.build(PLUGIN, "sdist", "--sdist"), "bitz_sdd-*.tar.gz")
        with tarfile.open(sdist) as archive:
            archive.extractall(self.out / "source", filter="data")
        source = self.one(self.out / "source", "bitz_sdd-*")
        for name in SCHEMA_FILES:
            self.assertEqual((source / "schemas" / name).read_bytes(), (SCHEMA_DIR / name).read_bytes())
        for name in QUALITY_FILES:
            self.assertEqual((source / "quality_schemas" / name).read_bytes(), (QUALITY_SCHEMA_DIR / name).read_bytes())
        # 展開した場所の隣に別の bitz-quality があっても、sdist に入れたものを使う
        for name in QUALITY_FILES:
            decoy = source.parent / "bitz-quality" / "schemas" / name
            decoy.parent.mkdir(parents=True, exist_ok=True)
            decoy.write_text("{}", encoding="utf-8")
        self.check_wheel(self.one(self.build(source, "from-sdist", "--wheel"), "bitz_sdd-*.whl"))

    def test_default_build(self) -> None:
        """`uv build`（sdist を作り、続けてその sdist から wheel を作る）。"""
        out = self.build(PLUGIN, "both")
        self.one(out, "bitz_sdd-*.tar.gz")
        self.check_wheel(self.one(out, "bitz_sdd-*.whl"))


if __name__ == "__main__":
    unittest.main()
