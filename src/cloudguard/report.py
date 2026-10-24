"""Markdown rendering for findings and remediation plans.

Kept separate from the CLI so the same renderers can be used to regenerate the
report appendix in the documentation.
"""

from __future__ import annotations

from typing import Any, Iterable

from .engine import Finding
from .remediation import Plan, RemediationReport

SEVERITY_BADGE = {
    "CRITICAL": "CRIT",
    "HIGH": "HIGH",
    "MEDIUM": "MED",
    "LOW": "LOW",
    "INFO": "INFO",
}


def table(headers: list[str], rows: Iterable[Iterable[Any]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for row in rows:
        out.append("| " + " | ".join("" if c is None else str(c) for c in row) + " |")
    return "\n".join(out)


def standards_brief(standards: dict[str, Any]) -> str:
    bits = []
    for key, value in standards.items():
        if isinstance(value, (list, tuple)):
            value = ", ".join(str(v) for v in value)
        bits.append(f"{key}:{value}")
    return "; ".join(bits)


def findings_table(findings: list[Finding]) -> str:
    return table(
        ["severity", "rule", "resource", "evidence", "standards"],
        [
            (
                SEVERITY_BADGE.get(f.severity, f.severity),
                f.rule_id,
                f.resource_id,
                ", ".join(f"{k}={v}" for k, v in f.evidence.items())[:60],
                standards_brief(f.standards)[:60],
            )
            for f in findings
        ],
    )


def plans_table(plans: list[Plan]) -> str:
    return table(
        ["risk", "autonomy", "change", "rule", "resource", "action"],
        [
            (
                f"{p.risk:.3f}",
                p.autonomy,
                p.change_class,
                p.finding.rule_id,
                p.resource_id,
                "; ".join(f"{a.kind}:{a.path}" for a in p.actions),
            )
            for p in plans
        ],
    )


def risk_factor_table(plans: list[Plan]) -> str:
    return table(
        ["rule", "resource", "exposure", "fan_in", "criticality", "change_class", "breadth", "total"],
        [
            (
                p.finding.rule_id,
                p.resource_id,
                p.risk_factors.get("exposure", 0),
                p.risk_factors.get("fan_in", 0),
                p.risk_factors.get("criticality", 0),
                p.risk_factors.get("change_class", 0),
                p.risk_factors.get("breadth", 0),
                f"**{p.risk:.3f}**",
            )
            for p in plans
        ],
    )


def report_summary(report: RemediationReport) -> str:
    by = report.by_autonomy()
    return table(
        ["metric", "value"],
        [
            ("mode", report.mode),
            ("findings without an automated fix (advisory)", len(report.advisory)),
            ("plannable", report.planned),
            ("applied", report.applied),
            ("verified after re-scan", report.verified),
            ("withheld for a human", report.gated),
            ("auto / approve / manual", f"{by['auto']} / {by['approve']} / {by['manual']}"),
        ],
    )
