"""Detection layer: rule loading, evaluation and findings.

A rule is data (YAML) plus a condition written in the sandboxed expression
language from :mod:`cloudguard.policy`.  Rules may call graph helpers
(``fan_in``, ``dependents``, ``blast_radius``) which is what separates this from
a pure attribute-matching scanner: a rule can express "public *and* actually
consumed by something".
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Iterable

import yaml

from .model import CloudGraph, Resource, get_path
from .policy import PolicyError, compile_expression, evaluate

SEVERITY_ORDER = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}

#: Helpers that make a rule context-aware rather than a single-attribute check.
GRAPH_HELPERS = (
    "fan_in",
    "dependents",
    "blast_radius",
    "exposed(",
    "exposure_signals",
    "resources_of_type",
)


class RuleError(Exception):
    """Raised when a rule definition is malformed."""


@dataclass
class Rule:
    id: str
    title: str
    severity: str
    service: str
    applies_to: tuple[str, ...]
    condition: str
    rationale: str = ""
    standards: dict[str, Any] = field(default_factory=dict)
    remediation: dict[str, Any] | None = None
    evidence: tuple[str, ...] = ()
    naive_condition: str | None = None
    tree: Any = None  # compiled expression
    naive_tree: Any = None  # compiled baseline expression (context-free)

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Rule":
        for required in ("id", "title", "severity", "condition"):
            if required not in raw:
                raise RuleError(f"rule missing required field {required!r}: {raw!r}")
        severity = str(raw["severity"]).upper()
        if severity not in SEVERITY_ORDER:
            raise RuleError(f"rule {raw['id']}: unknown severity {severity!r}")
        applies_to = raw.get("applies_to") or ["*"]
        if isinstance(applies_to, str):
            applies_to = [applies_to]
        try:
            tree = compile_expression(raw["condition"])
        except PolicyError as exc:
            raise RuleError(f"rule {raw['id']}: {exc}") from exc
        naive_condition = raw.get("naive_condition")
        naive_tree = None
        if naive_condition:
            try:
                naive_tree = compile_expression(naive_condition)
            except PolicyError as exc:
                raise RuleError(f"rule {raw['id']} (naive_condition): {exc}") from exc
        return cls(
            id=raw["id"],
            title=raw["title"],
            severity=severity,
            service=raw.get("service", "generic"),
            applies_to=tuple(applies_to),
            condition=raw["condition"],
            rationale=raw.get("rationale", ""),
            standards=raw.get("standards") or {},
            remediation=raw.get("remediation"),
            evidence=tuple(raw.get("evidence") or ()),
            naive_condition=naive_condition,
            tree=tree,
            naive_tree=naive_tree,
        )

    @property
    def uses_graph_context(self) -> bool:
        """True when the condition reasons about anything beyond this resource."""
        return any(h in self.condition for h in GRAPH_HELPERS)


@dataclass(frozen=True)
class Finding:
    rule_id: str
    title: str
    severity: str
    resource_id: str
    resource_type: str
    service: str
    evidence: dict[str, Any]
    standards: dict[str, Any]
    rationale: str
    remediation: dict[str, Any] | None
    condition: str

    @property
    def key(self) -> tuple[str, str]:
        return (self.rule_id, self.resource_id)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "title": self.title,
            "severity": self.severity,
            "resource_id": self.resource_id,
            "resource_type": self.resource_type,
            "service": self.service,
            "evidence": self.evidence,
            "standards": self.standards,
            "remediation": self.remediation,
        }


class Engine:
    """Evaluates a rule set against a :class:`CloudGraph`."""

    def __init__(self, rules: Iterable[Rule], naive: bool = False) -> None:
        self.rules: list[Rule] = list(rules)
        self.naive = naive

    def lint(self) -> list[str]:
        """Warn about rules the baseline arm would silently inherit context from."""
        warnings = []
        for r in self.rules:
            if r.uses_graph_context and not r.naive_condition:
                warnings.append(
                    f"{r.id}: uses graph context but declares no naive_condition; "
                    "the baseline arm will inherit context-awareness"
                )
        return warnings

    # ------------------------------------------------------------------ load
    @classmethod
    def from_yaml(cls, path: str, naive: bool = False) -> "Engine":
        with open(path, "r", encoding="utf-8") as fh:
            raw = yaml.safe_load(fh)
        entries = raw.get("rules") if isinstance(raw, dict) else raw
        if not isinstance(entries, list):
            raise RuleError(f"{path}: expected a list of rules under 'rules'")
        rules = [Rule.from_dict(e) for e in entries]
        ids = [r.id for r in rules]
        dupes = {i for i in ids if ids.count(i) > 1}
        if dupes:
            raise RuleError(f"duplicate rule ids: {sorted(dupes)}")
        return cls(rules, naive=naive)

    def rules_for(self, resource_type: str) -> list[Rule]:
        return [r for r in self.rules if "*" in r.applies_to or resource_type in r.applies_to]

    # ------------------------------------------------------------------ scan
    def _context(self, graph: CloudGraph, res: Resource, doc: dict[str, Any]) -> dict[str, Any]:
        def _resources_of_type(rtype: str) -> list[dict]:
            return [r.to_dict() for r in graph.of_type(rtype)]

        return {
            "r": doc,
            "tags": res.tags,
            "dependents": lambda *a: sorted(graph.dependents(a[0] if a else res.id)),
            "fan_in": lambda *a: graph.fan_in(a[0] if a else res.id),
            "blast_radius": lambda *a: graph.blast_radius(a[0] if a else res.id),
            "exposed": lambda *a: graph.is_exposed(a[0] if a else res.id),
            "exposure_signals": lambda *a: graph.exposure_signals(a[0] if a else res.id),
            "resources_of_type": _resources_of_type,
        }

    def scan_resource(self, graph: CloudGraph, res: Resource) -> list[Finding]:
        doc = res.to_dict()
        ctx = self._context(graph, res, doc)
        findings: list[Finding] = []
        for rule in self.rules_for(res.type):
            tree = rule.naive_tree if (self.naive and rule.naive_tree is not None) else rule.tree
            try:
                hit = evaluate(tree, ctx)
            except PolicyError:
                raise
            except Exception as exc:  # a broken rule must not kill the scan
                raise RuleError(f"rule {rule.id} raised {type(exc).__name__}: {exc}") from exc
            if not hit:
                continue
            evidence = {p: get_path(doc, p) for p in rule.evidence}
            findings.append(
                Finding(
                    rule_id=rule.id,
                    title=rule.title,
                    severity=rule.severity,
                    resource_id=res.id,
                    resource_type=res.type,
                    service=rule.service,
                    evidence=evidence,
                    standards=rule.standards,
                    rationale=rule.rationale,
                    remediation=rule.remediation,
                    condition=rule.condition,
                )
            )
        return findings

    def scan(self, graph: CloudGraph) -> list[Finding]:
        findings: list[Finding] = []
        for res in graph.resources.values():
            findings.extend(self.scan_resource(graph, res))
        findings.sort(key=lambda f: (-SEVERITY_ORDER.get(f.severity, 0), f.rule_id, f.resource_id))
        return findings
