"""Integration tests over the full corpus.

These pin the *claims* the thesis makes, not the exact numbers, so the corpus
and rule pack can grow without making the suite brittle.  If a claim stops
holding, the test fails.
"""

import unittest
from pathlib import Path

from cloudguard import Engine, Remediator, RiskModel
from cloudguard.scenario import load_all

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "rules" / "policy.yaml"
SCENARIOS = ROOT / "scenarios"


def run(mode, model=None):
    engine = Engine.from_yaml(str(RULES))
    model = model or RiskModel()
    total = {
        "applied": 0, "gated": 0, "unsafe": 0, "verified": 0,
        "plannable": 0, "impact_prone": 0,
    }
    for sc in load_all(SCENARIOS):
        graph = sc.graph.copy()
        report = Remediator(graph, engine, risk_model=model, mode=mode, dry_run=False).run(
            engine.scan(graph)
        )
        for rec in report.records:
            total["plannable"] += 1
            impact = sc.impact_of(rec.plan.resource_id, rec.changed_paths) is not None
            total["impact_prone"] += int(impact)
            if rec.applied:
                total["applied"] += 1
                total["verified"] += int(bool(rec.verified))
                total["unsafe"] += int(impact)
            if rec.gated:
                total["gated"] += 1
    return total


class SafetyClaimTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.naive = run("naive")
        cls.gated_v1 = run("gated", RiskModel(prod_permission_floor=False))
        cls.gated_v2 = run("gated", RiskModel(prod_permission_floor=True))

    def test_corpus_contains_outage_prone_targets(self):
        self.assertGreaterEqual(self.naive["impact_prone"], 8)

    def test_ungated_automation_causes_outages(self):
        """The baseline must actually fail, otherwise there is nothing to compare."""
        self.assertGreater(self.naive["unsafe"], 0)

    def test_gating_reduces_unsafe_remediations(self):
        self.assertLess(self.gated_v1["unsafe"], self.naive["unsafe"])

    def test_v2_policy_eliminates_unsafe_remediations(self):
        self.assertEqual(self.gated_v2["unsafe"], 0)

    def test_every_applied_remediation_verifies(self):
        for name, arm in (("naive", self.naive), ("v1", self.gated_v1), ("v2", self.gated_v2)):
            self.assertEqual(arm["applied"], arm["verified"], f"{name}: unverified change applied")

    def test_gating_trades_coverage_for_safety(self):
        self.assertGreater(self.naive["applied"], self.gated_v2["applied"])

    def test_some_work_still_reaches_humans(self):
        self.assertGreater(self.gated_v2["gated"], 0)


class DetectionClaimTest(unittest.TestCase):
    def test_recall_is_total_and_precision_improves(self):
        aware = Engine.from_yaml(str(RULES))
        baseline = Engine.from_yaml(str(RULES), naive=True)
        stats = {}
        for arm, engine in (("aware", aware), ("baseline", baseline)):
            tp = fp = fn = 0
            for sc in load_all(SCENARIOS):
                found = {(f.rule_id, f.resource_id) for f in engine.scan(sc.graph)}
                tp += len(found & sc.expected)
                fp += len(found - sc.expected)
                fn += len(sc.expected - found)
            stats[arm] = (tp, fp, fn)
        self.assertEqual(stats["aware"][2], 0, "context-aware arm missed a known finding")
        self.assertEqual(stats["baseline"][2], 0, "baseline should not miss findings either")
        self.assertLess(stats["aware"][1], stats["baseline"][1], "context-aware arm should be more precise")


if __name__ == "__main__":
    unittest.main()
