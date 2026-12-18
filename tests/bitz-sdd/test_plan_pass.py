"""段階の通過の記録（spec/10_plan_pass.md）の、fixture で作れない部分の単体試験（spec/03_fixtureの形式.md §7）。

期待値は規範から決める。Core は偽の実行体を使い、Git は実際のリポジトリを作って確かめる。利用者と機械の Git の設定によらないように、
設定を切って実行する。
"""

from __future__ import annotations

import errno
import json
import os
import signal
import stat
import subprocess
import sys
import textwrap
import time
import unittest
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any
from unittest import mock

from bitz_sdd import gitutil, history, plan_pass, writer
from bitz_sdd.changes import ChangeSets
from bitz_sdd.gittree import ObjectReader, list_regular_files
from bitz_sdd.plans import scan_plans
from bitz_sdd.schemas import SCHEMA_FILES, Schemas
from bitz_sdd.writer import Replacement, WriteRefused

from sddtestlib import GIT_IDENTITY, SCHEMA_DIR, TempWorkspace, codes, run_cli
from test_plan_status import observation, quality_review, record_path

SCHEMAS = Schemas.load()
MIB = 1 << 20
PLAN = ".spec/plans/PLAN-001.md"
PLAN_PARTS = tuple(PLAN.split("/"))
CI = ".github/workflows/ci.yml"
AT = "2026-12-13"
DONE = "      - tasks: done\n"
LOOSE = "      - lint: clean\n"
MANUAL = "      - manual: 動作を見た\n"


def phase_text(phase_id: str, exit_lines: str = DONE, passed: str = "") -> str:
    """passed は、通過の記録のコミット。"""
    record = f'    passed:\n      commit: "{passed}"\n      at: "2026-12-01"\n      by: "hide"\n' if passed else ""
    return f"  - id: {phase_id}\n    title: 段階\n    exit:\n{exit_lines}{record}"


def plan_text(*phases: str, status: str = "active", body: str = "", plan_id: str = "PLAN-001") -> str:
    return f"---\nid: {plan_id}\ntitle: 計画\nstatus: {status}\nphases:\n{''.join(phases) or phase_text('P1')}---\n\n# {plan_id} 計画\n{body}"


def task_text(task_id: str = "TASK-001", phase_id: str | None = "P1", *, status: str = "done", risk: str = "Q1") -> str:
    place = f"x-plan: PLAN-001\nx-phase: {phase_id}\n" if phase_id is not None else ""
    return f"---\nid: {task_id}\nstatus: {status}\nchanges: [src/]\n{place}x-risk: {risk}\n---\n\n# {task_id}\n"


class PassCase(unittest.TestCase):
    OBJECT_FORMAT = "sha1"

    def setUp(self) -> None:
        self.ws = TempWorkspace()
        self.addCleanup(self.ws.cleanup)
        patch = mock.patch.dict(os.environ, {**GIT_IDENTITY, "GIT_CEILING_DIRECTORIES": str(self.ws.tmp)})
        patch.start()
        self.addCleanup(patch.stop)
        self.core = self.make_core()
        self.git("init", "-q", f"--object-format={self.OBJECT_FORMAT}")
        self.git("symbolic-ref", "HEAD", "refs/heads/main")
        self.ws.write(CI, "strict\n")
        self.ws.write("src/a.py", "1\n")

    def make_core(self) -> str:
        """`verify` では、今のコミットで通過した結果を返す Core。"""
        script = self.ws.tmp / "core.py"
        script.write_text(
            textwrap.dedent(
                """\
                import json, subprocess, sys
                if sys.argv[1] == "doctor":
                    print(json.dumps({"checks": [{"name": "plugin", "status": "passed"}]}))
                elif sys.argv[1] == "check":
                    print(json.dumps({"status": "passed"}))
                else:
                    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
                    revision = {"commit": head, "dirty": False}
                    print(json.dumps({"operation": "verify", "status": "passed", "revision": revision, "commands": []}))
                """
            ),
            encoding="utf-8",
        )
        return f"{sys.executable} {script}"

    def git(self, *args: str) -> str:
        return self.ws.git(*args).strip()

    def commit(self, **files: str) -> str:
        """今の変更をコミットする。files のキーは PLAN、CI、T1、T2 である。"""
        names = {"PLAN": PLAN, "CI": CI, "T1": ".spec/tasks/TASK-001.md", "T2": ".spec/tasks/TASK-002.md"}
        for name, text in files.items():
            self.ws.write(names[name], text)
        self.ws.commit_all("c")
        return self.git("rev-parse", "HEAD")

    def switch(self, branch: str, start: str | None = None) -> None:
        self.git("checkout", "-q", *(["-b", branch, start] if start is not None else [branch]))

    def merge(self, branch: str, *options: str, **files: str) -> str:
        """合流する。files があれば、合流のコミットの中で書き換える。"""
        self.git("merge", "-q", "--no-ff", "--no-commit", *options, branch)
        return self.commit(**files)

    def run_json(self, argv: list[str], code: int, schemas: Schemas | None = None) -> dict[str, Any]:
        found, out, err = run_cli([*argv, "--format", "json"], self.ws.root, self.core, schemas)
        self.assertEqual(found, code, out + err)
        result = json.loads(out)
        validator = SCHEMAS.plan_pass_validator if argv[0] == "plan" and argv[1] == "pass" else SCHEMAS.write_result_validator
        self.assertEqual([error.message for error in validator.iter_errors(result)], [])
        return result

    def view(self, phase_id: str = "P1", code: int = 0, schemas: Schemas | None = None) -> dict[str, Any]:
        return self.run_json(["plan", "pass", "PLAN-001", phase_id], code, schemas)

    def record(self, *confirms: str, phase_id: str = "P1", code: int = 0, at: str | None = AT) -> dict[str, Any]:
        argv = ["plan", "pass", "PLAN-001", phase_id, "--by", "hide", "--commit", self.git("rev-parse", "HEAD")]
        argv += [part for confirm in confirms for part in ("--confirm", confirm)]
        return self.run_json([*argv, "--at", at] if at is not None else argv, code)

    def paths(self, result: dict[str, Any]) -> list[str]:
        return [path for item in result["confirmations"] for path in item["paths"]]

    def shown(self, phase_id: str = "P1") -> list[str]:
        """検査の変更の中身を見るコマンドの出力。JSON の argv と、text の引用を bash で起動した結果が同じことも確かめる。"""
        argv = ["plan", "pass", "PLAN-001", phase_id]
        commands = json.loads(run_cli([*argv, "--format", "json"], self.ws.root, self.core)[1])["changeCommands"]
        _, text, _ = run_cli(argv, self.ws.root, self.core)
        lines = [line for line in text.splitlines() if line.startswith("  git ")]
        self.assertEqual(len(lines), len(commands), text)
        outputs = []
        for command, line in zip(commands, lines):
            found = [
                subprocess.run(run, cwd=self.ws.root, capture_output=True, check=True).stdout for run in (command, ["bash", "-c", line])
            ]
            self.assertEqual(found[0], found[1], line)
            outputs.append(found[0].decode("utf-8", "surrogateescape"))
        return outputs

    def causes(self, result: dict[str, Any]) -> list[tuple[str | None, str, list[str]]]:
        return [(item["task"], cause["cause"], cause["ids"]) for item in result["confirmations"] for cause in item["causes"]]

    @contextmanager
    def git_changed(self, change: Callable[[tuple[str, ...]], tuple[str, ...] | None]) -> Iterator[None]:
        """Git の起動の引数を変える（None なら起動せず、空の出力とする）。引数を外すと落ちることを確かめるため。"""
        real = gitutil.run_git

        def run(cwd: Path, *args: str, stdin: bytes | None = None) -> bytes:
            changed = change(args)
            return b"" if changed is None else real(cwd, *changed, stdin=stdin)

        with mock.patch.object(gitutil, "run_git", run):
            yield

    def without(self, argument: str) -> Any:
        return self.git_changed(lambda args: tuple(arg for arg in args if arg != argument))

    def leftovers(self) -> list[str]:
        return [path.name for path in (self.ws.root / ".spec/plans").iterdir() if path.name != "PLAN-001.md"]


class Merges(PassCase):
    """枝の合流（§3.2〜§3.4）。"""

    def test_conditions_loosened_and_restored_on_a_branch(self) -> None:
        first = self.commit(PLAN=plan_text(), T1=task_text())
        self.switch("side", first)
        loose = self.commit(PLAN=plan_text(phase_text("P1", LOOSE)))
        strict = self.commit(PLAN=plan_text())
        self.switch("main")
        self.commit(CI="strict\n# a\n")
        self.merge("side")
        rows = self.view()["exitHistory"]
        self.assertEqual([row["commit"] for row in rows], [first, loose, strict])
        with self.without("--full-history"):
            self.assertEqual(len(self.view()["exitHistory"]), 1)

    def test_tasks_moved_and_restored_on_a_branch(self) -> None:
        plan = plan_text(phase_text("P1"), phase_text("P2"))
        first = self.commit(PLAN=plan, T1=task_text())
        self.switch("side", first)
        self.commit(T1=task_text(phase_id="P2", risk="Q3"))
        self.commit(T1=task_text())
        self.switch("main")
        self.ws.write("src/a.py", "2\n")
        self.commit()
        self.merge("side")
        expected = [("TASK-001", "joined", ["PLAN-001/P2"]), ("TASK-001", "risk-lowered", [])]
        self.assertEqual(self.causes(self.view()), expected)
        with self.without("--full-history"):
            self.assertEqual(self.causes(self.view()), [])

    def test_checks_loosened_and_restored_on_a_branch(self) -> None:
        first = self.commit(PLAN=plan_text(), T1=task_text())
        self.ws.write("src/a.py", "2\n")
        self.commit()
        self.switch("side", first)
        self.commit(CI="loose\n")
        self.commit(CI="strict\n")
        self.switch("main")
        self.merge("side")
        # X が最初のコミットなので、X で足したほかの検査のファイルも並ぶ
        self.assertIn(CI, self.paths(self.view()))
        self.assertIn("-strict\n+loose\n", self.shown()[0])

    def activated_after_the_checks(self) -> str:
        """検査を置いてから PLAN を active にし、X 自身の変更に検査が入らないようにする。"""
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        return self.commit(PLAN=plan_text())

    def test_changes_made_by_hand_in_merges(self) -> None:
        """2つの合流で検査を緩めて戻すと、間のほかのコミットにも、始まりとの差にも現れない。"""
        start = self.activated_after_the_checks()
        for number, text in enumerate(("loose\n", "strict\n")):
            self.switch(f"side{number}", start)
            self.ws.write(f"src/{number}.py", "1\n")
            self.commit()
            self.switch("main")
            self.ws.write(f"src/main{number}.py", "1\n")
            self.commit()
            self.merge(f"side{number}", CI=text)
        self.assertEqual(self.paths(self.view()), [CI])
        with self.without("-c"):
            self.assertEqual(self.paths(self.view()), [])

    def test_changes_discarded_by_a_merge(self) -> None:
        """古い枝の検査を選んだ合流は、どの親とも違うファイルがないので、始まりとの差でだけ分かる。"""
        old = self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.commit(CI="stricter\n")
        self.commit(PLAN=plan_text())
        self.switch("side", old)
        self.ws.write("src/a.py", "2\n")
        self.commit()
        self.merge("main", "-s", "ours", PLAN=plan_text())
        self.assertEqual((self.ws.root / CI).read_text(), "strict\n")
        self.assertEqual(self.paths(self.view()), [CI])
        with self.git_changed(lambda args: None if args[0] == "diff-tree" and "--stdin" not in args else args):
            self.assertEqual(self.paths(self.view()), [])
        # 案内のどのコマンドでも、捨てた変更の中身が見える
        for output in self.shown():
            self.assertIn("-stricter", output)

    def test_activated_by_a_merge_commit(self) -> None:
        """X が合流のコミットなら、X の第1親（合流した側）と比べる。C の版が履歴の単純化で並びにない場合も、条件の履歴に入る。"""
        old = self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.switch("side", old)
        self.ws.write("src/a.py", "2\n")
        self.commit()
        self.switch("main")
        self.commit(CI="stricter\n")
        active = self.merge("side", CI="strict\n", PLAN=plan_text())
        result = self.view()
        self.assertEqual(result["since"], {"commit": active, "reason": "activated"})
        self.assertEqual(self.paths(result), [CI])
        commands = result["changeCommands"]
        self.assertEqual(commands[0][commands[0].index(active) :], [active, "--not", f"{active}^@", "--", CI])
        self.assertEqual([command[-4:] for command in commands[1:]], [[self.git("rev-parse", f"{active}^1"), active, "--", CI]])
        for output in self.shown():
            self.assertIn("-stricter", output)

    def test_exit_discarded_by_a_merge(self) -> None:
        """枝の条件を捨てて、もう一方の条件を選んだ合流の版が、履歴の最後の項目になる。"""
        start = self.commit(PLAN=plan_text(), T1=task_text())
        self.switch("side", start)
        self.ws.write("src/side.py", "1\n")
        self.commit()
        self.switch("main")
        loose = self.commit(PLAN=plan_text(phase_text("P1", LOOSE)))
        self.switch("side")
        head = self.merge("main", "-s", "ours")
        self.assertEqual([row["commit"] for row in self.view()["exitHistory"]], [start, loose, head])

    def test_the_same_paths_as_the_commands_of_the_specification(self) -> None:
        """まとめて読んだ差が、規範のコマンドをコミットごとに起動した結果と同じ。"""
        self.commit(PLAN=plan_text(), T1=task_text())
        self.switch("side", "main")
        self.ws.write("side 日本\n語.txt", "1")
        self.commit(CI="side\n")
        self.switch("main")
        self.ws.write("main.txt", "1")
        self.commit()
        self.merge("side", CI="merged\n")
        (self.ws.root / "main.txt").rename(self.ws.root / "renamed.txt")
        head = self.commit()
        plan = scan_plans(self.ws.root, SCHEMAS).documents[0]
        with ObjectReader(self.ws.root) as reader:
            found = history.PlanHistory(reader, ChangeSets(self.ws.root, SCHEMAS), self.ws.root, SCHEMAS, plan, "P1", head)
            paths = found.changed_paths([])
        options = "--root -r -c --name-only --no-renames --no-relative --ignore-submodules=none --no-commit-id -z".split()
        expected = {
            path
            for commit in self.git("rev-list", "HEAD").split()
            for path in self.ws.git("diff-tree", *options, commit).split("\0")
            if path
        }
        self.assertEqual(paths, sorted(expected))
        self.assertLessEqual({"side 日本\n語.txt", "main.txt", "renamed.txt", CI}, expected)

    def test_tasks_on_a_draft_branch_are_not_counted(self) -> None:
        phases = (phase_text("P1"), phase_text("P2"))
        draft = self.commit(PLAN=plan_text(*phases, status="draft"), T1=task_text())
        active = self.commit(PLAN=plan_text(*phases))
        for name, start, expected in (
            ("下書きの枝", draft, []),
            ("active の枝", active, [("TASK-001", "joined", ["PLAN-001/P2"])]),
        ):
            with self.subTest(name=name):
                branch = f"side{len(expected)}"
                self.switch(branch, start)
                self.commit(T1=task_text(phase_id="P2"))
                self.commit(T1=task_text())
                self.switch("main")
                self.merge(branch)
                self.assertEqual(self.causes(self.view()), expected)


class RecordsOfOtherBranches(PassCase):
    """別の枝で採った記録のコミットとの差（§3.3 の3）。"""

    def use_record(self, commit: str) -> None:
        self.ws.write(record_path(commit), json.dumps(observation(commit)))
        self.commit()

    def test_discarded_branch(self) -> None:
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        active = self.commit(PLAN=plan_text())
        self.switch("side", active)
        loose = self.commit(CI="loose\n")
        self.switch("main")
        self.assertEqual(self.paths(self.view()), [])
        self.use_record(loose)
        self.assertEqual(self.paths(self.view()), [CI])

    def test_old_branch(self) -> None:
        """PLAN を active にする前に分かれた枝の、まだ検査が緩かったときの記録。"""
        old = self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.commit(CI="stricter\n")
        self.commit(PLAN=plan_text())
        self.switch("side", old)
        self.ws.write("other.txt", "1")
        record = self.commit()
        self.switch("main")
        self.use_record(record)
        self.assertEqual(self.paths(self.view()), [CI])

    def test_text_tells_how_to_see_the_changes(self) -> None:
        """text の案内のコマンドで、合流と X 自身の変更と、使った記録のコミットとの差を見られる。"""
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        active = self.commit(PLAN=plan_text(phase_text("P1", MANUAL)), CI="first\n")
        self.switch("side", active)
        loose = self.commit(CI="on the side\n")
        self.switch("main")
        self.commit(CI="last\n")
        self.use_record(loose)
        _, out, _ = run_cli(["plan", "pass", "PLAN-001", "P1"], self.ws.root, self.core)
        outputs = self.shown()
        self.assertEqual(len(outputs), 3, out)  # 間のコミット、X の第1親との差、使った記録のコミットとの差
        for part in ("+first", "+last"):
            self.assertIn(part, outputs[0])
        self.assertIn("-on the side", outputs[2])
        head = self.git("rev-parse", "HEAD")
        self.assertIn(f"plan pass PLAN-001 P1 --by '<名前>' --commit {head} --confirm '1=<文>' --confirm '2=<文>'", out)
        for part in ("動作を見た", CI, active):
            self.assertIn(part, out)


class ChangeCommands(PassCase):
    """検査の変更の中身を見るコマンド（§7）を実際に起動して、中身が見えること。"""

    def activate(self) -> str:
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        return self.commit(PLAN=plan_text())

    def test_argv(self) -> None:
        start = self.activate()
        self.assertEqual(self.view()["changeCommands"], [])  # 検査の変更がなければ、コマンドもない
        head = self.commit(CI="loose\n")
        common = ["--ignore-submodules=none", "--text", "--no-ext-diff", "--no-textconv", "--no-renames"]
        log = ["git", "-c", "log.showRoot=true", "-c", "log.follow=false", "-c", "core.quotePath=false", "--literal-pathspecs", "log", "-p", "--diff-merges=separate", "--full-history"]
        diff = ["git", "-c", "core.quotePath=false", "--literal-pathspecs", "diff"]
        before = self.git("rev-parse", f"{start}^")
        self.assertEqual(
            self.view()["changeCommands"],
            [[*log, *common, head, "--not", f"{start}^@", "--", CI], [*diff, *common, before, head, "--", CI]],
        )

    def test_temporarily_protected_checks_and_restored_tests(self) -> None:
        """途中でだけ保護した検査と、名前も変えて試験を付け替えた文書を、元に戻しても示す。"""
        config = ".spec/extensions/bitz-sdd.yaml"
        plain = 'schemaVersion: "1.0"\n'
        req = ".spec/requirements/REQ-001.md"
        renamed = ".spec/requirements/REQ-001-other.md"
        original = "---\nid: REQ-001\nstatus: approved\ntests:\n  - path: strict.py\n---\n"
        self.ws.write(config, plain)
        self.ws.write(req, original)
        self.activate()
        self.ws.write(config, plain + "protectedChecks:\n  paths: [protected.py]\n")
        (self.ws.root / req).rename(self.ws.root / renamed)
        self.ws.write(renamed, original.replace("strict.py", "loose.py"))
        self.commit()
        self.ws.write("protected.py", "temporary-check\n")
        self.ws.write("loose.py", "temporary-test\n")
        self.ws.write("other.py", "unrelated\n")
        self.commit()
        (self.ws.root / renamed).rename(self.ws.root / req)
        self.ws.write(req, original)
        self.ws.write(config, plain)
        self.commit()
        self.assertEqual(self.paths(self.view()), sorted([config, req, renamed, "protected.py", "loose.py"]))
        log = self.shown()[0]
        for change in ("+temporary-check", "+temporary-test", "+  - path: loose.py", "-  - path: loose.py"):
            self.assertIn(change, log)

    def test_after_the_previous_phase(self) -> None:
        """前の段階を通過したコミットからなら、範囲は `<S>..<C>` の1つの引数になる。"""
        first = self.commit(PLAN=plan_text(phase_text("P1"), phase_text("P2")), T1=task_text())
        self.commit(PLAN=plan_text(phase_text("P1", passed=first), phase_text("P2")), T2=task_text("TASK-002", "P2"))
        head = self.commit(CI="loose\n")
        commands = self.view("P2")["changeCommands"]
        self.assertEqual([command[-3:] for command in commands], [[f"{first}..{head}", "--", CI], [head, "--", CI]])
        self.assertEqual(commands[1][-4], first)
        for output in self.shown("P2"):
            self.assertIn("+loose", output)

    def test_loosened_on_a_branch_and_discarded_by_the_merge(self) -> None:
        """枝の変更を捨てた合流は始まりとの差に出ないので、合流のコミットと枝の側の親との差で見せる。"""
        start = self.activate()
        self.switch("side", start)
        side = self.commit(CI="loose\n")
        self.switch("main")
        self.ws.write("src/a.py", "2\n")
        self.commit()
        merge = self.merge("side", "-s", "ours")
        for setting in (None, "first-parent", "off", "cc"):
            with self.subTest(setting=setting):
                if setting is not None:
                    self.git("config", "log.diffMerges", setting)
                log, diff = self.shown()
                self.assertIn(f"commit {merge} (from {side})", log)
                self.assertIn("-loose\n+strict\n", log)
                self.assertNotIn("loose", diff)

    def test_renamed_checks_show_their_contents(self) -> None:
        """名前だけを変えて検査にしたファイルも、`rename` の1行でなく中身を見せる。"""
        self.ws.write("memo.yml", "contents\n")
        self.commit(PLAN=plan_text(), T1=task_text())
        (self.ws.root / ".github/workflows").mkdir(parents=True, exist_ok=True)
        self.git("mv", "memo.yml", ".github/workflows/new.yml")
        self.git("commit", "-q", "--no-verify", "-m", "c")
        for name, value in (("log.follow", "true"), ("diff.renames", "true")):
            self.git("config", name, value)
        for output in self.shown():
            self.assertIn("+contents\n", output)

    def test_submodule_with_ignore_all(self) -> None:
        self.ws.write(".spec/extensions/bitz-sdd.yaml", 'schemaVersion: "1.0"\nprotectedChecks:\n  paths: [lib]\n')
        self.ws.write(".gitmodules", '[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n\tignore = all\n')
        (self.ws.root / "lib").mkdir()
        self.git("-C", "lib", "init", "-q")

        def advance(text: str) -> str:
            (self.ws.root / "lib/x.py").write_text(text)
            self.git("-C", "lib", "add", "--", "x.py")
            self.git("-C", "lib", "commit", "-q", "--no-verify", "-m", "c")
            # 新しい Git（2.56.1 で確認）の `git add` は、`ignore = all` のサブモジュールを、`--force` がなければ黙って飛ばす
            self.git("add", "--force", "--", "lib")
            return self.git("-C", "lib", "rev-parse", "HEAD")

        old = advance("1")
        self.activate()
        new = advance("2")
        self.commit()
        self.git("config", "diff.ignoreSubmodules", "all")
        for output in self.shown():
            self.assertIn(f"-Subproject commit {old}\n+Subproject commit {new}\n", output)

    def test_attributes_and_settings_do_not_hide_the_contents(self) -> None:
        self.ws.write(".gitattributes", ".github/workflows/* -diff\n*.sh diff=hidden\n")
        self.ws.write(".spec/extensions/bitz-sdd.yaml", 'schemaVersion: "1.0"\nprotectedChecks:\n  paths: [check.sh]\n')
        self.activate()
        self.ws.write("check.sh", "exit 0\n")
        self.commit(CI="loose\n")
        hide = self.ws.tmp / "hide.sh"
        hide.write_text("#!/bin/sh\necho hidden\n", encoding="utf-8")
        hide.chmod(0o755)
        for name in ("diff.external", "diff.hidden.command", "diff.hidden.textconv"):
            self.git("config", name, str(hide))
        for output in self.shown():
            self.assertIn("-strict\n+loose\n", output)
            self.assertIn("+exit 0\n", output)
            self.assertNotIn("hidden", output)

    def test_first_commit_is_shown_even_if_the_root_is_hidden_by_a_setting(self) -> None:
        """X が最初のコミットなら、比べる親がないので、`git log` だけで中身を見せる。"""
        self.commit(PLAN=plan_text(), T1=task_text())
        self.git("config", "log.showRoot", "false")
        (output,) = self.shown()
        self.assertIn("+strict\n", output)

    def test_paths_that_need_quoting(self) -> None:
        self.activate()
        directory = os.fsencode(self.ws.root / ".github/workflows")
        os.makedirs(directory, exist_ok=True)
        names = ["検査 一.yml", "*.yml", "it's\\.yml", "改\n行'\\\t.yml", "\x85\u2028.yml", "$(touch x)`!.yml", os.fsdecode(b"\xff\xfe1.yml")]
        for number, name in enumerate(names):
            with open(os.path.join(directory, os.fsencode(name)), "wb") as stream:
                stream.write(b"contents-%d\n" % number)
        self.git("add", "--", ".github/workflows")
        self.git("commit", "-q", "--no-verify", "-m", "c")
        paths = [f".github/workflows/{name}" for name in names]
        self.assertEqual(self.paths(self.view()), sorted(paths))
        # 実際の標準出力では、UTF-8 で表せないバイトを \udcXX の6文字で書く
        done = subprocess.run(
            [sys.executable, "-m", "bitz_sdd", "plan", "pass", "PLAN-001", "P1", "--format", "json"],
            cwd=self.ws.root,
            env={**os.environ, "BITZ_SDD_CORE": self.core},
            capture_output=True,
            check=True,
        )
        self.assertEqual(done.stdout.count(rb'".github/workflows/\udcff\udcfe1.yml"'), 3)  # paths と、2つのコマンド
        self.assertEqual(self.paths(json.loads(done.stdout.decode("utf-8"))), sorted(paths))
        _, text, _ = run_cli(["plan", "pass", "PLAN-001", "P1"], self.ws.root, self.core)
        self.assertIn(r"$'.github/workflows/改\x0a行\'\\\x09.yml'", text)
        self.assertIn(r"$'.github/workflows/\xff\xfe1.yml'", text)
        for output in self.shown():
            for number in range(len(names)):
                self.assertIn(f"+contents-{number}\n", output)
            self.assertIn("b/.github/workflows/検査 一.yml", output)
        # 1つずつ渡しても、その名前のファイルだけに当たる（`*` を型として読まない）
        diff = self.view()["changeCommands"][1]
        for number, path in enumerate(paths):
            found = subprocess.run([*diff[: diff.index("--") + 1], path], cwd=self.ws.root, capture_output=True, check=True).stdout
            self.assertEqual([i for i in range(len(names)) if b"contents-%d" % i in found], [number])


class Confirmations(PassCase):
    """確認の照らし合わせ（§6）と、その案内（§7）。"""

    def test_missing_numbers(self) -> None:
        manual = "".join(f"      - manual: 条件{number}\n" for number in range(1, 5))
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.commit(PLAN=plan_text(phase_text("P1", DONE + manual)))
        result = self.record("2=見た", code=1)
        self.assertEqual((result["status"], result["ready"]), ("failed", True))
        self.assertEqual(codes(result), [("EXT-CONFIRM-MISSING", PLAN, None)])
        self.assertIn("1、3、4", result["diagnostics"][0]["message"])
        self.assertEqual([item["result"] for item in result["confirmations"]], [None, "見た", None, None])
        # 番号の誤りがあれば、足りない番号は見ない
        result = self.record("2=見た", "9=見た", code=1)
        self.assertEqual(codes(result), [("EXT-CONFIRM-INVALID", PLAN, None)])
        self.assertEqual({item["result"] for item in result["confirmations"]}, {None})
        # 条件を満たしていなくても、足りない番号を示す
        self.commit(T1=task_text(status="open"))
        result = self.record("1=見た", code=1)
        self.assertFalse(result["ready"])
        self.assertEqual(codes(result), [("EXT-CONFIRM-MISSING", PLAN, None)])
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_text_tells_why_nothing_was_written(self) -> None:
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        head = self.commit(PLAN=plan_text(phase_text("P1", DONE + MANUAL)))
        record = ["plan", "pass", "PLAN-001", "P1", "--by", "hide", "--commit", head, "--at", AT]
        _, out, _ = run_cli(record, self.ws.root, self.core)
        self.assertIn("failed（人の確認が足りない。", out)
        self.assertNotIn("調べていない", out)
        _, out, _ = run_cli([*record, "--confirm", "2=見た"], self.ws.root, self.core)
        self.assertIn("人の確認が無効なので、下見からやり直す", out)
        self.commit(T1=task_text(status="open"))
        _, out, _ = run_cli(record, self.ws.root, self.core)
        self.assertIn("段階の条件を満たしていない。", out)
        self.assertIn("人の確認が無効なので、下見からやり直す", out)
        _, out, _ = run_cli(record[:4], self.ws.root, self.core)
        self.assertIn("failed（段階の条件を満たしていない", out)
        broken = self.ws.tmp / "failing.py"
        broken.write_text((self.ws.tmp / "core.py").read_text(encoding="utf-8").replace('{"status": "passed"}))\nelse', '{"status": "failed"}))\nelse'), encoding="utf-8")
        _, out, _ = run_cli(record[:4], self.ws.root, f"{sys.executable} {broken}")
        self.assertIn("TASK と検査の変更を調べていない", out)

    def test_text_without_items(self) -> None:
        """確認が要る項目がなくても、人の判断が要ることを書く。"""
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        head = self.commit(PLAN=plan_text())
        _, out, _ = run_cli(["plan", "pass", "PLAN-001", "P1"], self.ws.root, self.core)
        self.assertIn("条件の結果を見て、次へ進めると人が判断してから", out)
        self.assertNotIn("上の項目を確かめて", out)
        self.assertIn(f"plan pass PLAN-001 P1 --by '<名前>' --commit {head}\n", out)


class AllPhases(PassCase):
    """`record verify --plan --all-phases`（§9）。"""

    VERIFY = "      - verify: {scope: phase}\n"

    def prepare(self, *passed: str, named: str = "TASK-001") -> None:
        """P1 は TASK-001、P2 は TASK-002（と named）、P3 は TASK-003 の記録を求める。passed の段階は、通過の記録がある。"""
        exits = {"P1": self.VERIFY, "P2": f"{self.VERIFY}      - verify: {{ids: [{named}]}}\n", "P3": "      - quality: {scope: phase}\n"}
        phases = [phase_text(phase_id, lines, "a" * 40 if phase_id in passed else "") for phase_id, lines in exits.items()]
        self.ws.write(".spec/tasks/TASK-003.md", task_text("TASK-003", "P3"))
        self.commit(PLAN=plan_text(*phases), T1=task_text(), T2=task_text("TASK-002", "P2"))

    def tasks(self, *options: str) -> list[str]:
        """選んだ TASK。記録は取り消して、次の確かめに残さない。"""
        result = self.run_json(["record", "verify", "--plan", "PLAN-001", *options], 0)
        for row in result["records"]:
            (self.ws.root / row["path"]).unlink()
        return [row["task"] for row in result["records"]]

    def test_phases(self) -> None:
        for passed, usual, every in (
            ((), ["TASK-001"], ["TASK-001"]),
            (("P1",), ["TASK-001", "TASK-002"], ["TASK-001", "TASK-002"]),
            (("P1", "P2"), ["TASK-003"], ["TASK-001", "TASK-002", "TASK-003"]),
            (("P1", "P2", "P3"), [], ["TASK-001", "TASK-002", "TASK-003"]),
            # 今の段階より後の段階は、通過の記録があっても見ない
            (("P3",), ["TASK-001"], ["TASK-001"]),
        ):
            with self.subTest(passed=passed):
                self.prepare(*passed)
                self.assertEqual(self.tasks(), usual)
                self.assertEqual(self.tasks("--all-phases"), every)

    def test_records_made_stale_by_a_later_phase(self) -> None:
        self.prepare("P1", "P2", named="TASK-002")
        self.run_json(["record", "verify", "--plan", "PLAN-001", "--all-phases"], 0)
        self.commit()
        self.assertEqual(self.tasks("--all-phases"), [])
        _, out, _ = run_cli(["record", "verify", "--plan", "PLAN-001", "--all-phases"], self.ws.root, self.core)
        self.assertIn("最初の段階から今の段階まで", out)
        self.ws.write("src/a.py", "2\n")
        self.commit(T1=task_text(status="cancelled"))
        self.assertEqual(self.tasks("--all-phases"), ["TASK-002", "TASK-003"])

    def test_named_task_that_does_not_exist(self) -> None:
        self.prepare("P1", "P2", named="TASK-009")
        self.assertEqual(self.tasks(), ["TASK-003"])
        result = self.run_json(["record", "verify", "--plan", "PLAN-001", "--all-phases"], 3)
        self.assertEqual(codes(result), [("EXT-TARGET-UNAVAILABLE", None, None)])
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_named_tasks_of_every_phase_are_reported_together(self) -> None:
        """前の段階にない TASK があっても止まらず、後の段階の、文書が2つある TASK も合わせて返す。"""
        phases = [
            phase_text("P1", "      - verify: {ids: [TASK-009, TASK-001]}\n", "a" * 40),
            phase_text("P2", "      - verify: {ids: [TASK-002]}\n", "a" * 40),
            phase_text("P3", "      - verify: {ids: [TASK-008]}\n"),
            phase_text("P4", "      - verify: {ids: [TASK-007]}\n"),  # 今の段階より後なので見ない
        ]
        self.ws.write(".spec/tasks/TASK-002-b.md", task_text("TASK-002", "P2"))
        self.commit(PLAN=plan_text(*phases), T1=task_text(), T2=task_text("TASK-002", "P2"))
        argv = ["record", "verify", "--plan", "PLAN-001"]
        missing = ("EXT-TARGET-UNAVAILABLE", None, None)
        result = self.run_json(argv, 3)
        self.assertEqual(codes(result), [missing])
        self.assertNotIn("TASK-009", result["diagnostics"][0]["message"])
        result = self.run_json([*argv, "--all-phases"], 3)
        doubled = [("EXT-TARGET-UNAVAILABLE", f".spec/tasks/{name}.md", None) for name in ("TASK-002-b", "TASK-002")]
        self.assertEqual(codes(result), [missing, *doubled])
        for task_id in ("TASK-008", "TASK-009"):
            self.assertIn(task_id, result["diagnostics"][0]["message"])
        self.assertNotIn("TASK-007", result["diagnostics"][0]["message"])
        self.assertEqual((result["written"], result["records"]), ([], []))
        self.assertEqual(self.git("status", "--porcelain"), "")


class Start(PassCase):
    """段階の始まり（§3.1）。"""

    def test_passed_commit_that_is_not_before_the_record(self) -> None:
        """記録した版より後に合流した枝のコミットは、対象のコミットの祖先でも、始まりに使わない。"""
        first = self.commit(PLAN=plan_text(phase_text("P1"), phase_text("P2")), T1=task_text())
        self.switch("side", first)
        self.ws.write("src/side.py", "1\n")
        side = self.commit()
        self.switch("main")
        for commit, reason in ((side, "activated"), (first, "previous-phase")):
            with self.subTest(reason=reason):
                self.switch(reason, first)
                self.commit(PLAN=plan_text(phase_text("P1", passed=commit), phase_text("P2")), T2=task_text("TASK-002", "P2"))
                self.merge("side")
                self.assertEqual(self.view("P2")["since"], {"commit": first, "reason": reason})

    def test_dates_that_go_backwards(self) -> None:
        """コミットの日時が逆転しても、前の段階の始まりを見失わない。"""
        dates = iter(["2026-01-01T10:00:00+00:00", "2026-01-01T11:00:00+00:00", *["2026-01-01T09:00:00+00:00"] * 12])

        def commit(**files: str) -> str:
            with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": next(dates)}):
                for name, text in files.items():
                    self.ws.write({"PLAN": PLAN, "CI": CI, "T1": ".spec/tasks/TASK-001.md", "src": "src/a.py"}[name], text)
                self.git("add", "--", ".spec", ".github", "src")
                self.git("commit", "-q", "-m", "c")
                return self.git("rev-parse", "HEAD")

        commit(PLAN=plan_text(phase_text("P1"), phase_text("P2")), T1=task_text())
        passed = commit(src="passed\n")
        commit(PLAN=plan_text(phase_text("P1", passed=passed), phase_text("P2")))
        for number in range(9):
            commit(src=f"{number}\n")
        # P2 の TASK はないので、条件は満たさない
        self.assertEqual(self.view("P2", code=1)["since"], {"commit": passed, "reason": "previous-phase"})

    def test_passed_commit_that_does_not_name_a_commit(self) -> None:
        first = self.commit(PLAN=plan_text(phase_text("P1"), phase_text("P2")), T1=task_text())
        for value in (self.git("rev-parse", f"{first}^{{tree}}"), "0" * 40, "0" * 64):
            with self.subTest(value=value):
                self.commit(PLAN=plan_text(phase_text("P1", passed=value), phase_text("P2")), T2=task_text("TASK-002", "P2"))
                self.assertEqual(self.view("P2")["since"], {"commit": first, "reason": "activated"})
        self.commit(PLAN=plan_text(phase_text("P1", passed=first), phase_text("P2")))
        # 記録の値を書き換えた履歴が残っているので、正しい値へ戻しても使わない
        self.assertEqual(self.view("P2")["since"]["reason"], "activated")


class Repositories(PassCase):
    """リポジトリの種類と状態。"""

    def test_submodule_with_ignore_all(self) -> None:
        self.ws.write(".spec/extensions/bitz-sdd.yaml", 'schemaVersion: "1.0"\nprotectedChecks:\n  paths: [lib]\n')
        inner = self.ws.root / "lib"
        inner.mkdir()

        def advance(text: str) -> None:
            (inner / "x.py").write_text(text)
            self.git("-C", "lib", "add", "--", "x.py")
            self.git("-C", "lib", "commit", "-q", "--no-verify", "-m", "c")
            # 新しい Git（2.56.1 で確認）の `git add` は、`ignore = all` のサブモジュールを、`--force` がなければ黙って飛ばす
            self.git("add", "--force", "--", "lib")

        self.git("-C", "lib", "init", "-q")
        self.ws.write(".gitmodules", '[submodule "lib"]\n\tpath = lib\n\turl = ./lib\n\tignore = all\n')
        advance("1")
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.git("config", "diff.ignoreSubmodules", "all")
        self.commit(PLAN=plan_text())
        self.assertEqual(self.paths(self.view()), [])
        advance("2")
        self.commit()
        self.assertEqual(self.paths(self.view()), ["lib"])
        with self.without("--ignore-submodules=none"):
            self.assertEqual(self.paths(self.view()), [])

    def test_user_settings_do_not_change_the_paths(self) -> None:
        """`diff.relative` と、名前の変更の検出の設定によらない。"""
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.commit(PLAN=plan_text())
        (self.ws.root / CI).rename(self.ws.root / ".github/workflows/new.yml")
        self.commit()
        for name, value in (("diff.relative", "true"), ("diff.renames", "copies"), ("core.quotePath", "true"), ("log.showRoot", "false")):
            self.git("config", name, value)
        self.assertEqual(self.paths(self.view()), [CI, ".github/workflows/new.yml"])

    def test_shallow_clone(self) -> None:
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.commit(PLAN=plan_text())
        clone = self.ws.tmp / "clone"
        self.git("clone", "-q", "--depth", "1", f"file://{self.ws.root}", str(clone))
        code, out, err = run_cli(["plan", "pass", "PLAN-001", "P1", "--format", "json"], clone, self.core)
        self.assertEqual(code, 3, err)
        self.assertEqual(codes(json.loads(out)), [("EXT-GIT-UNAVAILABLE", None, None)])
        self.assertIn("浅いクローン", out)

    def test_missing_objects_are_not_no_change(self) -> None:
        """古い版の内容を取り出せなければ、変更がないことにしない。"""
        self.commit(PLAN=plan_text(phase_text("P1", LOOSE)), T1=task_text())
        self.commit(PLAN=plan_text())
        self.assertEqual(self.causes(self.view()), [(None, "history", [])])
        for name, revision in (("PLAN", f"HEAD~1:{PLAN}"), ("TASK の置き場の木", "HEAD~1:.spec/tasks"), ("コミットの木", "HEAD~1^{tree}")):
            with self.subTest(name=name):
                object_id = self.git("rev-parse", revision)
                if name == "TASK の置き場の木":  # 今の版と違う木にする
                    self.commit(T1=task_text() + "\n")
                file = self.ws.root / ".git/objects" / object_id[:2] / object_id[2:]
                moved = self.ws.tmp / "moved"
                file.rename(moved)
                try:
                    result = self.view(code=3)
                finally:
                    moved.rename(file)
                self.assertEqual([item for item in codes(result) if item[0].startswith("EXT-")], [("EXT-GIT-UNAVAILABLE", None, None)])

    def test_ignored_plan_has_no_history(self) -> None:
        """PLAN が無視の設定に当たれば、作業ツリーはきれいなのに、対象のコミットに PLAN がない。"""
        self.ws.write(".gitignore", ".spec/plans/\n")
        self.commit(PLAN=plan_text(), T1=task_text())
        result = self.view(code=3)
        self.assertEqual(codes(result), [("EXT-GIT-UNAVAILABLE", None, None)])
        self.assertIn("無視の設定", result["diagnostics"][0]["message"])

    def test_plan_that_differs_from_the_commit(self) -> None:
        """`skip-worktree` を付けた PLAN の変更は、作業ツリーの確認に現れない。"""
        self.commit(PLAN=plan_text(), T1=task_text())
        self.git("update-index", "--skip-worktree", PLAN)
        self.ws.write(PLAN, plan_text(phase_text("P1", LOOSE)))
        self.assertIn(("EXT-GIT-UNAVAILABLE", None, None), codes(self.view(code=3)))

    def test_objects(self) -> None:
        self.ws.write("実行.sh", "x")
        (self.ws.root / "実行.sh").chmod(0o755)
        (self.ws.root / "link").symlink_to("src")
        head = self.commit(PLAN=plan_text(), T1=task_text())
        with ObjectReader(self.ws.root) as reader:
            root = reader.entry(head, ())
            assert root is not None
            self.assertEqual(dict(reader.files(root.object_id)), list_regular_files(self.ws.root, head, (".",)))
            self.assertIsNone(reader.entry(head, ("src", "a.py", "b")))
            self.assertIsNone(reader.entry(head, ("src", "none")))
            self.assertIsNone(reader.find("0" * 40))
            self.assertIsNone(reader.find(head[:10]))  # 省略した ID は使わない
            self.assertTrue(reader.is_commit(head))
            self.assertFalse(reader.is_commit(root.object_id))
            with self.assertRaises(gitutil.GitFailed):
                reader.read("0" * 40, b"blob")

    def test_git_launches_do_not_grow_with_commits(self) -> None:
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.commit(PLAN=plan_text())
        real = subprocess.Popen
        launches: list[int] = []
        for count in (3, 20):
            for number in range(count):
                self.ws.write("src/a.py", f"{count} {number}\n")
                self.commit(T1=task_text() + f"{count} {number}\n", CI=f"{count} {number}\n")
            started: list[Any] = []
            with mock.patch.object(subprocess, "Popen", lambda *a, **k: started.append(a) or real(*a, **k)):
                self.assertEqual(self.paths(self.view()), [CI])
            launches.append(len(started))
        self.assertEqual(launches[0], launches[1])


class Sha256(PassCase):
    OBJECT_FORMAT = "sha256"

    def test_flow(self) -> None:
        first = self.commit(PLAN=plan_text(phase_text("P1"), phase_text("P2")), T1=task_text(), T2=task_text("TASK-002", "P2"))
        self.assertEqual(len(first), 64)
        self.assertEqual(self.view()["since"], {"commit": first, "reason": "activated"})
        self.record("1=見た")
        self.commit(CI="loose\n")
        result = self.view("P2")
        self.assertEqual(result["since"], {"commit": first, "reason": "previous-phase"})
        self.assertEqual(self.paths(result), [CI])

    def test_forty_digits_are_not_an_abbreviation(self) -> None:
        first = self.commit(PLAN=plan_text(phase_text("P1"), phase_text("P2")), T1=task_text(), T2=task_text("TASK-002", "P2"))
        self.commit(PLAN=plan_text(phase_text("P1", passed=first[:40]), phase_text("P2")))
        self.assertEqual(self.view("P2")["since"], {"commit": first, "reason": "activated"})


class Writing(PassCase):
    """書く間の変更と失敗（§8）。"""

    def setUp(self) -> None:
        super().setUp()
        self.commit(PLAN=plan_text(status="draft"), T1=task_text())
        self.commit(PLAN=plan_text())
        self.file = self.ws.root / PLAN
        self.before = self.file.read_bytes()

    def refused(self, path: str = PLAN) -> str:
        result = self.record(code=3)
        self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", path, None)])
        self.assertEqual(self.leftovers(), [])
        return result["diagnostics"][0]["message"]

    @contextmanager
    def after(self, module: Any, name: str, action: Callable[[], Any]) -> Iterator[None]:
        """関数を1回呼んだ直後に、action を行う。"""
        real = getattr(module, name)

        def run(*arguments: Any, **options: Any) -> Any:
            value = real(*arguments, **options)
            action()
            return value

        with mock.patch.object(module, name, run):
            yield

    @contextmanager
    def during_replace(self, name: str, function: Callable[..., Any]) -> Iterator[None]:
        """置き換えの間だけ、os の関数を替える（Git と Core とのやり取りに影響しないように）。"""
        real = writer.replace

        def run(*arguments: Any) -> None:
            with mock.patch.object(writer.os, name, function):
                real(*arguments)

        with mock.patch.object(writer, "replace", run):
            yield

    def test_head_moved(self) -> None:
        def move() -> None:
            self.git("commit", "-q", "--allow-empty", "--no-verify", "-m", "c")

        with self.after(plan_pass.pass_record, "compose", move):
            self.assertIn("HEAD", self.refused())
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_worktree_changed(self) -> None:
        with self.after(plan_pass.pass_record, "compose", lambda: self.ws.write("src/new.py", "1")):
            self.assertIn("src/new.py", self.refused())
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_plan_changed_before_the_write(self) -> None:
        other = self.before + "別のプロセスの行\n".encode("utf-8")
        for name, module, function in (
            ("一時ファイルを作る前", plan_pass, "changed_paths"),
            ("置き換える直前", writer, "_write_temporary"),
        ):
            for text in (other, self.before[:-5], self.before.replace(b"P1", b"P9")):
                with self.subTest(name=name, size=len(text)):
                    self.file.write_bytes(self.before)
                    calls: list[int] = []

                    def change() -> None:
                        calls.append(1)
                        if function != "changed_paths" or len(calls) == 1:
                            self.file.write_bytes(text)

                    # 作業ツリーの確認は始めにも行う（worktree.is_clean）が、書く前の確認だけを plan_pass から呼ぶ
                    with self.after(module, function, change):
                        self.assertIn("内容が変わった", self.refused())
                    self.assertEqual(self.file.read_bytes(), text)

    def test_plan_replaced_by_the_same_text(self) -> None:
        """同じ内容の別のファイルに替わった場合も、ほかのプロセスが書いたものとして止まる。"""

        def swap() -> None:
            copy = self.ws.tmp / "copy"
            copy.write_bytes(self.before)
            copy.replace(self.file)

        with self.after(writer, "_write_temporary", swap):
            self.refused()
        self.assertEqual(self.file.read_bytes(), self.before)

    def test_failures_in_the_middle(self) -> None:
        def full(*_: Any, **__: Any) -> Any:
            raise OSError(errno.ENOSPC, "No space left on device")

        real = os.write
        parts: list[int] = []

        def partial(descriptor: int, data: bytes) -> int:
            if parts:
                full()
            parts.append(real(descriptor, data[:10]))
            return parts[0]

        for name, function in (("write", partial), ("write", full), ("fsync", full), ("fchmod", full), ("replace", full)):
            with self.subTest(name=name, function=function.__name__):
                with self.during_replace(name, function):
                    self.assertIn("No space", self.refused())
                self.assertEqual(self.file.read_bytes(), self.before)
        self.record()  # 控えが残らず、もう一度実行すれば書ける

    def test_short_writes_are_continued(self) -> None:
        real = os.write
        with self.during_replace("write", lambda descriptor, data: real(descriptor, data[:7])):
            self.record()
        self.assertGreater(len(self.file.read_bytes()), len(self.before))
        self.assertEqual(self.git("diff", "--numstat"), f"4\t0\t{PLAN}")

    def test_signals_wait_until_the_write_ends(self) -> None:
        after = self.before + b"x"
        for number, expected in ((signal.SIGINT, KeyboardInterrupt), (signal.SIGTERM, SystemExit), (signal.SIGHUP, SystemExit)):
            with self.subTest(signal=number):
                self.file.write_bytes(self.before)
                real = os.fsync

                def interrupted(descriptor: int) -> None:
                    os.kill(os.getpid(), number)
                    real(descriptor)

                previous = signal.signal(number, signal.default_int_handler if number == signal.SIGINT else lambda *_: sys.exit(1))
                try:
                    with mock.patch.object(writer.os, "fsync", interrupted), self.assertRaises(expected):
                        writer.replace(self.ws.root, Replacement(PLAN_PARTS, self.before, after))
                finally:
                    signal.signal(number, previous)
                self.assertEqual(self.file.read_bytes(), after)  # 置き換え終えてから受け取る
                self.assertEqual(self.leftovers(), [])

    def test_interruption_removes_the_temporary_file(self) -> None:
        for name in ("fsync", "replace"):
            with self.subTest(name=name):
                with mock.patch.object(writer.os, name, side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
                    writer.replace(self.ws.root, Replacement(PLAN_PARTS, self.before, b"x"))
                self.assertEqual(self.file.read_bytes(), self.before)
                self.assertEqual(self.leftovers(), [])

    def test_permissions_are_kept(self) -> None:
        for mode in (0o640, 0o600, 0o755, 0o664):
            with self.subTest(mode=oct(mode)):
                self.file.write_bytes(self.before)
                self.file.chmod(mode)
                self.commit()  # 実行の権限は Git にも見える
                self.record()
                self.assertEqual(stat.S_IMODE(self.file.stat().st_mode), mode)

    def test_without_permission(self) -> None:
        for place in (self.file, self.file.parent):
            with self.subTest(place=place.name):
                mode = stat.S_IMODE(place.stat().st_mode)
                place.chmod(mode & ~0o222)
                try:
                    if os.access(place, os.W_OK):
                        self.skipTest("権限の検査が効かない利用者で実行している")
                    self.assertIn("権限", self.refused())
                finally:
                    place.chmod(mode)
                self.assertEqual(self.file.read_bytes(), self.before)

    def test_links_on_the_way_are_not_followed(self) -> None:
        outside = self.ws.tmp / "outside"
        (self.ws.root / ".spec/plans").rename(outside)
        (self.ws.root / ".spec/plans").symlink_to(outside)
        target = Replacement(PLAN_PARTS, self.before, b"x")
        for action in (lambda: writer.check(self.ws.root, PLAN_PARTS, replace=True), lambda: writer.replace(self.ws.root, target)):
            with self.assertRaises(WriteRefused) as caught:
                action()
            self.assertEqual(caught.exception.path, ".spec/plans")
        (self.ws.root / ".spec/plans").unlink()
        (self.ws.root / ".spec/plans").mkdir()
        self.file.symlink_to(outside / "PLAN-001.md")
        for action in (lambda: writer.check(self.ws.root, PLAN_PARTS, replace=True), lambda: writer.replace(self.ws.root, target)):
            with self.assertRaises(WriteRefused) as caught:
                action()
            self.assertEqual(caught.exception.path, PLAN)
        self.assertEqual((outside / "PLAN-001.md").read_bytes(), self.before)

    def test_places_replaced_by_a_link_after_the_check(self) -> None:
        outside = self.ws.tmp / "outside"

        def link() -> None:
            (self.ws.root / ".spec/plans").rename(outside)
            (self.ws.root / ".spec/plans").symlink_to(outside)

        with self.after(plan_pass, "changed_paths", link):
            result = self.record(code=3)
        self.assertEqual(codes(result), [("EXT-WRITE-REFUSED", ".spec/plans", None)])
        self.assertEqual((outside / "PLAN-001.md").read_bytes(), self.before)

    def test_size_limit(self) -> None:
        self.record()
        added = self.file.stat().st_size - len(self.before)
        for excess in (0, 1):
            with self.subTest(excess=excess):
                room = MIB - added + excess - len(self.before)
                self.commit(PLAN=plan_text(body="x" * (room - 1) + "\n"))
                if excess:
                    self.assertIn("手で足す内容", self.refused())
                else:
                    self.record()
                    self.assertEqual(self.file.stat().st_size, MIB)

    def test_day_of_the_run(self) -> None:
        for zone in ("XXX-14", "XXX12"):
            with self.subTest(zone=zone), mock.patch.dict(os.environ, {"TZ": zone}):
                time.tzset()
                try:
                    self.file.write_bytes(self.before)
                    days = {datetime.now().date().isoformat()}
                    self.record(at=None)
                    days.add(datetime.now().date().isoformat())
                finally:
                    os.environ.pop("TZ")
                    time.tzset()
                written = scan_plans(self.ws.root, SCHEMAS).documents[0].phases[0]["passed"]
                self.assertIn(written["at"], days)

    def test_descriptors_are_closed(self) -> None:
        if not Path("/dev/fd").is_dir():
            self.skipTest("/dev/fd がない")
        before = len(os.listdir("/dev/fd"))
        self.record()
        self.commit()
        self.view(code=3)  # 通過を記録した段階
        with self.assertRaises(WriteRefused):
            writer.replace(self.ws.root, Replacement(PLAN_PARTS, b"different", b"x"))
        self.assertEqual(len(os.listdir("/dev/fd")), before)


class UnprintableText(PassCase):
    def test_text_replaces_control_characters(self) -> None:
        """題に制御文字があっても、text に偽の行を作れない。"""
        self.commit(PLAN=plan_text().replace("title: 段階", 'title: "段階\\e[2K\\x85偽"'), T1=task_text())
        for command in (["plan", "pass", "PLAN-001", "P1"], ["plan", "status", "PLAN-001"]):
            with self.subTest(command=command):
                _, out, _ = run_cli(command, self.ws.root, self.core)
                self.assertIn("段階\uFFFD[2K\uFFFD偽", out)

    def test_paths_that_are_not_utf8_are_replaced(self) -> None:
        """UTF-8 で表せない名前の検査のファイルが変わっても、記録できる（10 §8）。"""
        self.commit(T1=task_text())
        self.commit(PLAN=plan_text())
        directory = os.fsencode(self.ws.root / ".github/workflows")
        os.makedirs(directory, exist_ok=True)
        with open(os.path.join(directory, b"a\xff.yml"), "wb") as stream:
            stream.write(b"on: push\n")
        self.git("add", "--", ".github/workflows")
        self.git("commit", "-q", "-m", "c")
        self.record("1=確かめた")
        self.assertIn('"検査の変更（.github/workflows/a\uFFFD.yml）: 確かめた"', (self.ws.root / PLAN).read_text(encoding="utf-8"))


class OrdinaryFlow(PassCase):
    """規範の普通の流れを、始めから終わりまで通す。"""

    def test_verify_auxiliary_record_cannot_pass_phase(self) -> None:
        """ADR-101。外側の記録が通常の合格でも、元の操作が補助操作なら通過させない。"""
        phase = phase_text("P1", "      - verify: {scope: phase}\n")
        head = self.commit(PLAN=plan_text(phase), T1=task_text())
        good = observation(head)
        for operation in ("verify-plan", "verify-selected"):
            with self.subTest(operation=operation):
                raw = {**good["rawResult"], "operation": operation}
                self.ws.write(record_path(head), json.dumps({**good, "rawResult": raw}))
                self.commit()
                self.assertFalse(self.view(code=1)["ready"])
                self.assertFalse(self.record(code=1)["ready"])
                self.assertEqual(self.git("status", "--porcelain"), "")
        self.ws.write(record_path(head), json.dumps(good))
        self.commit()
        self.assertTrue(self.view()["ready"])

    def test_flow(self) -> None:
        quality = "      - tasks: done\n      - quality: {scope: phase}\n"
        phases = [phase_text("P1", quality + MANUAL), phase_text("P2", "      - verify: {scope: phase}\n")]
        self.commit(PLAN=plan_text(*phases, status="draft"))
        activated = self.commit(PLAN=plan_text(*phases))
        self.commit(T1=task_text(status="open"), T2=task_text("TASK-002", "P2"))
        self.ws.write("src/a.py", "2\n")
        self.commit(T1=task_text())

        # 記録がないので、まだ通過できない
        self.assertFalse(self.view(code=1)["ready"])
        result = self.run_json(["record", "verify", "--plan", "PLAN-001"], 0)
        self.assertEqual([row["task"] for row in result["records"]], ["TASK-001"])
        self.commit()
        self.assertEqual(self.run_json(["record", "verify", "--plan", "PLAN-001"], 0)["records"], [])

        # 下見してから記録する
        result = self.view()
        self.assertEqual([item["kind"] for item in result["confirmations"]], ["manual"])
        self.assertEqual(result["since"], {"commit": activated, "reason": "activated"})
        first = result["commit"]
        self.assertEqual(codes(self.record(code=1)), [("EXT-CONFIRM-MISSING", PLAN, None)])  # 確認が足りない
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.record("1=画面で見た")
        self.assertEqual(self.git("status", "--porcelain"), f"M {PLAN}")
        self.view(phase_id="P2", code=3)  # 記録をコミットするまで、次へ進めない
        self.commit()

        # 次の段階は、前の段階を通過したコミットから始まる
        self.assertEqual([row["task"] for row in self.run_json(["record", "verify", "--plan", "PLAN-001"], 0)["records"]], ["TASK-002"])
        self.commit()
        result = self.view("P2")
        self.assertEqual((result["confirmations"], result["since"]), ([], {"commit": first, "reason": "previous-phase"}))
        self.record(phase_id="P2")
        self.commit()

        # done にするのは人が行う
        text = (self.ws.root / PLAN).read_text(encoding="utf-8")
        self.assertIn("status: active", text)
        self.commit(PLAN=text.replace("status: active", "status: done"))
        code, out, err = run_cli(["lint", "--format", "json"], self.ws.root, self.core)
        self.assertEqual((code, codes(json.loads(out))), (0, []), err)
        self.assertEqual(codes(self.view("P2", code=3)), [("EXT-PASS-REFUSED", PLAN, None)])


class FollowsSchema(PassCase):
    """スキーマの定数を変えた写しで、挙動が変わる。"""

    def modified(self, name: str, **constants: Any) -> Schemas:
        documents = {file: json.loads((SCHEMA_DIR / file).read_text(encoding="utf-8")) for file in SCHEMA_FILES}
        documents[name]["$defs"]["rules"]["const"].update(constants)
        quality = SCHEMA_DIR.parents[1] / "bitz-quality" / "schemas"
        return Schemas(documents, {path.name: json.loads(path.read_text(encoding="utf-8")) for path in quality.glob("*.json")})

    def test_plan_pass_constants(self) -> None:
        self.commit(PLAN=plan_text(phase_text("P1", MANUAL)), T1=task_text())
        review = quality_review([], decision="ready_with_conditions")
        review["conditions"] = [{"action": "直す", "owner": "hide", "dueOrDecisionPoint": "公開の前"}]
        self.ws.write(".spec/extensions/bitz-quality/TASK-001/review.json", json.dumps(review))
        self.commit()
        name = "plan-pass-result.schema.json"
        usual = self.view()
        self.assertEqual([item["kind"] for item in usual["confirmations"]], ["manual", "check-change"])
        self.assertEqual(usual["reviewConditions"], [{"task": "TASK-001", "action": "直す", "owner": "hide", "dueOrDecisionPoint": "公開の前"}])
        other = self.modified(name, conditionalDecision="ready", confirmationKinds=["check-change", "manual"])
        changed = self.view(schemas=other)
        self.assertEqual([item["kind"] for item in changed["confirmations"]], ["check-change", "manual"])
        self.assertEqual(changed["reviewConditions"], [])
        self.view(code=3, schemas=self.modified(name, passablePlanStatuses=["draft"]))
        item = {**usual["confirmations"][1], "paths": ["a", "b"], "result": "見た"}
        text = plan_pass.pass_record.note(self.modified(name, notePathLimit=1), item, 1)
        self.assertEqual(text, "検査の変更（a、ほか 1 件）: 見た")

    def test_check_changed_base_statuses(self) -> None:
        self.commit(PLAN=plan_text(phase_text("P1", DONE, "a" * 40)), T1=task_text())
        self.ws.write(PLAN, plan_text(phase_text("P1", LOOSE, "a" * 40), status="done"))

        def warned(schemas: Schemas | None = None) -> bool:
            _, out, _ = run_cli(["lint", "--format", "json"], self.ws.root, self.core, schemas)
            return ("PLAN-CHECK-CHANGED", PLAN, None) in codes(json.loads(out))

        self.assertTrue(warned())
        self.assertFalse(warned(self.modified("plan-status.schema.json", checkChangedBasePlanStatuses=[])))


if __name__ == "__main__":
    unittest.main()
