"""配布物にスキーマが入ること（ADR-091 の Decision 1。スキーマの実体は plugins/bitz-sdd/schemas/ だけに置く）。

`uv build` で sdist と、その sdist から wheel を作り、wheel の `bitz_sdd/schemas/` の内容が plugins/bitz-sdd/schemas/ と
同じバイト列であることを確かめる。uv がない環境では飛ばす。
"""

from __future__ import annotations

import shutil
import subprocess
import tarfile
import tempfile
import unittest
import zipfile
from pathlib import Path

from bitz_sdd.schemas import SCHEMA_FILES

from sddtestlib import PLUGIN, SCHEMA_DIR


@unittest.skipIf(shutil.which("uv") is None, "uv がない")
class WheelContainsSchemas(unittest.TestCase):
    def test_build(self) -> None:
        with tempfile.TemporaryDirectory(prefix="bitz-sdd-build-") as tmp:
            out = Path(tmp)
            result = subprocess.run(
                ["uv", "build", "--project", str(PLUGIN), "--out-dir", str(out)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            wheels = sorted(out.glob("bitz_sdd-*.whl"))
            sdists = sorted(out.glob("bitz_sdd-*.tar.gz"))
            self.assertEqual(len(wheels), 1)
            self.assertEqual(len(sdists), 1)
            with zipfile.ZipFile(wheels[0]) as wheel:
                names = set(wheel.namelist())
                for name in SCHEMA_FILES:
                    with self.subTest(name=name):
                        member = f"bitz_sdd/schemas/{name}"
                        self.assertIn(member, names)
                        self.assertEqual(wheel.read(member), (SCHEMA_DIR / name).read_bytes())
                self.assertEqual(sorted(n for n in names if n.endswith(".json")), sorted(f"bitz_sdd/schemas/{n}" for n in SCHEMA_FILES))
                entry_points = next(n for n in names if n.endswith("entry_points.txt"))
                self.assertIn("bitz-sdd = bitz_sdd.cli:main", wheel.read(entry_points).decode("utf-8"))
            with tarfile.open(sdists[0]) as sdist:
                members = {Path(m.name).relative_to(Path(m.name).parts[0]).as_posix() for m in sdist.getmembers() if len(Path(m.name).parts) > 1}
                for name in SCHEMA_FILES:
                    self.assertIn(f"schemas/{name}", members)


if __name__ == "__main__":
    unittest.main()
