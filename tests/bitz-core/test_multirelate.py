"""`bitz.multirelate`（修飾IDの横断解決と関係の診断）の単体試験。

`02_仕様文書モデル/04_関係・トレースモデル.md` §5.1（関係の診断の優先順位）、
`02_仕様文書モデル/05_複合ワークスペース仕様.md` §4・§5.1・§9 を対象にする（Step 5B）。
"""

from __future__ import annotations

import os
import tempfile
import unittest

from bitz import multirelate
from bitz import pathown
from bitz.document import DocEntry


def _entry(doc_id, kind, status, *, path=None, frontmatter=None, statements=None):
    fm = dict(frontmatter or {})
    fm.setdefault("id", doc_id)
    return DocEntry(
        path=path or f".spec/x/{doc_id}.md",
        kind=kind,
        doc_id=doc_id,
        title=doc_id,
        status=status,
        frontmatter=fm,
        statements=statements or [],
        counted=True,
        statement_count=len(statements or []),
    )


class ResolveEdgeTests(unittest.TestCase):
    """関係・トレースモデル §5.1「1つの関係のエッジは次の順に検査し…」の優先順位を確認する。"""

    def setUp(self):
        self.web_tech = _entry("TECH-010", "TECH", "approved")
        self.api_tech = _entry("TECH-010", "TECH", "approved")  # 別のワークスペースの同一のローカルID
        self.root_req = _entry(
            "REQ-001", "REQ", "approved",
            statements=[{"id": "REQ-001:AC-01", "documentId": "REQ-001"}],
        )
        self.local_id_indices = {
            "web": {"TECH-010": self.web_tech},
            "api": {"TECH-010": self.api_tech},
            "platform": {"REQ-001": self.root_req},
        }
        self.local_stmt_indices = {
            "web": {},
            "api": {},
            "platform": {"REQ-001:AC-01": {"id": "REQ-001:AC-01", "documentId": "REQ-001"}},
        }
        self.known_ws_ids = {"web", "api", "platform"}

    def test_qualified_ok(self):
        status, entry, qid = multirelate.resolve_edge(
            "platform::REQ-001:AC-01", "web", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids
        )
        self.assertEqual(status, "ok")
        self.assertIs(entry, self.root_req)
        self.assertEqual(qid, "platform::REQ-001")

    def test_unqualified_local_ok(self):
        status, entry, qid = multirelate.resolve_edge(
            "TECH-010", "web", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids
        )
        self.assertEqual(status, "ok")
        self.assertIs(entry, self.web_tech)
        self.assertEqual(qid, "web::TECH-010")

    def test_unqualified_target_only_in_other_workspace(self):
        # 参照元が`platform`の場合、`TECH-010`は`web/api`にしかない（横断の意図を推測せず`MULTI-REF`）。
        status, reason, _qid = multirelate.resolve_edge(
            "TECH-010", "platform", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids
        )
        self.assertEqual((status, reason), ("diag", "unqualified-elsewhere"))

    def test_qualified_lexically_invalid_workspace(self):
        status, reason, _qid = multirelate.resolve_edge(
            "NotAWorkspace::REQ-001", "web", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids
        )
        self.assertEqual((status, reason), ("diag", "lexical"))

    def test_qualified_unknown_workspace(self):
        status, reason, _qid = multirelate.resolve_edge(
            "unknownws::REQ-001", "web", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids
        )
        self.assertEqual((status, reason), ("diag", "workspace-unknown"))

    def test_qualified_workspace_exists_target_missing(self):
        status, reason, _qid = multirelate.resolve_edge(
            "api::REQ-999", "web", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids
        )
        self.assertEqual((status, reason), ("diag", "missing"))

    def test_unqualified_missing_everywhere(self):
        status, reason, _qid = multirelate.resolve_edge(
            "TECH-999", "web", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids
        )
        self.assertEqual((status, reason), ("diag", "missing"))


class FieldDiagnosticsPriorityTests(unittest.TestCase):
    """`resolve_edge`の理由コードを実際の診断コードへ正しく変換することを確認する。"""

    def setUp(self):
        self.root_req = _entry(
            "REQ-001", "REQ", "approved",
            statements=[{"id": "REQ-001:AC-01", "documentId": "REQ-001"}],
        )
        self.local_id_indices = {"platform": {"REQ-001": self.root_req}, "web": {}}
        self.local_stmt_indices = {
            "platform": {"REQ-001:AC-01": {"id": "REQ-001:AC-01", "documentId": "REQ-001"}},
            "web": {},
        }
        self.known_ws_ids = {"platform", "web"}

    def _diag_for(self, relation_refs):
        entry = _entry(
            "TECH-010", "TECH", "approved",
            frontmatter={"relations": relation_refs},
        )
        diags = multirelate.field_diagnostics(
            entry, "web", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids, root_ws_id="platform"
        )
        self.assertEqual(len(diags), 1, diags)
        return diags[0]

    def test_unqualified_elsewhere_is_multi_ref(self):
        # "REQ-001"は`web`自身には無く、`platform`にだけある非修飾参照。
        d = self._diag_for({"refines": ["REQ-001"]})
        self.assertEqual(d.code, "SPEC-MULTI-REF-001")

    def test_qualified_workspace_unknown_is_multi_ref(self):
        d = self._diag_for({"refines": ["unknownws::REQ-001"]})
        self.assertEqual(d.code, "SPEC-MULTI-REF-001")

    def test_qualified_missing_target_is_relation_missing(self):
        d = self._diag_for({"requires": ["platform::REQ-999"]})
        self.assertEqual(d.code, "SPEC-RELATION-MISSING-001")

    def test_qualified_kind_mismatch_is_relation_type(self):
        # TECHの`refines`はREQ／TECHしか許可しない。ADRを`refines`の参照先に指定すると文書種別の不適合になる。
        adr = _entry("ADR-001", "ADR", "accepted")
        self.local_id_indices["platform"]["ADR-001"] = adr
        d = self._diag_for({"refines": ["platform::ADR-001"]})
        self.assertEqual(d.code, "CTX-RELATION-TYPE-001")

    def test_qualified_resolved_is_no_diagnostic(self):
        entry = _entry(
            "TECH-010", "TECH", "approved",
            frontmatter={"relations": {"refines": ["platform::REQ-001:AC-01"]}},
        )
        diags = multirelate.field_diagnostics(
            entry, "web", self.local_id_indices, self.local_stmt_indices, self.known_ws_ids, root_ws_id="platform"
        )
        self.assertEqual(diags, [])


class PathOwnershipTests(unittest.TestCase):
    """`_resolve_owned_path`（複合ワークスペース仕様 §5.1・安全な入出力・互換性 §6）の所有境界と存在の判定を確認する。

    所有はNFCにした字句のパスのセグメント単位の包含で判定し、シンボリックリンクは辿らない。
    """

    def resolve(self, root: str, rel_path: str, roots: list[str]) -> str:
        return multirelate._resolve_owned_path(pathown.PathResolver(root), rel_path, roots)

    def test_symlink_to_another_workspace_is_absent_not_an_ownership_violation(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = os.path.join(tmp, "web")
            api = os.path.join(tmp, "api")
            os.makedirs(os.path.join(web, "src"))
            os.makedirs(os.path.join(api, "src"))
            with open(os.path.join(api, "src", "session.py"), "w") as f:
                f.write("x")
            os.symlink(os.path.join(api, "src", "session.py"), os.path.join(web, "src", "shared.py"))

            # 字句のパス`src/shared.py`は`web`の所有領域にあり、末端がシンボリックリンクなので存在しない。リンク先は使わない。
            self.assertEqual(self.resolve(web, "src/shared.py", [web, api]), pathown.ABSENT)

    def test_symlink_inside_ownership_is_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            web = os.path.join(tmp, "web")
            os.makedirs(os.path.join(web, "src"))
            with open(os.path.join(web, "src", "real.py"), "w") as f:
                f.write("x")
            os.symlink(os.path.join(web, "src", "real.py"), os.path.join(web, "src", "alias.py"))

            self.assertEqual(self.resolve(web, "src/alias.py", [web]), pathown.ABSENT)
            self.assertEqual(self.resolve(web, "src/real.py", [web]), pathown.EXISTS)

    def test_missing_path_is_absent(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(self.resolve(tmp, "no/such/file.py", [tmp]), pathown.ABSENT)

    def test_root_workspace_path_inside_a_member_is_an_ownership_violation_whether_or_not_it_exists(self):
        with tempfile.TemporaryDirectory() as tmp:
            member = os.path.join(tmp, "apps", "web")
            os.makedirs(os.path.join(member, "src"))
            with open(os.path.join(member, "src", "a.py"), "w") as f:
                f.write("x")
            roots = [tmp, member]
            self.assertEqual(self.resolve(tmp, "apps/web/src/a.py", roots), multirelate.OWNERSHIP_VIOLATION)
            self.assertEqual(self.resolve(tmp, "apps/web/src/absent.py", roots), multirelate.OWNERSHIP_VIOLATION)
            self.assertEqual(self.resolve(member, "src/a.py", roots), pathown.EXISTS)

    def test_sibling_with_the_member_name_prefix_is_owned_by_the_root(self):
        with tempfile.TemporaryDirectory() as tmp:
            member = os.path.join(tmp, "apps", "web")
            os.makedirs(member)
            os.makedirs(os.path.join(tmp, "apps", "web2"))
            with open(os.path.join(tmp, "apps", "web2", "a.py"), "w") as f:
                f.write("x")
            self.assertEqual(self.resolve(tmp, "apps/web2/a.py", [tmp, member]), pathown.EXISTS)


class CoversAllowedRefsTests(unittest.TestCase):
    """関係・トレースモデル §9の、直接`refines`する場合の横断`covers`の許可を確認する。"""

    def test_cross_workspace_direct_refines_statement_allowed(self):
        root_req = _entry(
            "REQ-001", "REQ", "approved",
            statements=[{"id": "REQ-001:AC-01", "documentId": "REQ-001"}],
        )
        local_id_indices = {"platform": {"REQ-001": root_req}, "web": {}}
        local_stmt_indices = {
            "platform": {"REQ-001:AC-01": {"id": "REQ-001:AC-01", "documentId": "REQ-001"}},
            "web": {},
        }
        known_ws_ids = {"platform", "web"}
        entry = _entry(
            "TECH-010", "TECH", "approved",
            frontmatter={
                "relations": {"refines": ["platform::REQ-001:AC-01"]},
                "tests": [{"path": "tests/t.py", "covers": ["platform::REQ-001:AC-01"]}],
            },
        )
        allowed_stmt, allowed_doc = multirelate._covers_allowed_refs(
            entry, "web", local_id_indices, local_stmt_indices, known_ws_ids
        )
        self.assertIn("platform::REQ-001:AC-01", allowed_stmt)
        # TECH-010自身は規範文を持たないため、自身のIDも(b)により別途許可される。
        self.assertEqual(allowed_doc, {"TECH-010"})

    def test_non_refines_target_not_allowed(self):
        root_req = _entry(
            "REQ-002", "REQ", "approved",
            statements=[{"id": "REQ-002:AC-01", "documentId": "REQ-002"}],
        )
        local_id_indices = {"platform": {"REQ-002": root_req}, "web": {}}
        local_stmt_indices = {
            "platform": {"REQ-002:AC-01": {"id": "REQ-002:AC-01", "documentId": "REQ-002"}},
            "web": {},
        }
        known_ws_ids = {"platform", "web"}
        entry = _entry("TECH-010", "TECH", "approved", frontmatter={"relations": {}})
        allowed_stmt, _allowed_doc = multirelate._covers_allowed_refs(
            entry, "web", local_id_indices, local_stmt_indices, known_ws_ids
        )
        self.assertNotIn("platform::REQ-002:AC-01", allowed_stmt)


class GlobalCycleDiagnosticsTests(unittest.TestCase):
    """関係・トレースモデル §4「`requires`と`refines`を合わせた意味上の依存グラフ…の循環を禁止する」。

    複合ワークスペースでは横断エッジ（修飾IDで解決したエッジ）も含めたグラフで循環を検出することを確認する。
    """

    def test_cross_workspace_requires_cycle_is_detected(self):
        # 向きを満たす横断の循環は、ルートワークスペースのTASKとメンバーのTASKの`requires`の間でだけ生じる（複合ワークスペース仕様 §4.2）。
        # platform::TASK-A --requires--> web::TASK-B --requires--> platform::TASK-A
        root_a = _entry(
            "TASK-A", "TASK", "open",
            frontmatter={"relations": {"requires": ["web::TASK-B"]}},
        )
        web_b = _entry(
            "TASK-B", "TASK", "open",
            frontmatter={"relations": {"requires": ["platform::TASK-A"]}},
        )
        entries_by_ws = {"platform": [root_a], "web": [web_b]}
        diags = multirelate.global_cycle_diagnostics(entries_by_ws, root_ws_id="platform")
        codes = [(d.code, d.source["workspaceId"]) for d in diags]
        self.assertIn(("CTX-CYCLE-001", "web"), codes)
        self.assertIn(("CTX-CYCLE-001", "platform"), codes)

    def test_mixed_refines_and_requires_cross_workspace_cycle_is_detected(self):
        # 向きを検査しないエッジ（`context`の、起点ワークスペースでない文書の`refines`）は従来どおり循環の検査に含める（§4.2）。
        # platform::REQ-001 --refines--> web::REQ-010 --refines--> platform::REQ-001（起点ワークスペースは`api`）
        root_req = _entry(
            "REQ-001", "REQ", "approved",
            frontmatter={"relations": {"refines": ["web::REQ-010"]}},
        )
        web_req = _entry(
            "REQ-010", "REQ", "approved",
            frontmatter={"relations": {"refines": ["platform::REQ-001"]}},
        )
        entries_by_ws = {"platform": [root_req], "web": [web_req], "api": []}
        diags = multirelate.global_cycle_diagnostics(
            entries_by_ws, root_ws_id="platform", direction_checked=multirelate.direction_checked_for("api")
        )
        codes = {(d.code, d.source["workspaceId"]) for d in diags}
        self.assertIn(("CTX-CYCLE-001", "platform"), codes)
        self.assertIn(("CTX-CYCLE-001", "web"), codes)
        # `check`（すべてのエッジを検査する）では、ルートワークスペースからメンバーへの`refines`は違反で、グラフに含めない。
        self.assertEqual(multirelate.global_cycle_diagnostics(entries_by_ws, root_ws_id="platform"), [])

    def test_cross_workspace_related_cycle_is_not_detected(self):
        # `related`は循環検査の対象外（関係・トレースモデル §4「`related`の循環は許可し探索しない」）。
        web_a = _entry(
            "TECH-A", "TECH", "approved",
            frontmatter={"relations": {"related": ["api::TECH-B"]}},
        )
        api_b = _entry(
            "TECH-B", "TECH", "approved",
            frontmatter={"relations": {"related": ["web::TECH-A"]}},
        )
        entries_by_ws = {"web": [web_a], "api": [api_b]}
        diags = multirelate.global_cycle_diagnostics(entries_by_ws, root_ws_id="platform")
        self.assertEqual(diags, [])

    def test_no_cycle_is_no_diagnostic(self):
        web_a = _entry(
            "TECH-A", "TECH", "approved",
            frontmatter={"relations": {"requires": ["api::TECH-B"]}},
        )
        api_b = _entry("TECH-B", "TECH", "approved")
        entries_by_ws = {"web": [web_a], "api": [api_b]}
        diags = multirelate.global_cycle_diagnostics(entries_by_ws, root_ws_id="platform")
        self.assertEqual(diags, [])


if __name__ == "__main__":
    unittest.main()
