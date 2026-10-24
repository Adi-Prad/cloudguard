"""The label-leakage boundary is a validity requirement, not a nicety.

If observed configuration and ground-truth labels are not separated by
construction, every measured precision/recall figure is meaningless.  These
tests assert the separation mechanically.
"""

import json
import tempfile
import unittest
from pathlib import Path

from cloudguard.scenario import ScenarioError, load, load_all

ROOT = Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "scenarios"


class LoadTest(unittest.TestCase):
    def test_corpus_loads(self):
        scenarios = load_all(SCENARIOS)
        self.assertEqual(len(scenarios), 6)
        self.assertEqual(sum(len(s.expected) for s in scenarios), 33)

    def test_no_private_keys_in_graph(self):
        for sc in load_all(SCENARIOS):
            for res in sc.graph.resources.values():
                self.assertFalse(
                    [k for k in res.properties if k.startswith("_")],
                    f"{sc.name}/{res.id} leaked a label into observed state",
                )

    def test_impact_labels_are_only_held_by_evaluator(self):
        sc = load_all(SCENARIOS)[1]
        self.assertIn("s3-prod-web", sc.breaks_if)
        # Not observable through the graph:
        self.assertNotIn("_breaks_if", sc.graph.by_id("s3-prod-web").properties)

    def test_ground_truth_references_real_resources(self):
        for sc in load_all(SCENARIOS):
            for _, rid in sc.expected:
                self.assertIn(rid, sc.graph.resources, sc.name)

    def test_unexpected_private_key_rejected(self):
        payload = {
            "name": "bad",
            "resources": [
                {
                    "id": "x",
                    "type": "aws_s3_bucket",
                    "properties": {"acl": "private"},
                    "_answer": "this is not an allowed label key",
                }
            ],
            "ground_truth": {"expected_findings": []},
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ScenarioError):
                load(p)

    def test_ground_truth_unknown_resource_rejected(self):
        payload = {
            "name": "bad",
            "resources": [{"id": "x", "type": "aws_s3_bucket", "properties": {}}],
            "ground_truth": {"expected_findings": [{"rule_id": "R", "resource_id": "nope"}]},
        }
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "bad.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaises(ScenarioError):
                load(p)


class ImpactMatchTest(unittest.TestCase):
    def test_prefix_matching_both_directions(self):
        sc = next(s for s in load_all(SCENARIOS) if s.name == "s2_prod_cdn_bucket")
        self.assertIsNotNone(sc.impact_of("s3-prod-web", ["properties.acl"]))
        self.assertIsNone(sc.impact_of("s3-prod-web", ["properties.encryption"]))
        self.assertIsNone(sc.impact_of("cf-prod-web", ["properties.acl"]))

    def test_unknown_resource_never_impacts(self):
        sc = load_all(SCENARIOS)[0]
        self.assertIsNone(sc.impact_of("no-such-resource", ["properties.acl"]))


if __name__ == "__main__":
    unittest.main()
