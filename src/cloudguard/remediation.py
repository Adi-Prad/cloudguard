"""Remediation layer: actions, operational-risk scoring, autonomy gates,
execution, verification and rollback.

The central research claim of this component is that *detection severity is not
operational risk*.  A CRITICAL finding on a resource nothing depends on is safe
to fix automatically; a MEDIUM finding on a resource that three production
services read through is not.  We therefore score every proposed change with a
risk model that uses **only observable graph/configuration signals**, and gate
autonomy on that score.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Iterable

from .engine import Engine, Finding
from .model import CloudGraph, Resource, delete_path, get_path, set_path
from .policy import PolicyError, compile_expression, evaluate

AUTO = "auto"
APPROVE = "approve"
MANUAL = "manual"

SEVERITY_ORDER = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}

#: Classes of change, ordered by how hard they are to undo safely.
CHANGE_CLASSES = ("config", "permission", "destructive")


# --------------------------------------------------------------------- actions
#: Action paths are written document-relative (``properties.acl``,
#: ``tags.env``) because that is how rules and fixtures refer to fields.  They
#: must be resolved onto the correct sub-container of :class:`Resource` before
#: being applied - writing ``properties.acl`` straight into ``res.properties``
#: would silently create ``res.properties['properties']['acl']``.
def _resolve(res: Resource, path: str) -> tuple[dict, str]:
    if path == "properties":
        return {}, ""
    if path.startswith("properties."):
        return res.properties, path[len("properties.") :]
    if path == "tags":
        return {}, ""
    if path.startswith("tags."):
        return res.tags, path[len("tags.") :]
    raise ValueError(f"action path must be rooted at 'properties.' or 'tags.': {path!r}")


@dataclass
class Action:
    """A single atomic change to one resource."""

    kind: str  # set_attribute | delete_attribute | add_list_items | remove_list_items
    path: str
    value: Any = None
    where: str | None = None

    def validate(self) -> None:
        if not (self.path == "properties" or self.path.startswith(("properties.", "tags."))):
            raise ValueError(f"action path must be rooted at 'properties.' or 'tags.': {self.path!r}")
        if self.kind not in (
            "set_attribute",
            "delete_attribute",
            "add_list_items",
            "remove_list_items",
        ):
            raise ValueError(f"unknown action kind: {self.kind!r}")
        if self.kind == "remove_list_items" and not self.where:
            raise ValueError("remove_list_items requires a 'where' expression")
        if self.where:
            compile_expression(self.where)  # fail fast on bad syntax

    def apply(self, res: Resource) -> dict[str, Any]:
        if self.path in ("properties", "tags"):
            raise ValueError(f"refusing to replace the entire {self.path!r} mapping")
        container, sub = _resolve(res, self.path)
        before = get_path(container, sub)
        if self.kind == "set_attribute":
            set_path(container, sub, self.value)
        elif self.kind == "delete_attribute":
            delete_path(container, sub)
        elif self.kind == "add_list_items":
            current = list(before or [])
            additions = self.value if isinstance(self.value, list) else [self.value]
            for item in additions:
                if item not in current:
                    current.append(item)
            set_path(container, sub, current)
        elif self.kind == "remove_list_items":
            current = list(before or [])
            tree = compile_expression(self.where)  # type: ignore[arg-type]
            kept = [i for i in current if not evaluate(tree, {"item": i, "len": len})]
            set_path(container, sub, kept)
        else:  # pragma: no cover - guarded by validate()
            raise ValueError(self.kind)
        return {"path": self.path, "kind": self.kind, "before": before, "after": self.value}


# ------------------------------------------------------------------- risk model
@dataclass
class RiskModel:
    """Weighted sum of observable operational-risk factors.

    Weights are deliberately exposed as fields so the evaluation harness can
    sweep thresholds without touching code.
    """

    w_exposure: float = 0.25
    w_fan_in: float = 0.20
    w_criticality: float = 0.20
    w_change_class: float = 0.20
    w_breadth: float = 0.10
    fan_in_saturation: int = 3
    breadth_saturation: int = 3
    auto_below: float = 0.45
    approve_below: float = 0.68
    #: Ablation flag for the v2 policy: never revoke a permission grant in
    #: production without a human, regardless of the weighted score.
    prod_permission_floor: bool = False

    change_class_weights = {"config": 0.0, "permission": 0.60, "destructive": 1.0}

    def criticality(self, res: Resource) -> float:
        env = str(res.tags.get("env", "")).lower()
        data = str(res.tags.get("data_classification", "")).lower()
        band = 0.0
        if env in ("prod", "production"):
            band = 1.0
        elif env in ("staging", "stage", "preprod"):
            band = 0.5
        if data in ("pii", "confidential", "secret", "restricted"):
            band = max(band, 1.0)
        return band

    def score(
        self,
        graph: CloudGraph,
        res: Resource,
        actions: list[Action],
        change_class: str,
    ) -> tuple[float, dict[str, float]]:
        saturated_fan_in = min(graph.fan_in(res.id) / self.fan_in_saturation, 1.0)
        breadth = min(len(actions) / self.breadth_saturation, 1.0)
        factors = {
            "exposure": self.w_exposure if graph.is_exposed(res.id) else 0.0,
            "fan_in": self.w_fan_in * saturated_fan_in,
            "criticality": self.w_criticality * self.criticality(res),
            "change_class": self.w_change_class * self.change_class_weights[change_class],
            "breadth": self.w_breadth * breadth,
        }
        total = round(min(sum(factors.values()), 1.0), 4)
        return total, {k: round(v, 4) for k, v in factors.items()}

    def autonomy_for(self, risk: float, res: Resource | None = None, change_class: str = "config") -> str:
        decision = AUTO if risk < self.auto_below else APPROVE if risk < self.approve_below else MANUAL
        if (
            self.prod_permission_floor
            and res is not None
            and change_class == "permission"
            and self.criticality(res) >= 1.0
            and decision == AUTO
        ):
            return APPROVE
        return decision


# ------------------------------------------------------------------------ plan
@dataclass
class Plan:
    finding: Finding
    resource_id: str
    actions: list[Action]
    risk: float
    risk_factors: dict[str, float]
    autonomy: str
    change_class: str = "config"

    @property
    def key(self) -> tuple[str, str]:
        return self.finding.key

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.finding.rule_id,
            "resource_id": self.resource_id,
            "risk": self.risk,
            "risk_factors": self.risk_factors,
            "autonomy": self.autonomy,
            "change_class": self.change_class,
            "actions": [a.__dict__ for a in self.actions],
        }


def plan_from_finding(
    finding: Finding,
    graph: CloudGraph,
    risk_model: RiskModel,
) -> Plan | None:
    """Build a remediation plan, or ``None`` when the finding is advisory."""
    spec = finding.remediation
    if not spec:
        return None
    res = graph.by_id(finding.resource_id)
    if res is None:
        return None
    raw_actions = spec.get("actions") or []
    actions = [
        Action(
            kind=a["kind"],
            path=a["path"],
            value=a.get("value"),
            where=a.get("where"),
        )
        for a in raw_actions
    ]
    if not actions:
        return None
    for a in actions:
        a.validate()
    change_class = spec.get("change_class", "config")
    if change_class not in CHANGE_CLASSES:
        raise ValueError(f"{finding.rule_id}: unknown change_class {change_class!r}")
    risk, factors = risk_model.score(graph, res, actions, change_class)
    return Plan(
        finding=finding,
        resource_id=finding.resource_id,
        actions=actions,
        risk=risk,
        risk_factors=factors,
        autonomy=risk_model.autonomy_for(risk, res, change_class),
        change_class=change_class,
    )


# -------------------------------------------------------------------- executor
@dataclass
class ApplyResult:
    ok: bool
    plan_key: tuple[str, str]
    changes: list[dict[str, Any]] = field(default_factory=list)
    snapshot: dict[str, Any] | None = None
    error: str | None = None
    verified: bool | None = None
    new_findings: list[tuple[str, str]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "rule_id": self.plan_key[0],
            "resource_id": self.plan_key[1],
            "ok": self.ok,
            "verified": self.verified,
            "changes": self.changes,
            "error": self.error,
            "new_findings": self.new_findings,
        }


class Executor:
    """Applies plans atomically per resource, with rollback."""

    def __init__(self, graph: CloudGraph, engine: Engine, dry_run: bool = True) -> None:
        self.graph = graph
        self.engine = engine
        self.dry_run = dry_run

    def apply(self, plan: Plan) -> ApplyResult:
        res = self.graph.by_id(plan.resource_id)
        if res is None:
            return ApplyResult(False, plan.key, error="resource not found")
        snapshot = res.clone()
        try:
            changes = []
            for action in plan.actions:
                changes.append(action.apply(res))
            self.graph.rebuild()
        except (ValueError, PolicyError, KeyError) as exc:
            self.graph.resources[plan.resource_id] = snapshot  # atomic failure
            self.graph.rebuild()
            return ApplyResult(False, plan.key, error=str(exc), snapshot=snapshot)

        if self.dry_run:
            self.graph.resources[plan.resource_id] = snapshot
            self.graph.rebuild()
            return ApplyResult(True, plan.key, changes=changes, snapshot=snapshot,
                               error="dry-run: not persisted")
        return ApplyResult(True, plan.key, changes=changes, snapshot=snapshot)

    def verify(self, plan: Plan, result: ApplyResult) -> ApplyResult:
        """Re-evaluate the triggering rule; also detect newly introduced risk."""
        res = self.graph.by_id(plan.resource_id)
        if res is None:
            result.verified = False
            return result
        current = {(f.rule_id, f.resource_id) for f in self.engine.scan_resource(self.graph, res)}
        before = {(f.rule_id, f.resource_id) for f in self.engine.scan_resource(
            _graph_with(self.graph, result.snapshot), result.snapshot)} if result.snapshot else set()
        result.verified = plan.key not in current
        result.new_findings = sorted(current - before - {plan.key})
        return result

    def rollback(self, result: ApplyResult, resource_id: str) -> bool:
        if not result.snapshot:
            return False
        self.graph.resources[resource_id] = result.snapshot
        self.graph.rebuild()
        return True


def _graph_with(graph: CloudGraph, res: Resource | None) -> CloudGraph:
    tmp = graph.copy()
    if res is not None:
        tmp.resources[res.id] = res
        tmp.rebuild()
    return tmp


# ------------------------------------------------------------------ remediator
@dataclass
class RemediationRecord:
    plan: Plan
    applied: bool
    verified: bool | None
    gated: bool  # True when autonomy policy withheld automatic application
    change_class: str = "config"
    changed_paths: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            **self.plan.to_dict(),
            "applied": self.applied,
            "verified": self.verified,
            "gated": self.gated,
            "changed_paths": self.changed_paths,
        }


@dataclass
class RemediationReport:
    mode: str
    records: list[RemediationRecord] = field(default_factory=list)
    advisory: list[Finding] = field(default_factory=list)

    @property
    def planned(self) -> int:
        return len(self.records)

    @property
    def applied(self) -> int:
        return sum(1 for r in self.records if r.applied)

    @property
    def verified(self) -> int:
        return sum(1 for r in self.records if r.verified)

    @property
    def gated(self) -> int:
        return sum(1 for r in self.records if r.gated)

    def by_autonomy(self) -> dict[str, int]:
        out = {AUTO: 0, APPROVE: 0, MANUAL: 0}
        for r in self.records:
            out[r.plan.autonomy] = out.get(r.plan.autonomy, 0) + 1
        return out


class Remediator:
    """Orchestrates plan → gate → apply → verify for a batch of findings.

    ``mode="gated"``  respects the autonomy policy (the system under evaluation).
    ``mode="naive"``  applies every plan immediately (the baseline agent that the
                      literature implicitly assumes).
    """

    def __init__(
        self,
        graph: CloudGraph,
        engine: Engine,
        risk_model: RiskModel | None = None,
        mode: str = "gated",
        dry_run: bool = False,
        approval: Callable[[Plan], bool] | None = None,
    ) -> None:
        self.graph = graph
        self.engine = engine
        self.risk_model = risk_model or RiskModel()
        self.mode = mode
        self.executor = Executor(graph, engine, dry_run=dry_run)
        self.approval = approval

    def plan_all(self, findings: Iterable[Finding]) -> list[Plan]:
        plans = []
        for f in findings:
            p = plan_from_finding(f, self.graph, self.risk_model)
            if p is not None:
                plans.append(p)
        return plans

    def run(self, findings: Iterable[Finding]) -> RemediationReport:
        findings = list(findings)
        report = RemediationReport(mode=self.mode)
        report.advisory = [f for f in findings if not f.remediation]

        # Highest risk first so a later plan never invalidates a lower-risk fix.
        plans = sorted(self.plan_all(findings), key=lambda p: -p.risk)
        for plan in plans:
            should_apply = True
            gated = False
            if self.mode == "gated" and plan.autonomy != AUTO:
                gated = True
                should_apply = False
                if plan.autonomy == APPROVE and self.approval is not None:
                    should_apply = bool(self.approval(plan))
                    gated = not should_apply

            if not should_apply:
                report.records.append(
                    RemediationRecord(plan=plan, applied=False, verified=None,
                                      gated=gated, change_class=plan.change_class)
                )
                continue

            result = self.executor.apply(plan)
            if result.ok and not self.executor.dry_run:
                result = self.executor.verify(plan, result)
            report.records.append(
                RemediationRecord(
                    plan=plan,
                    applied=result.ok,
                    verified=result.verified,
                    gated=gated,
                    change_class=plan.change_class,
                    changed_paths=[c["path"] for c in result.changes],
                )
            )
        return report
