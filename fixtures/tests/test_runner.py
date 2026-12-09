"""参照適合harness(`runner.py`、`package_check.py`)のCoreに依存しない単体テスト。

`uv run --with jsonschema==4.23.0 python -m unittest fixtures.conformance.test_runner`
(リポジトリのルートから)、または`uv run -m unittest fixtures/conformance/test_runner.py`で実行できる。
Coreを起動せず、正規化器、テキストの置換、結果を作らない起動（終了コード4、`--help`、`--version`）の出力判定、Gitのシム、`package_check`だけを検査する。
"""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.dont_write_bytecode = True

from conformance import package_check
from conformance.runner import (FixtureError, build_git_shim, diff_json, expected_core_version, normalize_result,
                                normalize_text, _check_cli_output)


class NormalizeResultTests(unittest.TestCase):
    def test_durationMs_excluded_at_any_depth(self):
        value = {"durationMs": 12, "workspaces": [{"durationMs": 3, "commands": [{"durationMs": 4, "name": "x"}]}]}
        normalized, warnings = normalize_result(value)
        self.assertEqual(warnings, [])
        self.assertNotIn("durationMs", normalized)
        self.assertNotIn("durationMs", normalized["workspaces"][0])
        self.assertNotIn("durationMs", normalized["workspaces"][0]["commands"][0])
        self.assertEqual(normalized["workspaces"][0]["commands"][0]["name"], "x")

    def test_valid_commit_becomes_placeholder(self):
        commit = "a" * 40
        value = {"revision": {"base": commit, "commit": commit, "dirty": False}}
        normalized, warnings = normalize_result(value)
        self.assertEqual(warnings, [])
        self.assertEqual(normalized["revision"]["base"], "0" * 40)
        self.assertEqual(normalized["revision"]["commit"], "0" * 40)

    def test_invalid_commit_is_rejected_not_silently_normalized(self):
        value = {"revision": {"base": "not-a-commit", "commit": "A" * 40, "dirty": False}}
        normalized, warnings = normalize_result(value)
        self.assertEqual(len(warnings), 2)
        self.assertEqual(normalized["revision"]["base"], "not-a-commit")
        self.assertEqual(normalized["revision"]["commit"], "A" * 40)

    def test_commit_digits_follow_object_format(self):
        """コミットIDは`setup.objectFormat`に応じた桁数だけを受け付け、同じ桁数の`0`へ置き換える（適合fixture仕様 §4、ADR-085）。"""
        sha256 = "b" * 64
        normalized, warnings = normalize_result({"revision": {"base": sha256, "commit": sha256, "dirty": False}}, object_format="sha256")
        self.assertEqual(warnings, [])
        self.assertEqual((normalized["revision"]["base"], normalized["revision"]["commit"]), ("0" * 64, "0" * 64))
        # 形式と桁数が合わなければ置き換えず、警告する（40桁をsha256で、64桁をsha1で）。
        for object_format, value in (("sha256", "a" * 40), ("sha1", "b" * 64)):
            with self.subTest(object_format=object_format):
                normalized, warnings = normalize_result({"revision": {"commit": value, "dirty": False}}, object_format=object_format)
                self.assertEqual(len(warnings), 1)
                self.assertEqual(normalized["revision"]["commit"], value)
        with self.assertRaises(FixtureError):
            normalize_result({}, object_format="sha512")

    def test_core_version_patch_excluded(self):
        value = {"core": {"version": "1.0.7", "apiVersion": "1.0"}}
        normalized, warnings = normalize_result(value)
        self.assertEqual(warnings, [])
        self.assertEqual(normalized["core"]["version"], "1.0")

    def test_original_value_not_mutated(self):
        value = {"durationMs": 1}
        normalize_result(value)
        self.assertEqual(value["durationMs"], 1)

    def test_diff_json_matches_after_normalization(self):
        expected = {"durationMs": 1, "status": "passed"}
        actual = {"durationMs": 999, "status": "passed"}
        normalized_expected, _ = normalize_result(expected)
        normalized_actual, _ = normalize_result(actual)
        self.assertEqual(diff_json(normalized_expected, normalized_actual), [])

    def test_diff_json_reports_short_pointer_path(self):
        diffs = diff_json({"a": {"b": 1}}, {"a": {"b": 2}})
        self.assertEqual(len(diffs), 1)
        path, expected, actual = diffs[0]
        self.assertEqual(path, "$/a/b")
        self.assertEqual((expected, actual), ("1", "2"))

    def test_diff_json_detects_array_length_and_order(self):
        self.assertEqual(diff_json([1, 2], [1, 2]), [])
        self.assertTrue(diff_json([1, 2], [2, 1]))
        self.assertTrue(diff_json([1, 2], [1, 2, 3]))


class NormalizeTextTests(unittest.TestCase):
    def test_single_duration_token_replaced(self):
        self.assertEqual(normalize_text("done (12ms)"), "done (<duration>ms)")

    def test_multiple_tokens_on_one_line_replaced(self):
        text = "a (1ms) b (23ms)"
        self.assertEqual(normalize_text(text), "a (<duration>ms) b (<duration>ms)")

    def test_non_duration_parentheses_untouched(self):
        self.assertEqual(normalize_text("note (see docs)"), "note (see docs)")

    def test_surrounding_text_and_counts_not_removed(self):
        actual = normalize_text("passed 3 statements (5ms)")
        expected = normalize_text("passed 3 statements (999ms)")
        self.assertEqual(actual, expected)
        self.assertNotEqual(normalize_text("passed 4 statements (5ms)"), expected)


class CliOutputTests(unittest.TestCase):
    def _fixture(self, tmp, cli_output, exit_code):
        fixture_root = Path(tmp)
        (fixture_root / "cli-output.json").write_text(json.dumps(cli_output), encoding="utf-8")
        manifest = {"expect": {"exitCode": exit_code}}
        return fixture_root, manifest

    def test_single_line_valid_output_has_no_differences(self):
        cli_output = {"exitCode": 4, "stdout": "", "stderrPrefix": "bitz: check: ",
                      "stderrLineCount": 1, "stderrReasonRequired": True, "stderrTerminalControls": False}
        with tempfile.TemporaryDirectory() as tmp:
            fixture_root, manifest = self._fixture(tmp, cli_output, 4)
            differences = _check_cli_output(fixture_root, manifest, 4, b"", b"bitz: check: reason\n")
        self.assertEqual(differences, [])

    def test_multiple_lines_rejected_when_one_expected(self):
        cli_output = {"exitCode": 4, "stdout": "", "stderrPrefix": "bitz: check: ",
                      "stderrLineCount": 1, "stderrReasonRequired": True, "stderrTerminalControls": False}
        with tempfile.TemporaryDirectory() as tmp:
            fixture_root, manifest = self._fixture(tmp, cli_output, 4)
            differences = _check_cli_output(fixture_root, manifest, 4, b"", b"bitz: check: a\nbitz: check: b\n")
        self.assertTrue(any("stderrLineCount" in d for d in differences))

    def test_prefix_mismatch_rejected(self):
        cli_output = {"exitCode": 4, "stdout": "", "stderrPrefix": "bitz: check: ",
                      "stderrLineCount": 1, "stderrReasonRequired": True, "stderrTerminalControls": False}
        with tempfile.TemporaryDirectory() as tmp:
            fixture_root, manifest = self._fixture(tmp, cli_output, 4)
            differences = _check_cli_output(fixture_root, manifest, 4, b"", b"unexpected: reason\n")
        self.assertTrue(any("stderrPrefix" in d for d in differences))

    def test_missing_reason_rejected_when_required(self):
        cli_output = {"exitCode": 4, "stdout": "", "stderrPrefix": "bitz: check: ",
                      "stderrLineCount": 1, "stderrReasonRequired": True, "stderrTerminalControls": False}
        with tempfile.TemporaryDirectory() as tmp:
            fixture_root, manifest = self._fixture(tmp, cli_output, 4)
            differences = _check_cli_output(fixture_root, manifest, 4, b"", b"bitz: check: \n")
        self.assertTrue(any("理由" in d for d in differences))

    def test_control_characters_rejected(self):
        cli_output = {"exitCode": 4, "stdout": "", "stderrPrefix": "bitz: check: ",
                      "stderrLineCount": 1, "stderrReasonRequired": True, "stderrTerminalControls": False}
        with tempfile.TemporaryDirectory() as tmp:
            fixture_root, manifest = self._fixture(tmp, cli_output, 4)
            differences = _check_cli_output(fixture_root, manifest, 4, b"", b"bitz: check: bad\x1b[31m\n")
        self.assertTrue(any("制御文字" in d for d in differences))

    def test_nonempty_stdout_rejected(self):
        cli_output = {"exitCode": 4, "stdout": "", "stderrPrefix": "bitz: check: ",
                      "stderrLineCount": 1, "stderrReasonRequired": True, "stderrTerminalControls": False}
        with tempfile.TemporaryDirectory() as tmp:
            fixture_root, manifest = self._fixture(tmp, cli_output, 4)
            differences = _check_cli_output(fixture_root, manifest, 4, b"{}", b"bitz: check: reason\n")
        self.assertTrue(any("標準出力" in d for d in differences))


class NoResultSuccessOutputTests(unittest.TestCase):
    """`--help`と`--version`（Core実行環境・CLI基盤契約 §5.1）: 結果を作らない終了コード0の起動の出力。"""

    HELP = {"exitCode": 0, "stdoutNonEmptyText": True, "stderrLineCount": 0}
    VERSION = {"exitCode": 0, "stdoutVersionLine": True, "stderrLineCount": 0}

    def _check(self, cli_output, exit_code, stdout, stderr, expected_exit=0, core_version=None, argv=None):
        if argv is None:
            argv = ["--version"] if "stdoutVersionLine" in cli_output else ["check", "--help"]
        with tempfile.TemporaryDirectory() as tmp:
            fixture_root = Path(tmp)
            (fixture_root / "cli-output.json").write_text(json.dumps(cli_output), encoding="utf-8")
            manifest = {"invocation": {"argv": argv}, "expect": {"exitCode": expected_exit}}
            return _check_cli_output(fixture_root, manifest, exit_code, stdout, stderr, core_version=core_version)

    def test_comparison_kind_is_bound_to_the_exit_code(self):
        # 終了コード4に`stdoutNonEmptyText`、空でない`stdout`、`stderrLineCount: 0`を書いたfixtureは、
        # Coreの出力を何でも通すので、比べる前にエラーにする（独立レビューの指摘）。
        rows = [
            {"exitCode": 4, "stdoutNonEmptyText": True, "stderrLineCount": 0},
            {"exitCode": 4, "stdout": "", "stderrLineCount": 0},
            {"exitCode": 4, "stdout": "{}", "stderrLineCount": 1, "stderrPrefix": "bitz: ",
             "stderrReasonRequired": True, "stderrTerminalControls": False},
            {"exitCode": 0, "stdout": "", "stderrLineCount": 0},
            {"exitCode": 0, "stdoutNonEmptyText": True, "stderrLineCount": 1, "stderrPrefix": "bitz: ",
             "stderrReasonRequired": True, "stderrTerminalControls": False},
            {"exitCode": 1, "stdoutNonEmptyText": True, "stderrLineCount": 0},
        ]
        for cli_output in rows:
            with self.subTest(cli_output=cli_output):
                with self.assertRaises(FixtureError):
                    self._check(cli_output, cli_output["exitCode"], b"x\n", b"", expected_exit=cli_output["exitCode"])

    def test_success_kind_is_bound_to_the_info_request_argv(self):
        # 終了コード0の比べ方は、Core実行環境・CLI基盤契約 §5.1の起動だけに使える。
        for cli_output, argv in [
            (self.HELP, ["check", "--full"]),
            (self.HELP, ["--version"]),
            (self.HELP, ["foo", "--help"]),
            (self.VERSION, ["--help"]),
            (self.VERSION, ["check", "--version"]),
            (self.VERSION, ["--version", "--version"]),
        ]:
            with self.subTest(argv=argv):
                with self.assertRaises(FixtureError):
                    self._check(cli_output, 0, b"bitz 1.0.0\n", b"", argv=argv)
        for argv in (["--help"], ["--help", "--no-such"], ["verify", "REQ-001", "--help"]):
            with self.subTest(argv=argv):
                self.assertEqual(self._check(self.HELP, 0, b"usage\n", b"", argv=argv), [])

    def test_help_accepts_any_non_empty_utf8_text_ending_with_newline(self):
        for stdout in (b"usage: bitz\n", "使い方\n\n操作\n".encode(), b"\n"):
            with self.subTest(stdout=stdout):
                self.assertEqual(self._check(self.HELP, 0, stdout, b""), [])

    def test_help_rejects_empty_unterminated_or_non_utf8_stdout(self):
        for stdout, word in ((b"", "空"), (b"usage: bitz", "改行"), (b"\xff\n", "UTF-8")):
            with self.subTest(stdout=stdout):
                differences = self._check(self.HELP, 0, stdout, b"")
                self.assertTrue(any(word in d for d in differences), differences)

    def test_help_rejects_stderr_output_and_other_exit_codes(self):
        self.assertTrue(any("標準エラー出力" in d for d in self._check(self.HELP, 0, b"usage\n", b"bitz: note\n")))
        self.assertTrue(any("exitCode" in d for d in self._check(self.HELP, 4, b"usage\n", b"")))

    def test_version_line_ignores_only_the_patch(self):
        """`stdoutVersionLine`: `<major>.<minor>`を`core.version`の期待値と比べ、パッチ部は比べない（適合fixture仕様 §3・§4）。"""
        for stdout in (b"bitz 2.3.4\n", b"bitz 2.3.0\n", b"bitz 2.3.5\n", b"bitz 2.3.123\n"):
            with self.subTest(stdout=stdout):
                self.assertEqual(self._check(self.VERSION, 0, stdout, b"", core_version="2.3.4"), [])

    def test_version_line_rejects_other_forms(self):
        rejected = (
            b"", b"bitz 2.3.4", b"bitz 2.3.4\n\n", b"bitz 2.3.4\nbitz 2.3.4\n", b"bitz 2.3.4\r\n", b"bitz 2.3.4 \n",
            b" bitz 2.3.4\n", b"2.3.4\n", b"bitz  2.3.4\n", b"bitz\t2.3.4\n", b"bitz version 2.3.4\n", b"Bitz 2.3.4\n",
            b"bitz 2.3\n", b"bitz 2.3.\n", b"bitz 2.3.4.0\n", b"bitz 2.3.x\n", b"bitz v2.3.4\n",
            b"bitz 2.3.4-rc.1\n", b"bitz 2.3.4+build.1\n", "bitz 2.3.\uff14\n".encode(), b"bitz 2.3.4\x00\n",
            b"bitz 2.4.4\n", b"bitz 3.3.4\n", b"bitz 02.3.4\n", b"bitz 2.03.4\n", b"bitz 23.4.4\n",
        )
        for stdout in rejected:
            with self.subTest(stdout=stdout):
                differences = self._check(self.VERSION, 0, stdout, b"", core_version="2.3.4")
                self.assertTrue(any("標準出力" in d for d in differences), differences)
        self.assertTrue(any("標準エラー出力" in d for d in self._check(self.VERSION, 0, b"bitz 2.3.4\n", b"\n", core_version="2.3.4")))
        self.assertTrue(any("exitCode" in d for d in self._check(self.VERSION, 4, b"bitz 2.3.4\n", b"", core_version="2.3.4")))

    def test_version_line_defaults_to_the_reviewed_doctor_core_version(self):
        """基準を省略すると、リポジトリの`doctor`のfixtureの期待結果の`core.version`を使う。"""
        doctor = json.loads((Path(__file__).resolve().parents[1] / "conformance/single/SINGLE-001/expected/doctor.json").read_text(encoding="utf-8"))
        self.assertEqual(expected_core_version(), doctor["core"]["version"])
        major, minor, patch = doctor["core"]["version"].split(".")
        self.assertEqual(self._check(self.VERSION, 0, f"bitz {major}.{minor}.{patch}\n".encode(), b""), [])
        self.assertEqual(self._check(self.VERSION, 0, f"bitz {major}.{minor}.{int(patch) + 1}\n".encode(), b""), [])
        self.assertNotEqual(self._check(self.VERSION, 0, f"bitz {major}.{int(minor) + 1}.{patch}\n".encode(), b""), [])

    def test_version_line_with_malformed_core_version_is_a_fixture_error(self):
        for core_version in ("2.3", "2.3.4-rc.1", "v2.3.4", ""):
            with self.subTest(core_version=core_version), self.assertRaises(FixtureError):
                self._check(self.VERSION, 0, b"bitz 2.3.4\n", b"", core_version=core_version)

    def test_malformed_cli_output_is_a_fixture_error(self):
        malformed = [
            {"exitCode": 0, "stderrLineCount": 0},
            {"exitCode": 0, "stdout": "", "stdoutNonEmptyText": True, "stderrLineCount": 0},
            {"exitCode": 0, "stdoutNonEmptyText": False, "stderrLineCount": 0},
            {"exitCode": 0, "stdoutVersionLine": False, "stderrLineCount": 0},
            {"exitCode": 0, "stdoutVersionLine": "bitz 1.0.0\n", "stderrLineCount": 0},
            {"exitCode": 0, "stdout": "bitz 1.0.0\n", "stdoutVersionLine": True, "stderrLineCount": 0},
            {"exitCode": 0, "stdoutNonEmptyText": True, "stdoutVersionLine": True, "stderrLineCount": 0},
            {"exitCode": 0, "stdoutVersionLine": True, "stderrLineCount": 0, "stderrPrefix": "bitz: "},
            {"exitCode": 0, "stdout": "x\n", "stderrLineCount": 0, "stderrPrefix": "bitz: "},
            {"exitCode": 4, "stdout": "", "stderrLineCount": 1, "stderrPrefix": "bitz: "},
            {"exitCode": 0, "stdout": "x\n", "stderrLineCount": -1},
        ]
        for cli_output in malformed:
            with self.subTest(cli_output=cli_output), self.assertRaises(FixtureError):
                self._check(cli_output, 0, b"x\n", b"")


class GitShimTests(unittest.TestCase):
    def test_version_argv_reports_faked_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            shim_dir = build_git_shim(Path(tmp) / "shim", "2.99.0")
            result = subprocess.run([str(shim_dir / "git"), "--version"], capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "git version 2.99.0\n")

    def test_other_argv_passed_through_to_real_git(self):
        with tempfile.TemporaryDirectory() as tmp:
            work_tree = Path(tmp) / "repo"
            work_tree.mkdir()
            subprocess.run(["git", "init", "--quiet"], cwd=work_tree, timeout=10, check=True)
            shim_dir = build_git_shim(Path(tmp) / "shim", "2.99.0")
            shimmed = subprocess.run([str(shim_dir / "git"), "rev-parse", "--is-inside-work-tree"],
                                      cwd=work_tree, capture_output=True, text=True, timeout=10)
            real = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"],
                                   cwd=work_tree, capture_output=True, text=True, timeout=10)
        self.assertEqual(shimmed.stdout, real.stdout)
        self.assertEqual(shimmed.returncode, real.returncode)


def _write_wheel(path, requires_dist=(), include_init=True, name="bitz", version="1.0.0"):
    with zipfile.ZipFile(path, "w") as archive:
        if include_init:
            archive.writestr(f"{name}/__init__.py", "")
        metadata_lines = [f"Metadata-Version: 2.1", f"Name: {name}", f"Version: {version}"]
        metadata_lines.extend(f"Requires-Dist: {requirement}" for requirement in requires_dist)
        archive.writestr(f"{name}-{version}.dist-info/METADATA", "\n".join(metadata_lines) + "\n")


class PackageCheckMetadataTests(unittest.TestCase):
    def _pyproject(self, root, requires_python='">=3.12"', with_script=True):
        script = 'bitz = "bitz.cli:main"' if with_script else ""
        (root / "pyproject.toml").write_text(
            "[project]\n"
            'name = "bitz"\n'
            f"requires-python = {requires_python}\n"
            + ('[project.scripts]\n' + script + "\n" if with_script else ""),
            encoding="utf-8")

    def test_accepted_when_name_script_wheel_and_venv_all_match(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._pyproject(root)
            wheel = root / "bitz-1.0.0-py3-none-any.whl"
            _write_wheel(wheel)
            venv = root / "venv"
            (venv / "bin").mkdir(parents=True)
            (venv / "bin" / "bitz").write_text("#!/bin/sh\n", encoding="utf-8")
            outcome, reasons = package_check.check("metadata", root, wheel, venv)
        self.assertEqual((outcome, reasons), ("accepted", []))

    def test_rejected_when_requires_python_excludes_312(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._pyproject(root, requires_python='"<3.10"')
            wheel = root / "bitz-1.0.0-py3-none-any.whl"
            _write_wheel(wheel)
            venv = root / "venv"
            (venv / "bin").mkdir(parents=True)
            (venv / "bin" / "bitz").write_text("#!/bin/sh\n", encoding="utf-8")
            outcome, reasons = package_check.check("metadata", root, wheel, venv)
        self.assertEqual(outcome, "rejected")
        self.assertTrue(any("requires-python" in reason for reason in reasons))

    def test_rejected_when_console_script_missing_from_venv(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._pyproject(root)
            wheel = root / "bitz-1.0.0-py3-none-any.whl"
            _write_wheel(wheel)
            venv = root / "venv"
            (venv / "bin").mkdir(parents=True)
            outcome, reasons = package_check.check("metadata", root, wheel, venv)
        self.assertEqual(outcome, "rejected")
        self.assertTrue(any("bin/bitz" in reason for reason in reasons))

    def test_wheel_only_input_is_incomparable_not_rejected(self):
        # ソースの木構造が無いと「検査できたが要件未達」(`rejected`)と「検査できない」(`error`)を
        # 区別できないため、harness側の`PackageCheckError`(比較不能)にする。
        with tempfile.TemporaryDirectory() as tmp:
            wheel = Path(tmp) / "bitz-1.0.0-py3-none-any.whl"
            _write_wheel(wheel)
            with self.assertRaises(package_check.PackageCheckError):
                package_check.check("metadata", None, wheel, Path(tmp) / "venv")

    def test_missing_pyproject_in_given_source_dir_is_incomparable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wheel = root / "bitz-1.0.0-py3-none-any.whl"
            _write_wheel(wheel)
            with self.assertRaises(package_check.PackageCheckError):
                package_check.check("metadata", root, wheel, root / "venv")


class PackageCheckDependenciesTests(unittest.TestCase):
    def _project(self, root, dependency="ruamel.yaml==0.18.6"):
        (root / "pyproject.toml").write_text(
            "[project]\nname = \"bitz\"\n" + f'dependencies = ["{dependency}"]\n', encoding="utf-8")

    def _lock(self, root, dep_name="ruamel-yaml", dep_version="0.18.6", extra_dependency=None):
        deps = [dep_name] if extra_dependency is None else [dep_name, extra_dependency]
        lines = ["[[package]]", 'name = "bitz"', 'version = "1.0.0"',
                 "dependencies = [" + ", ".join(f'{{ name = "{d}" }}' for d in deps) + "]", "",
                 "[[package]]", f'name = "{dep_name}"', f'version = "{dep_version}"']
        if extra_dependency:
            lines += ["", "[[package]]", f'name = "{extra_dependency}"', 'version = "1.0"']
        (root / "uv.lock").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _venv_with_dist_infos(self, root, names):
        site_packages = root / "venv" / "lib" / "python3.12" / "site-packages"
        site_packages.mkdir(parents=True)
        for name in names:
            (site_packages / name).mkdir()
        return root / "venv"

    def test_accepted_with_single_exact_pinned_yaml_dependency(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._project(root)
            self._lock(root)
            venv = self._venv_with_dist_infos(root, ["bitz-1.0.0.dist-info", "ruamel_yaml-0.18.6.dist-info"])
            outcome, reasons = package_check.check("dependencies", root, root / "unused.whl", venv)
        self.assertEqual((outcome, reasons), ("accepted", []))

    def test_rejected_when_dependency_is_not_exact_pin(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._project(root, dependency="ruamel.yaml>=0.18")
            self._lock(root)
            venv = self._venv_with_dist_infos(root, ["bitz-1.0.0.dist-info", "ruamel_yaml-0.18.6.dist-info"])
            outcome, reasons = package_check.check("dependencies", root, root / "unused.whl", venv)
        self.assertEqual(outcome, "rejected")
        self.assertTrue(any("厳密なバージョン固定" in reason for reason in reasons))

    def test_rejected_when_extra_runtime_dependency_present(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._project(root)
            self._lock(root, extra_dependency="extra-lib")
            venv = self._venv_with_dist_infos(
                root, ["bitz-1.0.0.dist-info", "ruamel_yaml-0.18.6.dist-info", "extra_lib-1.0.dist-info"])
            outcome, reasons = package_check.check("dependencies", root, root / "unused.whl", venv)
        self.assertEqual(outcome, "rejected")
        self.assertTrue(any("推移閉包" in reason for reason in reasons))

    def test_rejected_when_dist_info_count_does_not_match_venv(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._project(root)
            self._lock(root)
            venv = self._venv_with_dist_infos(
                root, ["bitz-1.0.0.dist-info", "ruamel_yaml-0.18.6.dist-info", "stray-1.0.dist-info"])
            outcome, reasons = package_check.check("dependencies", root, root / "unused.whl", venv)
        self.assertEqual(outcome, "rejected")
        self.assertTrue(any("dist-info" in reason for reason in reasons))

    def test_wheel_only_input_is_incomparable_not_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(package_check.PackageCheckError):
                package_check.check("dependencies", None, Path(tmp) / "unused.whl", Path(tmp) / "venv")

    def test_missing_uv_lock_in_given_source_dir_is_incomparable(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._project(root)
            with self.assertRaises(package_check.PackageCheckError):
                package_check.check("dependencies", root, root / "unused.whl", root / "venv")


if __name__ == "__main__":
    unittest.main()


class RunnerSelfCheckMutationTests(unittest.TestCase):
    """ADR-052 D5 代替（ADR-094）: 正常一致の通過と 1 箇所改変の検出を直接検証する。"""

    def test_diff_json_accepts_identical_and_rejects_single_field_mutation(self):
        expected = {"schemaVersion": "1.0", "operation": "check", "status": "passed", "diagnostics": []}
        self.assertEqual(diff_json(expected, dict(expected)), [])
        mutated = dict(expected, status="failed")
        diffs = diff_json(expected, mutated)
        self.assertTrue(diffs)

    def test_explicit_report_with_state_digest_allows_new_report_and_rejects_tamper(self):
        from conformance.runner import _compare_side_effects, _state_digest

        before = {
            "repository": {
                ".spec/bitz.yaml": {"kind": "file", "executable": False, "sha256": "a" * 64},
                ".spec/reports": {"kind": "directory"},
            },
            "git": {"status": "", "index": ""},
            "home": {},
            "cache": {},
            "temporary": {},
        }
        after_ok = {
            "repository": {
                ".spec/bitz.yaml": {"kind": "file", "executable": False, "sha256": "a" * 64},
                ".spec/reports": {"kind": "directory"},
                ".spec/reports/20260101T000000Z-check-0001.json": {"kind": "file", "executable": False, "sha256": "b" * 64},
            },
            "git": {"status": "?? .spec/reports/20260101T000000Z-check-0001.json\n", "index": ""},
            "home": {},
            "cache": {},
            "temporary": {},
        }
        report_spec = {
            "directory": ".spec/reports",
            "createdCount": 1,
            "namePattern": r"^[0-9]{8}T[0-9]{6}Z-check-[0-9]{4}\.json$",
            "temporaryFilesRemaining": 0,
        }
        resolved = {"policy": "explicit-report", "before": before, "after": before, "report": report_spec}
        expect = {"reportFileCount": 1}
        new_reports = [".spec/reports/20260101T000000Z-check-0001.json"]
        self.assertTrue(_state_digest(before).startswith("sha256:"))
        self.assertEqual(_compare_side_effects(resolved, expect, before, after_ok, new_reports), [])

        after_tampered = json.loads(json.dumps(after_ok))
        after_tampered["repository"][".spec/bitz.yaml"]["sha256"] = "c" * 64
        self.assertTrue(_compare_side_effects(resolved, expect, before, after_tampered, new_reports))
