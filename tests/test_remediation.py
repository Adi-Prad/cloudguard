"""Tests for actions, risk scoring, gating, verification and rollback."""

import unittest
from pathlib import Path

from cloudguard import Engine, Remediator, RiskModel, plan_from_finding
from cloudguard.model import CloudGraph, Resource
from cloudguard.remediation import Action, Executor
from cloudguard.scenario import load_all

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "rules" / "policy.yaml"
SCENARIOS = ROOT / "scenarios"


def scenario(name):
    return next(s for s in load_all(SCENARIOS) if s.name == name)


class ActionTest(unittest.TestCase):
    def test_path_is_resolved_against_resource_root(self):
        """Regression: paths are document-relative, not properties-relative."""
        res = Resource(id="b", type="aws_s3_bucket", properties={"acl": "public-read"})
        Action(kind="set_attribute", path="properties.acl", value="private").apply(res)
        self.assertEqual(res.properties["acl"], "private")
        self.assertNotIn("properties", res.properties)

    def test_tags_are_reachable(self):
        res = Resource(id="b", type="aws_s3_bucket", tags={"env": "dev"})
        Action(kind="set_attribute", path="tags.env", value="prod").apply(res)
        self.assertEqual(res.tags["env"], "prod")

    def test_path_must_be_rooted(self):
        with self.assertRaises(ValueError):
            Action(kind="set_attribute", path="acl", value="private").validate()

    def test_whole_mapping_replacement_refused(self):
        res = Resource(id="b", type="aws_s3_bucket", properties={"a": 1})
        with self.assertRaises(ValueError):
            Action(kind="set_attribute", path="properties", value={}).apply(res)

    def test_remove_list_items_with_predicate(self):
        res = Resource(
            id="sg",
            type="aws_security_group",
            properties={
                "ingress": [
                    {"from_port": 22, "to_port": 22, "cidr_blocks": ["0.0.0.0/0"]},
                    {"from_port": 443, "to_port": 443, "cidr_blocks": ["0.0.0.0/0"]},
                ]
            },
        )
        Action(
            kind="remove_list_items",
            path="properties.ingress",
            where="item.to_port == 22",
        ).apply(res)
        self.assertEqual([r["to_port"] for r in res.properties["ingress"]], [443])

    def test_remove_list_items_requires_where(self):
        with self.assertRaises(ValueError):
            Action(kind="remove_list_items", path="properties.ingress").validate()


class DryRunTest(unittest.TestCase):
    def test_dry_run_reports_but_does_not_persist(self):
        sc = scenario("s1_dev_public_bucket")
        graph = sc.graph.copy()
        engine = Engine.from_yaml(str(RULES))
        executor = Executor(graph, engine, dry_run=True)
        findings = engine.scan(graph)
        plan = plan_from_finding(findings[0], graph, RiskModel())
        self.assertIsNotNone(plan)
        result = executor.apply(plan)
        self.assertTrue(result.ok)
        self.assertEqual(graph.by_id("s3-dev-assets").properties["acl"], "public-read")


class VerifyTest(unittest.TestCase):
    def setUp(self):
        self.sc = scenario("s1_dev_public_bucket")
        self.graph = self.sc.graph.copy()
        self.engine = Engine.from_yaml(str(RULES))
        self.executor = Executor(self.graph, self.engine, dry_run=False)
        self.findings = self.engine.scan(self.graph)

    def _plan(self, rule_id):
        f = next(f for f in self.findings if f.rule_id == rule_id)
        return plan_from_finding(f, self.graph, RiskModel())

    def test_verification_succeeds_for_correct_fix(self):
        plan = self._plan("CG-S3-001")
        result = self.executor.apply(plan)
        self.assertTrue(result.ok)
        result = self.executor.verify(plan, result)
        self.assertTrue(result.verified)

    def test_verification_fails_for_ineffective_fix(self):
        plan = self._plan("CG-S3-001")
        plan.actions[0].value = "public-read-write"  # still public
        result = self.executor.apply(plan)
        result = self.executor.verify(plan, result)
        self.assertFalse(result.verified)

    def test_rollback_restores_state(self):
        plan = self._plan("CG-S3-001")
        result = self.executor.apply(plan)
        self.assertEqual(self.graph.by_id("s3-dev-assets").properties["acl"], "private")
        self.assertTrue(self.executor.rollback(result, plan.resource_id))
        self.assertEqual(self.graph.by_id("s3-dev-assets").properties["acl"], "public-read")


class RiskModelTest(unittest.TestCase):
    def test_factors_are_monotonic(self):
        model = RiskModel()
        plain = Resource(id="a", type="aws_s3_bucket", properties={})
        exposed = Resource(id="b", type="aws_s3_bucket", properties={"acl": "public-read"})
        g = CloudGraph([plain, exposed])
        low, _ = model.score(g, plain, [Action("set_attribute", "properties.acl", "private")], "config")
        high, _ = model.score(
            g, exposed, [Action("set_attribute", "properties.acl", "private")], "config"
        )
        self.assertGreater(high, low)

    def test_production_increases_risk(self):
        model = RiskModel()
        dev = Resource(id="a", type="aws_db_instance", tags={"env": "dev"})
        prod = Resource(id="b", type="aws_db_instance", tags={"env": "prod"})
        g = CloudGraph([dev, prod])
        acts = [Action("set_attribute", "properties.multi_az", True)]
        self.assertGreater(
            model.score(g, prod, acts, "config")[0], model.score(g, dev, acts, "config")[0]
        )

    def test_permission_change_outranks_config_change(self):
        model = RiskModel()
        a = Resource(id="a", type="aws_s3_bucket")
        g = CloudGraph([a])
        acts = [Action("set_attribute", "properties.acl", "private")]
        self.assertGreater(
            model.score(g, a, acts, "permission")[0], model.score(g, a, acts, "config")[0]
        )

    def test_autonomy_bands(self):
        model = RiskModel()
        self.assertEqual(model.autonomy_for(0.10), "auto")
        self.assertEqual(model.autonomy_for(0.50), "approve")
        self.assertEqual(model.autonomy_for(0.90), "manual")

    def test_production_permission_floor_overrides_weighted_score(self):
        prod = Resource(id="a", type="aws_iam_policy", tags={"env": "prod"})
        g = CloudGraph([prod])
        acts = [Action("set_attribute", "properties.x", 1)]
        plain = RiskModel()
        floored = RiskModel(prod_permission_floor=True)
        raw, _ = plain.score(g, prod, acts, "permission")
        self.assertEqual(plain.autonomy_for(raw, prod, "permission"), "auto")
        self.assertEqual(floored.autonomy_for(raw, prod, "permission"), "approve")


class GatingTest(unittest.TestCase):
    def test_gated_mode_withholds_non_auto_plans(self):
        sc = scenario("s2_prod_cdn_bucket")
        graph = sc.graph.copy()
        engine = Engine.from_yaml(str(RULES))
        report = Remediator(graph, engine, mode="gated", dry_run=False).run(engine.scan(graph))
        self.assertEqual(report.applied, 0)
        self.assertEqual(report.gated, report.planned)

    def test_naive_mode_applies_everything(self):
        sc = scenario("s2_prod_cdn_bucket")
        graph = sc.graph.copy()
        engine = Engine.from_yaml(str(RULES))
        report = Remediator(graph, engine, mode="naive", dry_run=False).run(engine.scan(graph))
        self.assertGreater(report.applied, 0)
        self.assertEqual(report.gated, 0)

    def test_advisory_findings_are_never_planned(self):
        engine = Engine.from_yaml(str(RULES))
        for sc in load_all(SCENARIOS):
            graph = sc.graph.copy()
            rem = Remediator(graph, engine, mode="gated", dry_run=False)
            findings = engine.scan(graph)
            planned = {(p.finding.rule_id, p.resource_id) for p in rem.plan_all(findings)}
            advisory = {(f.rule_id, f.resource_id) for f in findings if not f.remediation}
            self.assertEqual(planned & advisory, set())


if __name__ == "__main__":
    unittest.main()
