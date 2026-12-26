"""`github_setup.py` の結合試験の土台。偽の `gh` と実際の `git` を、一時ディレクトリだけで使う。

- 子のプロセスの `PATH` は、偽の `gh` と `git` へのリンクだけを置いたディレクトリとする。実物の `gh` は見つからず、
  GitHub と通信しない。
- 偽の `gh` は、受けた引数と環境変数を記録し、`routes` に用意した応答を返す。用意のない要求は、試験の誤りとして
  見分けられるように、HTTP の応答なしに終了コード99で終わる。
"""

from __future__ import annotations

import ast
import base64
import functools
import json
import marshal
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
PLUGIN = ROOT / "plugins/bitz-github"
SCRIPTS = PLUGIN / "skills/github-setup/scripts"
CHILD_TIMEOUT = 60

COMMIT = "1111111111111111111111111111111111111111"
OTHER_COMMIT = "2222222222222222222222222222222222222222"
POLICY_FILE = ".github/bitz-github.toml"
SECRET = "SECRET-FROM-GH"

# 1つの試験で何十回も起動するので、読み込みの速い標準ライブラリだけを使う（応答は marshal、記録は repr の1行ずつ）
FAKE_GH = """\
#!{python} -IS
import marshal, os, sys, time
home = os.path.dirname(os.path.abspath(__file__))
endpoint = sys.argv[-1]
with open(os.path.join(home, "routes"), "rb") as stream:
    route = marshal.load(stream).get(endpoint)
log_path = os.path.join(home, "gh.log")
if route is not None and "later" in route and os.path.exists(log_path):  # 2回目からは、別の応答を返す
    with open(log_path, encoding="utf-8") as log:
        if any(repr(endpoint) + "]" in line for line in log):
            route = route["later"]
with open(log_path, "a", encoding="utf-8") as log:
    log.write(repr({{"argv": sys.argv[1:], "environment": dict(os.environ), "planned": route is not None}}) + "\\n")
if route is None:
    sys.exit(99)
if route.get("last"):  # この応答を返した後は、`gh` を起動できなくする
    os.chmod(os.path.abspath(__file__), 0o644)
time.sleep(route["sleep"])
sys.stderr.write(route["stderr"])
sys.stdout.buffer.write(route["stdout"].encode("utf-8"))
sys.exit(route["exit"])
"""


# 複写した道具を実行して `__pycache__` ができないことを確かめる試験では、バイトコードの置き場を既定に戻す
DEFAULT_PYCACHE = {"PYTHONPYCACHEPREFIX": ""}


@functools.cache
def _compiled() -> tempfile.TemporaryDirectory:
    """道具をあらかじめコンパイルした置き場。道具はバイトコードを書かないので、置かなければ、起動のたびにコンパイルする。"""
    directory = tempfile.TemporaryDirectory(prefix="bitz-github-pycache-")
    # 置き場を変えると標準ライブラリのバイトコードも読まれなくなるので、道具を import して、使うものをまとめて書かせる
    environment = {name: value for name, value in os.environ.items() if name != "PYTHONDONTWRITEBYTECODE"}
    script = f"import sys; sys.path.insert(0, {str(SCRIPTS)!r}); import bitz_github.cli"
    subprocess.run([sys.executable, "-c", script], env={**environment, "PYTHONPYCACHEPREFIX": directory.name}, check=True,
                   timeout=CHILD_TIMEOUT)
    return directory


def policy_text(marker: str) -> str:
    """どの版を読んだかを見分けるための、正しい方針。"""
    return f'schemaVersion = "1.0"\n\n[merge]\nrequiredChecks = ["{marker}"]\n'


def http(status: int, body: object, *, exit_code: int | None = None, stderr: str = "", sleep: float = 0) -> dict:
    """`gh api -i` の応答。`gh` は、400以上の状態コードで終了コード1になり、理由を標準エラー出力に書く。"""
    text = body if isinstance(body, str) else json.dumps(body)
    return {"stdout": f"HTTP/2.0 {status} Status\nContent-Type: application/json; charset=utf-8\r\n\r\n{text}",
            "stderr": stderr or (f"gh: {SECRET} (HTTP {status})\n" if status >= 400 else ""),
            "exit": exit_code if exit_code is not None else int(status >= 400), "sleep": sleep}


def then(first: dict, later: dict) -> dict:
    """1回目は `first`、2回目からは `later` を返す応答。"""
    return {**first, "later": later}


def failure(exit_code: int, stderr: str = SECRET) -> dict:
    """HTTP の応答がない失敗（通信の失敗、認証情報がない場合など）。"""
    return {"stdout": "", "stderr": stderr, "exit": exit_code, "sleep": 0}


def repository(name: str = "owner/repo", *, branch: str = "main", fork: bool = False) -> dict:
    return http(200, {"full_name": name, "default_branch": branch, "fork": fork, "private": True})


def head(branch: str = "main", commit: str = COMMIT) -> dict:
    return http(200, {"ref": f"refs/heads/{branch}", "object": {"type": "commit", "sha": commit}})


def policy_file(text: str) -> dict:
    content = text.encode("utf-8")
    return http(200, {"type": "file", "encoding": "base64", "size": len(content), "path": POLICY_FILE,
                      "content": base64.encodebytes(content).decode("ascii")})


def not_found() -> dict:
    return http(404, {"message": SECRET, "status": "404"})


REPOSITORY = "repos/owner/repo"
HEAD = "repos/owner/repo/git/ref/heads/main"
CONTENTS = f"repos/owner/repo/contents/{POLICY_FILE}"
POLICY = f"{CONTENTS}?ref={COMMIT}"


def routes(**changes: dict) -> dict[str, dict]:
    """正しい方針が既定のブランチにあるリポジトリの応答。`repository`、`head`、`policy` を置き換えられる。"""
    return {REPOSITORY: changes.get("repository", repository()), HEAD: changes.get("head", head()),
            POLICY: changes.get("policy", policy_file(policy_text("default")))}


class Result:
    def __init__(self, completed: subprocess.CompletedProcess):
        self.code = completed.returncode
        self.stdout = completed.stdout.decode("utf-8")
        self.stderr = completed.stderr.decode("utf-8")

    @property
    def document(self) -> dict:
        return json.loads(self.stdout)

    @property
    def codes(self) -> list[tuple[str, str | None]]:
        return [(error["code"], error["key"]) for error in self.document["errors"]]


# 試験の Git の操作（コミットなど）だけに渡す。新しい Git は、コミットの後に裏で保守（`git maintenance run --auto`）を続けるので、
# その途中を写すと、道具が何も書かなくても前後が違って見える。
IDENTITY = {**{f"GIT_{role}_{field}": value for role in ("AUTHOR", "COMMITTER")
               for field, value in (("NAME", "Sandbox"), ("EMAIL", "sandbox@example.invalid"))},
            "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "maintenance.auto", "GIT_CONFIG_VALUE_0": "false"}


class ToolCase(unittest.TestCase):
    """一時ディレクトリに、作業ディレクトリ `work` と、子のプロセスの `PATH` にする `bin` を用意する。"""

    def setUp(self) -> None:
        temporary = tempfile.TemporaryDirectory(prefix="bitz-github-")
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name).resolve()
        self.bin = self.home / "bin"
        self.work = self.home / "work"
        self.bin.mkdir()
        self.work.mkdir()
        self.install_git()
        self.install_gh({})

    # ------------------------------------------------ 環境の用意

    def install_git(self) -> None:
        git = shutil.which("git")
        if git is None:
            raise AssertionError("git が PATH にありません")
        (self.bin / "git").symlink_to(Path(git).resolve())

    def install_gh(self, replies: dict[str, dict]) -> None:
        gh = self.bin / "gh"
        gh.write_text(FAKE_GH.format(python=sys.executable), encoding="utf-8")
        gh.chmod(0o755)
        (self.bin / "routes").write_bytes(marshal.dumps(replies))

    def remove(self, name: str) -> None:
        (self.bin / name).unlink()

    def environment(self, **changes: str) -> dict[str, str]:
        return {"PATH": str(self.bin), "HOME": str(self.home), "GIT_CONFIG_GLOBAL": os.devnull,
                "GIT_CONFIG_NOSYSTEM": "1", "GIT_CEILING_DIRECTORIES": str(self.home),
                "PYTHONPYCACHEPREFIX": _compiled().name, **changes}

    def git(self, *arguments: str) -> str:
        completed = subprocess.run([str(self.bin / "git"), *arguments], cwd=self.work, env=self.environment(**IDENTITY),
                                   capture_output=True, text=True, timeout=CHILD_TIMEOUT, check=True)
        return completed.stdout

    def init_repository(self, *urls: str) -> None:
        """作業ツリーを作り、`urls` を順にリモートへ加える。"""
        self.git("init", "-q", "-b", "main")
        for index, url in enumerate(urls):
            self.git("remote", "add", f"remote{index}", url)

    def write(self, path: str, text: str | bytes) -> Path:
        target = self.work / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(text if isinstance(text, bytes) else text.encode("utf-8"))
        return target

    # ------------------------------------------------ 実行と記録

    def run_tool(self, *arguments: str, script: Path = SCRIPTS / "github_setup.py", **environment: str) -> Result:
        completed = subprocess.run([sys.executable, str(script), *arguments], cwd=self.work,
                                   env=self.environment(**environment), stdin=subprocess.DEVNULL, capture_output=True,
                                   timeout=CHILD_TIMEOUT, check=False)
        return Result(completed)

    def run_json(self, *arguments: str, **environment: str) -> Result:
        return self.run_tool("policy", "--format", "json", *arguments, **environment)

    def gh_calls(self) -> list[dict]:
        log = self.bin / "gh.log"
        return [ast.literal_eval(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []

    def assert_planned_gets(self) -> None:
        """受け取った要求が、すべて用意したパスへの GET である。用意のないパスは、余分な要求か、パスの誤りである。"""
        for call in self.gh_calls():
            argv = call["argv"]
            self.assertTrue(call["planned"], f"想定しない要求: {argv[-1]}")
            self.assertEqual(argv[:1] + argv[2:6], ["api", "--hostname", "github.com", "--method", "GET"])
            self.assertFalse({"-f", "-F", "--field", "--raw-field", "--input", "--paginate"} & set(argv))

    def clear_calls(self) -> None:
        (self.bin / "gh.log").unlink(missing_ok=True)

    def endpoints(self) -> list[str]:
        return [call["argv"][-1] for call in self.gh_calls()]

    # ------------------------------------------------ 確かめ方

    def assert_result(self, result: Result, code: int, *errors: str) -> dict:
        """終了コードと状態が合い、誤りのコードが `errors` で、方針は正しい場合だけにある。文面を写していない。"""
        message = f"終了コード {result.code}\nstdout:\n{result.stdout}\nstderr:\n{result.stderr}"
        self.assertEqual(result.code, code, message)
        self.assertEqual(result.stderr, "", message)
        document = result.document
        self.assertEqual(document["status"], {0: "valid", 4: "invalid", 3: "unresolved"}[code], message)
        self.assertEqual([error["code"] for error in document["errors"]], list(errors), message)
        self.assertEqual(document["policy"] is not None, code == 0, message)
        self.assertNotIn(SECRET, result.stdout)
        return document
