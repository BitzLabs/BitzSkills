"""ADR-087の決定1と、診断の重複除去（I-3）の単体試験。

- 入れ子のワークスペースの判定に使う設定のパスの一覧（基準版と作業ツリー）のUTF-8でないパスは、診断せずに除く（安全な入出力・互換性 §6、ADR-087の決定1）。
  変更集合のUTF-8でないパスは、従来どおりパスごとに診断する。
- `_unique_path_diagnostics`は、正規化したキーの集合で重複を除き、順序を変えない（件数が多くても結果が正しい。時間の閾値は置かない）。

期待値は仕様のリテラルで、Coreの出力からは導かない。
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from bitz import check as check_mod
from bitz import gitutil
from bitz.cliargs import parse_argv

_GIT_ENV = {"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_TERMINAL_PROMPT": "0"}
CONFIG = 'schemaVersion: "1.0"\nlanguage: ja\nearsAi: "1.0"\n'
TASK = "---\nid: TASK-001\ntitle: 実装\nstatus: open\nchanges:\n  - src/\n---\n\n# TASK-001 実装\n"
NESTED = b"sandbox/\xff/.spec/bitz.yaml"
NESTED_TEXT = "sandbox/\\xff/.spec/bitz.yaml"


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=root, env={**os.environ, **_GIT_ENV}, check=True, capture_output=True)


def _write_bytes(root: Path, raw: bytes, content: bytes) -> None:
    full = os.path.join(os.fsencode(root), raw)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "wb") as f:
        f.write(content)


def _path_diag(text: str) -> dict:
    return {
        "code": "SPEC-PATH-INVALID-001", "severity": "error", "resultStatus": "failed",
        "summary": f"パス{text}の名前をUTF-8として読めません", "source": {"kind": "file", "workspaceId": "root", "path": text},
    }


class NestedListingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = {**os.environ, **_GIT_ENV}
        _git(self.root, "init", "-q", "--initial-branch=main")
        _git(self.root, "config", "user.email", "t@t")
        _git(self.root, "config", "user.name", "t")
        _write_bytes(self.root, b".spec/bitz.yaml", CONFIG.encode())
        _write_bytes(self.root, b".spec/tasks/TASK-001.md", TASK.encode())
        _write_bytes(self.root, b"src/inside.py", b"x = 1\n")

    def commit(self, *paths: bytes) -> None:
        subprocess.run(["git", "add", "--", *[os.fsdecode(p) for p in paths]], cwd=self.root, env=self.env,
                       check=True, capture_output=True)
        _git(self.root, "commit", "-q", "-m", "base")

    def check_task(self) -> tuple[dict, int]:
        return check_mod.run(parse_argv(["check", "TASK-001", "--base", "HEAD", "--format", "json"]), str(self.root), self.env)

    def test_base_listing_excludes_non_utf8_config_without_diagnostic(self):
        # 基準版の一覧: 変わっていない入れ子の設定`sandbox/\xff/.spec/bitz.yaml`は、診断せずに除く。比較の候補があってもなくても同じ。
        _write_bytes(self.root, NESTED, CONFIG.encode())
        self.commit(b".")
        for changed in (False, True):
            with self.subTest(changed=changed):
                if changed:
                    _write_bytes(self.root, b"src/inside.py", b"x = 2\n")
                result, code = self.check_task()
                self.assertEqual(result["diagnostics"], [])
                self.assertEqual((result["status"], code), ("passed", 0))
                self.assertEqual(result["revision"]["dirty"], changed)
        # 一覧の照合も、UTF-8でないパスを候補にしない（候補のディレクトリはUTF-8）。
        found = gitutil.list_base_config_dirs("git", str(self.root), self.env, "HEAD", str(self.root), ["src", "sandbox"])
        self.assertEqual(found, set())

    def test_untracked_non_utf8_config_is_diagnosed_only_as_a_changed_path(self):
        # 作業ツリーの一覧: 未追跡の入れ子の設定は、変更集合のUTF-8でないパスとして1件だけ診断し、入れ子のルートにしない。
        self.commit(b".spec", b"src")
        _write_bytes(self.root, NESTED, CONFIG.encode())
        _write_bytes(self.root, b"src/inside.py", b"x = 2\n")
        result, code = self.check_task()
        self.assertEqual(result["diagnostics"], [_path_diag(NESTED_TEXT)])
        self.assertNotIn("SPEC-TASK-BOUNDARY-003", [d["code"] for d in result["diagnostics"]])
        self.assertEqual((result["status"], code), ("failed", 1))

    def test_valid_nested_config_is_still_excluded_control(self):
        # 対照: UTF-8の名前の入れ子の設定は、従来どおり入れ子のルートにし、配下の変更を`SPEC-TASK-BOUNDARY-003`で知らせる。
        _write_bytes(self.root, b"sandbox/ok/.spec/bitz.yaml", CONFIG.encode())
        _write_bytes(self.root, b"sandbox/ok/note.md", b"1\n")
        self.commit(b".")
        _write_bytes(self.root, b"sandbox/ok/note.md", b"2\n")
        result, _code = self.check_task()
        self.assertEqual(
            [(d["code"], d["source"]["path"]) for d in result["diagnostics"]], [("SPEC-TASK-BOUNDARY-003", "sandbox/ok")]
        )


class UniquePathDiagnosticsTests(unittest.TestCase):
    """I-3: 重複除去は正規化したキーの集合で行い、順序を変えない。"""

    def test_many_diagnostics_keep_first_occurrence_order(self):
        unique = [_path_diag(f"d{i:05d}/\\xff") for i in range(10_000)]
        other = {"code": "SPEC-RELATION-MISSING-001", "severity": "error", "resultStatus": "failed", "summary": "x",
                 "source": {"kind": "file", "workspaceId": "root", "path": "a.md", "key": "relations.requires"}}
        with_key = dict(_path_diag("k.md"), source={"kind": "file", "workspaceId": "root", "path": "k.md", "key": "implements"})
        diagnostics: list[dict] = []
        for i, d in enumerate(unique):
            diagnostics.append(d)
            if i % 2 == 0:
                # キーの順序が異なる同じ診断（正規化したキーで同じになる）。
                diagnostics.append({k: d[k] for k in reversed(list(d))})
            else:
                diagnostics.append(dict(d))
            if i % 1000 == 0:
                diagnostics.extend([other, other, with_key, with_key])
        self.assertEqual(len(diagnostics), 20_000 + 40)
        result = check_mod._unique_path_diagnostics(diagnostics)
        # `source.key`のない`SPEC-PATH-INVALID-001`だけを、最初に現れた順で1件にする。ほかの診断は除かない。
        expected: list[dict] = []
        for i, d in enumerate(unique):
            expected.append(d)
            if i % 1000 == 0:
                expected.extend([other, other, with_key, with_key])
        self.assertEqual(result, expected)
        self.assertIs(result[0], unique[0])


if __name__ == "__main__":
    unittest.main()
