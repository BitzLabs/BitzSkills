"""4つのプラグインを、このリポジトリの外に導入して使える形か（REQ-037 の AC-01〜AC-05、AC-07、AC-08、ADR-116）の試験。

どの判定も、ファイルの一覧と中身を受け取って問題の一覧を返す関数とし、違反を1つ入れた写しで失敗することを確かめる。
導入先で実際に開けるかは、見本のプロジェクトで人が確かめる。CLI とネットワークを使わない。
"""

import ast
from functools import lru_cache
import json
from pathlib import Path
import posixpath
import re
import subprocess
import unittest
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[2]
PLUGINS = ("bitz-core", "bitz-github", "bitz-quality", "bitz-sdd")
HOME = "https://github.com/BitzLabs/BitzSkills"
README_URL = f"{HOME}#readme"
DEFINITION = ".claude-plugin/marketplace.json"
TECH = ".spec/technical/TECH-005.md"

# このリポジトリの最上位の置き場。導入先にはないので、読まれるファイルから指さない
# 日本語の直後に続くパスも見つける。拡張子があれば、そこで切る
REPOSITORY_PATH = re.compile(
    r"(?<![A-Za-z0-9_./<>~-])(?:\./|(?:\.\./)+)?(?:(?:docs|tests|fixtures|evals|agents|plugins|schemas/core)/|"
    r"\.(?:agents|github/workflows)/|\.spec/(?:technical|decisions)/(?=[A-Z]+-\d))"
    r"(?:[^\s`'\"()<>\[\]、。）」]*?\.(?:md|py|json|toml|ya?ml|txt|sh)(?![A-Za-z0-9])|[^\s`'\"()<>\[\]、。）」]*)")
PARENT = re.compile(r"(?<![A-Za-z0-9_./-])(?:\.\./)+[A-Za-z0-9_./-]*")
LINK = re.compile(r"\]\(([^)\s]+)\)")
URL = re.compile(r"https?://[^\s`'\")>]+")

# 説明のための例と、導入先のファイルを指すもの。理由を付けて挙げたものだけを除く
EXAMPLE = "導入先のファイルの例"
TARGET = "導入先のワークスペースの中のファイル"
DEVELOPMENT = "リポジトリの中で実行する時だけ使う"
KNOWN_PATHS = {
    ("plugins/bitz-core/README.md", "tests/save.py"): EXAMPLE,
    ("plugins/bitz-core/skills/bitz-core/references/operations.md", "tests/save.py"): EXAMPLE,
    ("plugins/bitz-github/examples/bitz-github.toml", "docs/"): "ブランチの名前の例",
    ("plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerules.py", ".github/workflows/"): TARGET,
    ("plugins/bitz-github/skills/github-setup/scripts/bitz_github/mergerules.py", "docs/CODEOWNERS"): TARGET,
    ("plugins/bitz-quality/skills/quality-review/references/agent-definitions.md", ".agents/agents/reviewer.md"): EXAMPLE,
    ("plugins/bitz-sdd/README.md", "docs/.bitz-doc-manifest.json"): TARGET,
    ("plugins/bitz-sdd/schemas/plan-status.schema.json", ".github/workflows/"): TARGET,
    ("plugins/bitz-sdd/skills/sdd-plan/examples/TASK-001.md", "tests/test_input.py"): EXAMPLE,
    ("plugins/bitz-sdd/skills/sdd-plan/examples/registered-tests/REQ-001.md", "tests/test_input.py"): EXAMPLE,
    ("plugins/bitz-sdd/skills/sdd-plan/references/planning.md", "tests/test_input.py"): EXAMPLE,
    ("plugins/bitz-sdd/src/bitz_sdd/schemas.py", "plugins/bitz-quality/schemas/"): DEVELOPMENT,
    ("plugins/bitz-sdd/src/bitz_sdd/schemas.py", "plugins/bitz-sdd/schemas/"): DEVELOPMENT,
}

# スキルと、そのスキルが使う CLI の組ごとに、CLI がない時の案内を持つ文書と、その場合を示す語
EXTENSION = "plugins/bitz-sdd/skills/sdd-implement/references/extension-cli.md"
NO_CORE = r"Core不在なら|CoreのCLIがなければ|Coreの`bitz`がない|`bitz` か `bitz-sdd` がなければ"
NO_SDD = r"`bitz-sdd --version` で起動を確かめる。なければ|`bitz` か `bitz-sdd` がなければ"
MISSING_CLI_GUIDES = {
    ("bitz-core", "bitz"): "plugins/bitz-core/skills/bitz-core/SKILL.md",
    ("quality-plan", "bitz"): "plugins/bitz-quality/skills/quality-plan/SKILL.md",
    ("quality-review", "bitz"): "plugins/bitz-quality/skills/quality-review/SKILL.md",
    ("quality-review", "bitz-sdd"): "plugins/bitz-quality/skills/quality-review/SKILL.md",
    ("sdd-plan", "bitz"): "plugins/bitz-sdd/skills/sdd-plan/SKILL.md",
    ("sdd-implement", "bitz"): "plugins/bitz-sdd/skills/sdd-implement/SKILL.md",
    ("sdd-converge", "bitz"): "plugins/bitz-sdd/skills/sdd-converge/SKILL.md",
    ("sdd-track", "bitz"): EXTENSION,
    **{(skill, "bitz-sdd"): EXTENSION for skill in ("sdd-plan", "sdd-implement", "sdd-converge", "sdd-track")},
}
WITHOUT_CLI = {"github-pr", "github-setup", "github-issue"}


def tracked(*under):
    output = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *under], cwd=ROOT,
                            check=True, capture_output=True, timeout=60).stdout.decode("utf-8")
    return [path for path in output.split("\0") if path and (ROOT / path).is_file()]


def load():
    """プラグイン、ルートの README、導入の定義、TECH-005 の中身。"""
    files = {}
    for path in tracked("plugins", "README.md", "LICENSE", TECH, DEFINITION):
        try:
            files[path] = (ROOT / path).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            files[path] = ""
    return files


def manifest_problems(files):
    """AC-03: 2つの定義の、名前、版、説明が一致する。"""
    problems = []
    for name in PLUGINS:
        pair = []
        for path in (f"plugins/{name}/plugin.json", f"plugins/{name}/.claude-plugin/plugin.json"):
            if path not in files:
                problems.append(f"{path}: ない")
                continue
            data = json.loads(files[path])
            pair.append({key: data.get(key) for key in ("name", "version", "description")})
            if data.get("name") != name or not all(pair[-1].values()):
                problems.append(f"{path}: 名前、版、説明のどれかが足りない")
        if len(pair) == 2 and pair[0] != pair[1]:
            problems.append(f"{name}: 2つの定義が違う")
    return problems


@lru_cache(maxsize=None)
def python_strings(text):
    """注釈と説明の文字列を除いた、文字列の値。"""
    tree = ast.parse(text)
    described = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
                described.add(id(first.value))
    return "\n".join(node.value for node in ast.walk(tree)
                     if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in described)


def read_at_run_time(path):
    """読まれるファイルか（REQ-037 の Intent）。作り手向けの規範と、ビルドだけで使うものを除く。"""
    parts = path.split("/")
    return parts[0] == "plugins" and parts[2] != "spec" and parts[-1] not in {"LICENSE", "uv.lock", "hatch_build.py", "pyproject.toml", ".gitignore"}


def outside_references(files):
    """AC-04: 読まれるファイルが指す、プラグインの外のファイル。"""
    found = []
    for path, text in files.items():
        if not read_at_run_time(path):
            continue
        root = "/".join(path.split("/")[:2])
        body = python_strings(text) if path.endswith(".py") else text
        if path.endswith(".md"):
            for target in LINK.findall(body):
                target = unquote(target.split("#")[0])
                if not target or re.match(r"[a-z]+:", target):
                    continue
                joined = posixpath.normpath(posixpath.join(posixpath.dirname(path), target))
                inside = joined == root or joined.startswith(root + "/")
                if not inside or not any(item == joined or item.startswith(joined + "/") for item in files):
                    found.append((path, target))
            body = LINK.sub("]()", body)
        found.extend((path, item) for item in repository_paths(body))
        for match in PARENT.finditer(URL.sub("", body)):
            joined = posixpath.normpath(posixpath.join(posixpath.dirname(path), match[0]))
            if joined != root and not joined.startswith(root + "/"):
                found.append((path, match[0]))
    return found


@lru_cache(maxsize=None)
def repository_paths(body):
    return tuple(match[0] for match in REPOSITORY_PATH.finditer(URL.sub("", body)))


def reference_problems(files, known=None):
    known = KNOWN_PATHS if known is None else known
    return sorted({item for item in outside_references(files) if item not in known})


def license_problems(files):
    """AC-05: 使用許諾の全文を持つ。"""
    return [name for name in PLUGINS if files.get(f"plugins/{name}/LICENSE") != files["LICENSE"]]


def missing_cli_problems(files):
    """AC-07: CLI がない場合と、開ける手順の場所と、手順を示すことが、続く2つの文にそろう。"""
    skills = {path.split("/")[3]: path for path in files if re.fullmatch(r"plugins/[^/]+/skills/[^/]+/SKILL\.md", path)}
    known = {skill for skill, _ in MISSING_CLI_GUIDES}
    problems = [f"{name}: 案内の文書を決めていない" for name in sorted(set(skills) ^ (known | WITHOUT_CLI))]
    for path, text in files.items():
        if path.startswith("plugins/bitz-github/skills/") and path.endswith(".md") and re.search(r"(?<![A-Za-z0-9_./-])bitz(?:-sdd)? [a-z]", text):
            problems.append(f"{path}: CLI を使わないとしたスキルが、CLI を使っている")
    for name in sorted(set(skills) & known):
        if "`bitz-sdd " in files[skills[name]] and (name, "bitz-sdd") not in MISSING_CLI_GUIDES:
            problems.append(f"{name}: bitz-sdd を使うのに、案内の文書を決めていない")
        if (name, "bitz-sdd") in MISSING_CLI_GUIDES and MISSING_CLI_GUIDES[name, "bitz-sdd"] == EXTENSION and "references/extension-cli.md" not in files[skills[name]]:
            problems.append(f"{name}: 案内の文書を指していない")
    for (name, cli), path in MISSING_CLI_GUIDES.items():
        sentences = re.split(r"(?<=。)", files.get(path, ""))
        absent = NO_CORE if cli == "bitz" else NO_SDD
        if not any(re.search(rf"(?:{absent})", pair) and f"({README_URL})" in pair and re.search(r"導入の手順.*(?:示|返|案内)", pair, re.DOTALL)
                   for pair in map("".join, zip(sentences, [*sentences[1:], ""]))):
            problems.append(f"{name}: {cli} がない時に、開ける導入の手順を示していない")
    return problems


# PyPI の別のプロジェクトを入れさせない注意。この文の全体だけを、調べる前に除く。注意かどうかを、ほかの文から推し量らない
WARNINGS = ("`pip install bitz` や `uv tool install bitz` を実行しないでください。", "`pip install bitz`や`uv tool install bitz`を実行しない。")
# 導入のコマンドの始まり。日本語の直後でも見つける。見つけたものは、下の許す形でなければ問題とする
INSTALL = re.compile(r"(?<![A-Za-z0-9_-])(?:uv (?:tool (?:install|run)|pip install|add)|uvx|pip[3x]? (?:install|run)|git clone|"
                     r"(?:(?:claude|codex|agy) )?plugin (?:marketplace add|install|add))(?![A-Za-z0-9_-])[^\n`]*")
RELEASE = re.compile(rf"uv tool install {re.escape(HOME)}/releases/download/v(?P<tag>\d+\.\d+\.\d+)/bitz-(?P=tag)-py3-none-any\.whl")
SOURCE = re.compile(rf"uv tool install \"git\+{re.escape(HOME)}@(?P<tag>[^#\"\s]+)#subdirectory=plugins/(?P<name>bitz-core|bitz-sdd)\"")
PUBLISHED = re.compile(rf"(?:claude|codex) plugin marketplace add BitzLabs/BitzSkills|claude plugin install (?:{'|'.join(PLUGINS)})@bitzskills(?: --scope (?:project|user))?|"
                       rf"codex plugin add (?:{'|'.join(PLUGINS)})@bitzskills")
CHECKOUT = re.compile(rf"git clone --branch (?P<tag>\S+) {re.escape(HOME)} ~/bitzskills")
LOCAL_PLUGIN = re.compile(rf"agy plugin install ~/bitzskills/plugins/(?:{'|'.join(PLUGINS)})")
LOCAL_WHEEL = "uv tool install ./bitz-<版>-py3-none-any.whl"  # TECH-005 の、照合してから手元のファイルを入れる例


def install_commands(text):
    """導入のコマンド。折り返した行はつなぐ。"""
    for warning in WARNINGS:
        text = text.replace(warning, "")
    return [" ".join(match[0].split()) for match in INSTALL.finditer(re.sub(r"\\\n\s*", "", text))]


def definition_ref(files):
    if DEFINITION not in files:
        return None
    return json.loads(files[DEFINITION])["plugins"][0]["source"]["ref"]


def supported_core(files):
    """スキルの本文に書いた、使える Core の CLI の範囲（1.1 など）。"""
    match = re.search(r"対応範囲はCore (\d+\.\d+)、", files["plugins/bitz-core/skills/bitz-core/SKILL.md"])
    return match[1] if match else None


def allowed_install(path, command, files, tags):
    if path == TECH:
        return command == LOCAL_WHEEL
    if path != "README.md":
        return False
    published, core = definition_ref(files), supported_core(files)
    if match := RELEASE.fullmatch(command) or SOURCE.fullmatch(command):
        name = match.groupdict().get("name", "bitz-core")
        tag = match["tag"] if "name" in match.groupdict() else f"v{match['tag']}"
        if name == "bitz-sdd":
            return tag in tags and tag == published
        return tag in tags and core is not None and re.fullmatch(rf"v{re.escape(core)}\.\d+", tag) is not None
    if match := CHECKOUT.fullmatch(command):
        return match["tag"] in tags and match["tag"] == published
    return published is not None and (PUBLISHED.fullmatch(command) or LOCAL_PLUGIN.fullmatch(command)) is not None


def install_problems(files, tags):
    """AC-08: 導入のコマンドは、ルートの README にある、許す形だけとする。許す形は、存在するタグか公開した定義を指す。"""
    problems = []
    for path, text in sorted(files.items()):
        if path.split("/")[-1] in {"LICENSE", "uv.lock"} or path == DEFINITION:
            continue
        for command in install_commands(python_strings(text) if path.endswith(".py") else text):
            if not allowed_install(path, command, files, tags):
                problems.append(f"{path}: 許していない導入の手順がある: {command}")
    return problems


def definition_problems(files, tags):
    """AC-02: 定義は、`plugins/` の4つだけを載せ、存在する同じ組合せのタグで固定する。"""
    if DEFINITION not in files:
        return ["導入の定義がない"]
    data = json.loads(files[DEFINITION])
    extra = set(data) - {"name", "description", "owner", "plugins"} | {key for plugin in data["plugins"] for key in set(plugin) - {"name", "description", "source"}}
    if extra:
        return [f"決めていない項目がある: {sorted(extra)}"]
    problems = [] if data.get("name") == "bitzskills" and data.get("owner", {}).get("name") == "BitzLabs" else ["名前か所有者が違う"]
    here = sorted(path.split("/")[1] for path in files if re.fullmatch(r"plugins/[^/]+/plugin\.json", path))
    if sorted(plugin.get("name") for plugin in data["plugins"]) != here or here != sorted(PLUGINS):
        problems.append("載せているプラグインが、plugins/ の4つと違う")
    refs = {str(plugin["source"].get("ref")) for plugin in data["plugins"]}
    if len(refs) != 1 or not all(re.fullmatch(r"skills-v\d+\.\d+\.\d+", ref) and ref in tags for ref in refs):
        problems.append("存在する1つの組合せのタグを指していない")
    for plugin in data["plugins"]:
        expected = {"source": "git-subdir", "url": f"{HOME}.git", "path": f"plugins/{plugin.get('name')}", "ref": plugin["source"].get("ref")}
        if plugin["source"] != expected or not plugin.get("description"):
            problems.append(f"{plugin.get('name')}: 取得元の形が違う")
    return problems


def guide_commands(published, core):
    """ルートの README の節ごとに、囲みに書くコマンド（順もこのとおり）と、文の中に書くコマンド。"""
    return {
        "### Claude Code": ([
            "claude plugin marketplace add BitzLabs/BitzSkills", "claude plugin install bitz-core@bitzskills --scope project",
            "claude plugin install bitz-sdd@bitzskills --scope project", "claude plugin marketplace update bitzskills",
            "claude plugin update bitz-sdd@bitzskills --scope project", "claude plugin uninstall bitz-sdd@bitzskills --scope project",
        ], ["claude plugin marketplace remove bitzskills"]),
        "### Codex": ([
            "codex plugin marketplace add BitzLabs/BitzSkills", "codex plugin add bitz-core@bitzskills", "codex plugin add bitz-sdd@bitzskills",
            "codex plugin remove bitz-sdd@bitzskills",
        ], ["codex plugin marketplace upgrade bitzskills", "codex plugin marketplace remove bitzskills"]),
        "### Antigravity": ([
            f"git clone --branch {published} {HOME} ~/bitzskills", "agy plugin install ~/bitzskills/plugins/bitz-core",
            "agy plugin install ~/bitzskills/plugins/bitz-sdd", "git -C ~/bitzskills fetch origin tag <タグ>", "git -C ~/bitzskills checkout <タグ>",
        ], ["agy plugin uninstall bitz-sdd"]),
        "### CLI `bitz` と `bitz-sdd`": ([
            f"uv tool install {HOME}/releases/download/v{core}/bitz-{core}-py3-none-any.whl",
            f'uv tool install "git+{HOME}@v{core}#subdirectory=plugins/bitz-core"',
            f'uv tool install "git+{HOME}@{published}#subdirectory=plugins/bitz-sdd"',
        ], ["pip install bitz", "uv tool install bitz", "bitz --version", "bitz-sdd --version", "uv tool upgrade", "uv tool uninstall bitz", "uv tool uninstall bitz-sdd"]),
    }


# 囲みは、言語の名前によらず調べる
FENCE = re.compile(r"^( *)```[^\n`]*\n(.*?)^ *```$", re.MULTILINE | re.DOTALL)
COMMAND = re.compile(r"`((?:claude|codex|agy|git|gh|uv|uvx|pipx?|bitz|bitz-sdd) [^`]+)`")


def section(text, heading):
    if f"\n{heading}\n" not in text:
        return ""
    return re.split(r"\n#{2,3} ", text.split(f"\n{heading}\n", 1)[1], maxsplit=1)[0]


def guide_problems(files):
    """AC-01: ルートの README に、CLI ごとの手順と確かめた版があり、プラグインの README がその URL を示す。

    コマンドは、公開している版から作った一覧と、過不足なく、順も同じことを見る。
    """
    readme = files["README.md"]
    status = section(readme, "## 公開の状況")
    shown = re.search(r"^\| CLI `bitz` \| (\d+\.\d+\.\d+) \|$", status, re.MULTILINE)
    published = definition_ref(files)
    if shown is None or published is None or f"| `{published}` |" not in status:
        return ["公開の状況の版が、定義と違うか、ない"]
    problems = []
    for heading, (blocks, inline) in guide_commands(published, shown[1]).items():
        body = section(readme, heading)
        if [line.strip() for block in FENCE.finditer(body) for line in block[2].splitlines() if line.strip()] != blocks:
            problems.append(f"{heading}: 囲みのコマンドが違う")
        prose = FENCE.sub("", body)
        if [command for command in COMMAND.findall(prose) if not re.fullmatch(r"bitz(?:-sdd)? \d+\.\d+\.\d+|agy plugin install", command)] != inline:
            problems.append(f"{heading}: 文の中のコマンドが違う")
        if not 0 <= body.find("- **更新**: ") < body.find("- **取り除く**: "):
            problems.append(f"{heading}: 更新か、取り除くがない")
    outside = readme
    for heading in guide_commands(published, shown[1]):
        outside = outside.replace(section(readme, heading), "")
    if FENCE.search(outside) or COMMAND.search(outside):
        problems.append("決めた節の外に、コマンドがある")
    checked = section(readme, "### 確かめた CLI")
    problems.extend(f"{name}: 確かめた版がない" for name in ("Claude Code", "Codex", "Antigravity") if not re.search(rf"^\| {name} \| \d+\.\d+\.\d+ \|$", checked, re.MULTILINE))
    if not re.search(r"\d{4}-\d{2}-\d{2} に、", checked) or "ほかの AI の CLI と、ほかの版では確かめていません。" not in checked:
        problems.append("確かめた日か、確かめていない CLI を示していない")
    problems.extend(f"{name}: README がルートの README を示していない" for name in PLUGINS if f"({README_URL})" not in files.get(f"plugins/{name}/README.md", ""))
    return problems


def tags_here():
    return set(subprocess.run(["git", "tag", "--list"], cwd=ROOT, check=True, capture_output=True, text=True, timeout=60).stdout.split())


class DistributionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = load()
        cls.tags = tags_here()

    def changed(self, path, old, new):
        self.assertIn(old, self.files[path], path)
        return {**self.files, path: self.files[path].replace(old, new, 1)}

    def appended(self, path, text):
        return {**self.files, path: self.files.get(path, "") + text}

    def added_problems(self, path, text, tags):
        """文を加えたことで増えた、導入の手順の問題。今の文書に問題がないことを前提にしない。"""
        self.assertEqual(install_problems(self.files, tags), [])
        return install_problems(self.appended(path, text), tags)

    def without(self, path):
        return {key: value for key, value in self.files.items() if key != path}

    def test_ac01_root_readme_has_every_guide(self):
        self.assertEqual(guide_problems(self.files), [])

    def test_ac01_detects_missing_extra_and_old_guides(self):
        readme = self.files["README.md"]
        core = re.search(r"\| CLI `bitz` \| (\S+) \|", readme)[1]
        for heading, (blocks, inline) in guide_commands(definition_ref(self.files), core).items():
            body = section(readme, heading)
            for command in (*blocks, *inline):
                with self.subTest(heading=heading, command=command):
                    self.assertIn(command, body)
                    self.assertTrue(guide_problems({**self.files, "README.md": readme.replace(body, body.replace(command, "", 1))}))
            with self.subTest(heading=heading, extra=True):
                self.assertTrue(guide_problems({**self.files, "README.md": readme.replace(body, body + "\n`git pull` を実行します。\n")}))
                self.assertTrue(guide_problems({**self.files, "README.md": readme.replace(body, body + "\n`gh repo clone BitzLabs/BitzSkills` を実行します。\n")}))
                for language in ("text", "sh", ""):
                    extra = f"\n```{language}\ngit -C ~/bitzskills checkout main\n```\n"
                    self.assertTrue(guide_problems({**self.files, "README.md": readme.replace(body, body + extra)}))
        published = definition_ref(self.files)
        for old, new in ((f"| CLI `bitz` | {core} |", "| CLI `bitz` | 1.0.1 |"), (f"| `{published}` |", "| `skills-v0.0.9` |"), (f"@v{core}#", "@v1.1.99#"), ("### Codex\n", "### 別の CLI\n"),
                         ("ほかの版では確かめていません。", ""), ("## 必要なもの\n", "## 必要なもの\n\n`uv tool install x`\n")):
            with self.subTest(old=old):
                self.assertTrue(guide_problems(self.changed("README.md", old, new)))
        for name in PLUGINS:
            with self.subTest(name=name):
                self.assertTrue(guide_problems(self.changed(f"plugins/{name}/README.md", README_URL, HOME)))

    def test_next_release_passes_only_when_everything_moves(self):
        """次の版に正しく進めれば通り、1か所でも古いままなら失敗する。"""
        old, new = definition_ref(self.files), "skills-v99.0.0"
        tags = self.tags | {new}
        moved = {**self.files, **{path: self.files[path].replace(old, new) for path in ("README.md", DEFINITION)}}
        judge = lambda files: definition_problems(files, tags) + guide_problems(files) + install_problems(files, tags)
        self.assertEqual(judge(moved), [])
        for path in ("README.md", DEFINITION):
            parts = self.files[path].split(old)
            for index in range(len(parts) - 1):
                with self.subTest(path=path, index=index):
                    self.assertTrue(judge({**moved, path: "".join(part + (old if at == index else new) for at, part in enumerate(parts[:-1])) + parts[-1]}))

    def test_ac01_shown_versions_match_the_published_tag(self):
        manifest = subprocess.run(["git", "show", f"refs/tags/{definition_ref(self.files)}:plugins/bitz-sdd/plugin.json"], cwd=ROOT, check=True,
                                  capture_output=True, text=True, timeout=60).stdout
        shown = re.findall(r"`(bitz(?:-sdd)?) (\d+\.\d+\.\d+)` と表示", self.files["README.md"])
        released = RELEASE.search(self.files["README.md"])["tag"]
        self.assertEqual(sorted(shown), [("bitz", released), ("bitz-sdd", json.loads(manifest)["version"])])

    def test_ac02_definition(self):
        self.assertEqual(definition_problems(self.files, self.tags), [])

    def test_ac02_detects_bad_definition(self):
        def broken(change):
            data = json.loads(self.files[DEFINITION])
            change(data)
            return {**self.files, DEFINITION: json.dumps(data)}
        first = lambda data: data["plugins"][0]
        changes = {
            "名前": lambda data: data.update(name="other"), "所有者": lambda data: data["owner"].update(name="someone"),
            "足りない": lambda data: data["plugins"].pop(), "多い": lambda data: data["plugins"].append({**first(data), "name": "bitz-ddd"}),
            "重なり": lambda data: data["plugins"].append(first(data)), "タグがない": lambda data: first(data)["source"].update(ref="skills-v9.9.9"),
            "ブランチ": lambda data: [plugin["source"].update(ref="main") for plugin in data["plugins"]], "Core のタグ": lambda data: first(data)["source"].update(ref="v1.1.0"),
            "sha": lambda data: first(data)["source"].update(sha="0" * 40), "違うパス": lambda data: first(data)["source"].update(path="plugins/bitz-sdd"),
            "違う所有者": lambda data: first(data)["source"].update(url="https://github.com/someone/BitzSkills.git"), "説明": lambda data: first(data).update(description=""),
            "版": lambda data: first(data).update(version="9.9.9"), "hook": lambda data: first(data).update(hooks={}), "MCP": lambda data: data.update(mcpServers={}),
        }
        for name, change in changes.items():
            with self.subTest(name):
                self.assertTrue(definition_problems(broken(change), self.tags))
        self.assertTrue(definition_problems(self.without(DEFINITION), self.tags))

    def test_ac03_manifests_match(self):
        self.assertEqual(manifest_problems(self.files), [])

    def test_ac03_detects_differences(self):
        for name in PLUGINS:
            path = f"plugins/{name}/.claude-plugin/plugin.json"
            data = json.loads(self.files[path])
            for key in ("name", "version", "description"):
                for value in ("9.9.9", ""):
                    with self.subTest(name=name, key=key, value=value):
                        self.assertTrue(manifest_problems({**self.files, path: json.dumps({**data, key: value})}))
            with self.subTest(name=name, missing=True):
                self.assertTrue(manifest_problems(self.without(path)))

    def test_ac04_no_outside_reference(self):
        self.assertEqual(reference_problems(self.files), [])

    def test_ac04_known_paths_are_still_used_and_have_a_reason(self):
        self.assertEqual(set(KNOWN_PATHS) - set(outside_references(self.files)), set())
        self.assertTrue(all(KNOWN_PATHS.values()))

    def test_ac04_detects_outside_reference(self):
        for path in ("plugins/bitz-core/README.md", "plugins/bitz-sdd/skills/sdd-plan/SKILL.md"):
            for text in ("[仕様](../../../../docs/README.md)", "[試験](../../tests/a.md#x)", "`docs/02.設計書/03_SDDフロー.md`", "evals/skills/a.json",
                         "`uv run --project plugins/bitz-core x`", "[壊れた](references/no-such.md)", "`.spec/decisions/ADR-016.md`", "`./plugins/bitz-sdd`",
                         "「agents/release.md」", "規則は../../../../../AGENTS.mdにある", "`../../../../bitz-quality/README.md`", "既存のevals/skills/schemas/handoff.schema.jsonを使い、", "形はdocs/02.設計書/を見る", "[別](../../../bitz-quality/README.md)"):
                with self.subTest(path=path, text=text):
                    self.assertTrue(reference_problems(self.appended(path, "\n" + text + "\n")))
        for path, text in (("plugins/bitz-sdd/schemas/a.json", '{"a": "docs/x.md"}'), ("plugins/bitz-sdd/src/bitz_sdd/a.py", 'X = "docs/x.md"\n')):
            with self.subTest(path=path):
                self.assertTrue(reference_problems({**self.files, path: text}))

    def test_ac04_allows_urls_comments_and_specs(self):
        for path, text in (("plugins/bitz-core/README.md", f"\n[仕様]({HOME}/blob/main/docs/README.md)\n"),
                           ("plugins/bitz-sdd/src/bitz_sdd/a.py", '"""docs/x.md"""\n# docs/x.md\n'),
                           ("plugins/bitz-sdd/spec/a.md", "docs/x.md"), ("plugins/bitz-sdd/README.md", "\n[規範](spec/README.md)\n")):
            with self.subTest(path=path):
                self.assertEqual(reference_problems(self.appended(path, text)), [])

    def test_ac05_license(self):
        self.assertEqual(license_problems(self.files), [])
        for name in PLUGINS:
            with self.subTest(name=name):
                path = f"plugins/{name}/LICENSE"
                self.assertEqual(license_problems(self.without(path)), [name])
                self.assertEqual(license_problems({**self.files, path: "MIT"}), [name])

    def test_ac07_skills_show_an_openable_guide(self):
        self.assertEqual(missing_cli_problems(self.files), [])

    def test_ac07_detects_missing_guide(self):
        for (name, cli), path in MISSING_CLI_GUIDES.items():
            for new in ("../../README.md", HOME + "/issues"):
                with self.subTest(name=name, cli=cli, new=new):
                    broken = {**self.files, path: self.files[path].replace(README_URL, new)}
                    self.assertIn(f"{name}: {cli} がない時に、開ける導入の手順を示していない", missing_cli_problems(broken))
        self.assertTrue(missing_cli_problems({**self.files, "plugins/bitz-sdd/skills/new-skill/SKILL.md": "x"}))
        self.assertTrue(missing_cli_problems(self.appended("plugins/bitz-github/skills/github-pr/SKILL.md", "\n`bitz-sdd lint` を実行する。\n")))

    def test_ac07_each_cli_needs_its_own_guide(self):
        lines = self.files[EXTENSION].splitlines(keepends=True)
        for marker, cli in (("Coreの`bitz`がない", "bitz"), ("bitz-sdd --version` で起動を確かめる", "bitz-sdd")):
            kept = "".join(line for line in lines if marker not in line)
            self.assertNotEqual(kept, self.files[EXTENSION])
            with self.subTest(cli=cli):
                self.assertIn(f"sdd-track: {cli} がない時に、開ける導入の手順を示していない", missing_cli_problems({**self.files, EXTENSION: kept}))

    def test_ac08_install_commands_are_allowed_forms(self):
        self.assertEqual(install_problems(self.files, self.tags), [])
        self.assertGreaterEqual(len(install_commands(self.files["README.md"])), 2)

    def test_ac08_detects_bad_commands(self):
        git = "uv tool install \"git+https://github.com/BitzLabs/BitzSkills{}#subdirectory=plugins/{}\""
        other = "skills-v99.0.0"  # あるが、公開していない組合せのタグ
        tags = self.tags | {definition_ref(self.files), other, "v1.0.0"}
        bad = [git.format("", "bitz-core"), git.format("@main", "bitz-core"), git.format("@v1.1.99", "bitz-core"), git.format("@v1.0.0", "bitz-core"),
               git.format(f"@{other}", "bitz-core"), git.format(f"@{other}", "bitz-sdd"), git.format("@bitz-sdd-v0.22.0", "bitz-sdd"),
               git.format("@v1.1.0", "bitz-core").replace("BitzLabs", "someone"), git.format("@v1.1.0", "bitz-core").replace("github.com", "example.com"),
               git.format("@v1.1.0", "bitz-core").replace("uv tool install ", "uv tool install \\\n  ").replace("BitzLabs", "someone"),
               "uv tool install bitz", "uv tool install bitz-sdd", "pip install bitz", "pip3 install bitz", "python3 -m pip install bitz",
               "git clone https://github.com/someone/BitzSkills", "pipx install bitz", "uvx bitz", "uv tool run bitz", "uv add bitz",
               "uv tool install ./plugins/bitz-sdd", "claude plugin marketplace add someone/BitzSkills", "claude plugin install bitz-sdd@other",
               "git clone https://github.com/BitzLabs/BitzSkills ~/bitzskills", "git clone --branch main https://github.com/BitzLabs/BitzSkills ~/bitzskills",
               f"git clone --branch {other} https://github.com/BitzLabs/BitzSkills ~/bitzskills", "agy plugin install ~/other/plugins/bitz-sdd",
               f"uv tool install {HOME}/releases/download/v1.1.0/bitz-1.0.1-py3-none-any.whl",
               "uv tool install https://example.com/releases/download/v1.1.0/bitz-1.1.0-py3-none-any.whl"]
        for command in bad:
            for form in (command, f"導入するには`{command}`を実行します。", f"導入は{command}で行う", f"{command} の後に、`pip install bitz` を実行しないでください。",
                         f"`{command}` を使います。{WARNINGS[0]}", f"`{command}`を実行しない。"):
                with self.subTest(form=form):
                    self.assertTrue(self.added_problems("README.md", f"\n{form}\n", tags))

    def test_ac08_warnings_are_not_instructions(self):
        for warning in WARNINGS:
            with self.subTest(warning=warning):
                self.assertEqual(install_problems(self.appended("README.md", f"\n{warning}\n"), self.tags), [])
                self.assertTrue(any(warning in text for text in self.files.values()))
                self.assertTrue(self.added_problems("README.md", "\n" + warning.split("実行し")[0] + "実行する。\n", self.tags))

    def test_ac08_without_a_definition_skills_are_not_installable(self):
        problems = install_problems(self.without(DEFINITION), self.tags)
        for command in ("claude plugin marketplace add", "codex plugin add", "agy plugin install", "git clone", "#subdirectory=plugins/bitz-sdd"):
            with self.subTest(command=command):
                self.assertTrue(any(command in problem for problem in problems))
        self.assertFalse(any("bitz-core\"" in problem and "uv tool" in problem for problem in problems))

    def test_ac08_with_a_definition(self):
        published, other = definition_ref(self.files), "skills-v99.0.0"
        tags = self.tags | {other}
        git = "uv tool install \"git+https://github.com/BitzLabs/BitzSkills@{}#subdirectory=plugins/bitz-sdd\""
        cases = [(git.format(published), True), (git.format(other), False), ("claude plugin marketplace add BitzLabs/BitzSkills", True),
                 ("claude plugin marketplace add BitzLabs/BitzSkills#main", False), ("codex plugin marketplace add BitzLabs/BitzSkills --ref main", False),
                 ("claude plugin marketplace add someone/Other", False), ("claude plugin install bitz-sdd@bitzskills --scope project", True),
                 ("codex plugin add bitz-quality@bitzskills", True), ("claude plugin install bitz-sdd@other", False), ("claude plugin install other@bitzskills", False)]
        for command, good in cases:
            with self.subTest(command=command):
                self.assertEqual(self.added_problems("README.md", f"\n{command}\n", tags) == [], good)

    def test_ac08_commands_only_in_the_root_readme(self):
        good = install_commands(self.files["README.md"])[0]
        for path in ("plugins/bitz-core/README.md", "plugins/bitz-sdd/skills/sdd-plan/SKILL.md", "plugins/bitz-sdd/spec/README.md", "plugins/bitz-sdd/a.yml", TECH):
            for command in (good, "uvx bitz", "pipx install bitz", "uv tool install git+https://github.com/BitzLabs/BitzSkills", "claude plugin install bitz-sdd"):
                with self.subTest(path=path, command=command):
                    self.assertTrue(self.added_problems(path, f"\n{command}\n", self.tags))

    def test_handoff_schema_copy_is_identical(self):
        copy = ROOT / "plugins/bitz-sdd/skills/sdd-implement/references/handoff.schema.json"
        self.assertEqual(copy.read_bytes(), (ROOT / "evals/skills/schemas/handoff.schema.json").read_bytes())


if __name__ == "__main__":
    unittest.main()
