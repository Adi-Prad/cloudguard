"""Tests for rule loading, validation and the two detection arms."""

import textwrap
import unittest
from pathlib import Path

from cloudguard.engine import Engine, RuleError
from cloudguard.scenario import load_all

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "rules" / "policy.yaml"
SCENARIOS = ROOT / "scenarios"


def write_rule(tmpdir, body: str) -> str:
    p = Path(tmpdir) / "rules.yaml"
    p.write_text(textwrap.dedent(body), encoding="utf-8")
    return str(p)


class LoadTest(unittest.TestCase):
    def test_pack_loads(self):
        engine = Engine.from_yaml(str(RULES))
        self.assertEqual(len(engine.rules), 26)
        self.assertEqual(sum(1 for r in engine.rules if not r.remediation), 7)

    def test_pack_lints_clean(self):
        self.assertEqual(Engine.from_yaml(str(RULES)).lint(), [])

    def test_duplicate_ids_rejected(self):
        import tempfile

        body = """
        rules:
          - {id: X-1, title: a, severity: LOW, condition: "1 == 1"}
          - {id: X-1, title: b, severity: LOW, condition: "1 == 1"}
        """
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(RuleError):
                Engine.from_yaml(write_rule(td, body))

    def test_bad_severity_rejected(self):
        import tempfile

        body = """
        rules:
          - {id: X-1, title: a, severity: SPICY, condition: "1 == 1"}
        """
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(RuleError):
                Engine.from_yaml(write_rule(td, body))

    def test_unsafe_condition_rejected_at_load_time(self):
        import tempfile

        body = """
        rules:
          - {id: X-1, title: a, severity: LOW, condition: "__import__('os').system('id')"}
        """
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(RuleError):
                Engine.from_yaml(write_rule(td, body))

    def test_lint_warns_when_context_rule_has_no_baseline(self):
        import tempfile

        body = """
        rules:
          - id: X-1
            title: uses graph
            severity: LOW
            applies_to: [aws_s3_bucket]
            condition: "fan_in(r.id) > 0"
        """
        with tempfile.TemporaryDirectory() as td:
            engine = Engine.from_yaml(write_rule(td, body))
            self.assertEqual(len(engine.lint()), 1)


class ArmTest(unittest.TestCase):
    def test_arms_differ_only_by_extra_baseline_findings(self):
        aware = Engine.from_yaml(str(RULES))
        baseline = Engine.from_yaml(str(RULES), naive=True)
        for sc in load_all(SCENARIOS):
            a = {(f.rule_id, f.resource_id) for f in aware.scan(sc.graph)}
            b = {(f.rule_id, f.resource_id) for f in baseline.scan(sc.graph)}
            self.assertTrue(a <= b, f"{sc.name}: aware arm found something baseline did not")

    def test_compensating_control_suppresses_finding(self):
        aware = Engine.from_yaml(str(RULES))
        baseline = Engine.from_yaml(str(RULES), naive=True)
        sc = next(s for s in load_all(SCENARIOS) if s.name == "s6_mixed_estate")
        a = {(f.rule_id, f.resource_id) for f in aware.scan(sc.graph)}
        b = {(f.rule_id, f.resource_id) for f in baseline.scan(sc.graph)}
        self.assertIn(("CG-S3-001", "s3-prod-media"), b)
        self.assertNotIn(("CG-S3-001", "s3-prod-media"), a)

    def test_findings_sorted_by_severity(self):
        engine = Engine.from_yaml(str(RULES))
        sc = next(s for s in load_all(SCENARIOS) if s.name == "s6_mixed_estate")
        sev = [f.severity for f in engine.scan(sc.graph)]
        order = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}
        self.assertEqual(sev, sorted(sev, key=lambda s: -order[s]))


if __name__ == "__main__":
    unittest.main()
