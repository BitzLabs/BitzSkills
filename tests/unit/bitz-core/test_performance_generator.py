"""性能データセットの生成器が、ワークスペースをまたぐ関係の向きと閉包の形を検査することを確かめる（ADR-089）。"""

from __future__ import annotations

from collections import defaultdict
import importlib.util
import json
from pathlib import Path
import sys
import unittest


ROOT = Path(__file__).resolve().parents[3]
SPEC = importlib.util.spec_from_file_location(
    "generate_fixture", ROOT / "fixtures/core/performance/scripts/generate_fixture.py")
generate_fixture = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = generate_fixture
SPEC.loader.exec_module(generate_fixture)


def multi_manifest() -> dict:
    return json.loads((ROOT / "fixtures/core/performance/datasets/core-multi-workspace-v2.json").read_text(encoding="utf-8"))


class RelationDirectionTests(unittest.TestCase):
    def test_multi_workspace_model_crosses_only_from_member_to_root(self):
        _, _, relations = generate_fixture.multi_workspace_model(multi_manifest())
        generate_fixture.check_relation_directions(relations)
        crossing = sorted(
            (owner, kind, target)
            for owner, targets in relations.items()
            for kind, target in targets
            if "::" in target
        )
        self.assertEqual(crossing, [
            (("ws01", 1), "refines", "root::REQ-000001"),
            (("ws02", 1), "refines", "root::REQ-000001"),
        ])

    def test_root_to_member_relation_is_rejected(self):
        relations = defaultdict(list)
        generate_fixture.add_relation(relations, ("root", 1), "ws01::REQ-000002")
        with self.assertRaisesRegex(ValueError, "向きが許されません"):
            generate_fixture.check_relation_directions(relations)

    def test_member_to_member_relation_is_rejected(self):
        relations = defaultdict(list)
        generate_fixture.add_relation(relations, ("ws01", 1), "ws02::REQ-000002", "refines")
        with self.assertRaisesRegex(ValueError, "向きが許されません"):
            generate_fixture.check_relation_directions(relations)

    def test_unknown_relation_kind_is_rejected(self):
        relations = defaultdict(list)
        with self.assertRaisesRegex(ValueError, "未対応の関係の種類"):
            generate_fixture.add_relation(relations, ("root", 1), "REQ-000002", "addresses")


class ContextClosureTests(unittest.TestCase):
    def test_context_reaches_twenty_documents_in_three_workspaces(self):
        _, _, relations = generate_fixture.multi_workspace_model(multi_manifest())
        reached = generate_fixture.context_closure(relations, ("root", 1))
        self.assertEqual(len(reached), 20)
        self.assertEqual(sorted({workspace for workspace, _ in reached}), ["root", "ws01", "ws02"])
        self.assertEqual(sum(1 for workspace, _ in reached if workspace == "root"), 7)
        self.assertEqual(sum(1 for workspace, _ in reached if workspace == "ws01"), 7)
        self.assertEqual(sum(1 for workspace, _ in reached if workspace == "ws02"), 6)

    def test_upward_documents_are_not_followed_downward(self):
        # 上方向で着いた文書（root::REQ-000002）を`refines`する文書は、閉包へ入らない（関係・トレースモデル §6.1の2.）。
        relations = defaultdict(list)
        generate_fixture.add_relation(relations, ("root", 1), "REQ-000002")
        generate_fixture.add_relation(relations, ("ws01", 1), "root::REQ-000002", "refines")
        relations[("root", 2)]
        reached = generate_fixture.context_closure(relations, ("root", 1))
        self.assertEqual(reached, {("root", 1), ("root", 2)})


if __name__ == "__main__":
    unittest.main()
