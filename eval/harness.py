#!/usr/bin/env python3
"""Evaluation harness for CloudGuard.

Three experiments, all run on the labelled scenario corpus in ``scenarios/``:

  E1  Detection quality - context-aware vs. attribute-only baseline
      (precision / recall / F1 against hand-annotated ground truth)

  E2  Remediation safety - three arms over the same findings
      A0  "naive"      apply every plan immediately (what the literature implies)
      A1  "gated-v1"   risk-gated autonomy, weighted score only
      A2  "gated-v2"   A1 + hard floor: no unattended permission revocation in prod

  E3  Risk-score validity - AUROC of the risk score against the hidden
      ground-truth impact labels, plus a threshold sweep.

Run:  python3 eval/harness.py
Writes: docs/generated/results.json, docs/generated/RESULTS.md
"""

from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cloudguard import Engine, Remediator, RiskModel  # noqa: E402
from cloudguard.scenario import Scenario, load_all  # noqa: E402

RULES = ROOT / "rules" / "policy.yaml"
SCENARIOS = ROOT / "scenarios"
OUT_DIR = ROOT / "docs" / "generated"


# --------------------------------------------------------------------- metrics
def prf(tp: int, fp: int, fn: int) -> dict[str, Any]:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return {
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
    }


def auroc(pos: list[float], neg: list[float]) -> float | None:
    """Rank-based AUROC (Mann-Whitney U), ties counted as 0.5."""
    if not pos or not neg:
        return None
    wins = 0.0
    for p in pos:
        for n in neg:
            if p > n:
                wins += 1
            elif p == n:
                wins += 0.5
    return round(wins / (len(pos) * len(neg)), 4)


# -------------------------------------------------------------- E1: detection
def experiment_detection(scenarios: list[Scenario]) -> dict[str, Any]:
    arms = {
        "context_aware": Engine.from_yaml(str(RULES)),
        "attribute_only_baseline": Engine.from_yaml(str(RULES), naive=True),
    }
    out: dict[str, Any] = {"per_arm": {}, "per_scenario": {}}
    for arm, engine in arms.items():
        tp = fp = fn = 0
        per_scenario = {}
        for sc in scenarios:
            found = {(f.rule_id, f.resource_id) for f in engine.scan(sc.graph)}
            s_tp = len(found & sc.expected)
            s_fp = len(found - sc.expected)
            s_fn = len(sc.expected - found)
            tp += s_tp
            fp += s_fp
            fn += s_fn
            per_scenario[sc.name] = prf(s_tp, s_fp, s_fn)
        out["per_arm"][arm] = prf(tp, fp, fn)
        out["per_scenario"][arm] = per_scenario
    out["lint"] = arms["context_aware"].lint()
    return out


# ------------------------------------------------------------ E2: remediation
def run_arm(
    scenarios: list[Scenario],
    engine: Engine,
    risk_model: RiskModel,
    mode: str,
) -> dict[str, Any]:
    rows: list[dict[str, Any]] = []
    advisory = 0
    for sc in scenarios:
        graph = sc.graph.copy()
        findings = engine.scan(graph)
        rem = Remediator(graph, engine, risk_model=risk_model, mode=mode, dry_run=False)
        report = rem.run(findings)
        advisory += len(report.advisory)
        for rec in report.records:
            impact = sc.impact_of(rec.plan.resource_id, rec.changed_paths)
            rows.append(
                {
                    "scenario": sc.name,
                    "rule_id": rec.plan.finding.rule_id,
                    "resource_id": rec.plan.resource_id,
                    "severity": rec.plan.finding.severity,
                    "risk": rec.plan.risk,
                    "autonomy": rec.plan.autonomy,
                    "change_class": rec.plan.change_class,
                    "applied": rec.applied,
                    "verified": bool(rec.verified),
                    "gated": rec.gated,
                    "impact": impact is not None,
                    "impact_reason": impact,
                }
            )

    plannable = len(rows)
    applied = [r for r in rows if r["applied"]]
    gated = [r for r in rows if r["gated"]]
    summary = {
        "mode": mode,
        "plannable": plannable,
        "advisory": advisory,
        "applied": len(applied),
        "verified": sum(1 for r in applied if r["verified"]),
        "gated": len(gated),
        "coverage": round(len(applied) / plannable, 4) if plannable else 0.0,
        "unsafe_autofix": sum(1 for r in applied if r["impact"]),
        "unsafe_blocked": sum(1 for r in gated if r["impact"]),
        "impact_prone_total": sum(1 for r in rows if r["impact"]),
        "verification_rate": round(
            sum(1 for r in applied if r["verified"]) / len(applied), 4
        )
        if applied
        else 0.0,
        "by_autonomy": {
            k: sum(1 for r in rows if r["autonomy"] == k) for k in ("auto", "approve", "manual")
        },
    }
    return {"summary": summary, "records": rows}


def experiment_remediation(scenarios: list[Scenario], engine: Engine) -> dict[str, Any]:
    v1 = RiskModel(prod_permission_floor=False)
    v2 = RiskModel(prod_permission_floor=True)
    arms = {
        "A0_naive_ungated": run_arm(scenarios, engine, v1, mode="naive"),
        "A1_risk_gated_v1": run_arm(scenarios, engine, v1, mode="gated"),
        "A2_risk_gated_v2": run_arm(scenarios, engine, v2, mode="gated"),
    }
    return arms


# --------------------------------------------------------------- E3: risk AUC
def experiment_risk(scenarios: list[Scenario], engine: Engine) -> dict[str, Any]:
    model = RiskModel()
    pos: list[float] = []
    neg: list[float] = []
    rows = []
    for sc in scenarios:
        graph = sc.graph.copy()
        findings = engine.scan(graph)
        for plan in Remediator(graph, engine, risk_model=model).plan_all(findings):
            impact = sc.impact_of(plan.resource_id, [a.path for a in plan.actions])
            (pos if impact else neg).append(plan.risk)
            rows.append(
                {
                    "scenario": sc.name,
                    "rule_id": plan.finding.rule_id,
                    "resource_id": plan.resource_id,
                    "risk": plan.risk,
                    "autonomy": plan.autonomy,
                    "impact_prone": impact is not None,
                    "factors": plan.risk_factors,
                }
            )

    sweep = []
    for step in range(0, 21):
        threshold = round(step * 0.05, 2)
        row: dict[str, Any] = {"auto_below": threshold}
        for name, floor in (("v1", False), ("v2", True)):
            arm = replace(model, auto_below=threshold, prod_permission_floor=floor)
            result = run_arm(scenarios, engine, arm, mode="gated")
            row[f"applied_{name}"] = result["summary"]["applied"]
            row[f"coverage_{name}"] = result["summary"]["coverage"]
            row[f"unsafe_{name}"] = result["summary"]["unsafe_autofix"]
        sweep.append(row)

    # Operating points: a-priori threshold vs. the threshold that a labelled
    # tuning sweep would select (the latter is reported to expose overfitting).
    benign_max = max(neg) if neg else 0.0
    tuned = round(benign_max + 0.001, 3)
    operating_points = {}
    for name, floor in (("v1", False), ("v2", True)):
        for label, threshold in (("a_priori_0.45", 0.45), ("label_tuned", tuned)):
            arm = replace(model, auto_below=threshold, prod_permission_floor=floor)
            s = run_arm(scenarios, engine, arm, mode="gated")["summary"]
            operating_points[f"{name}_{label}"] = {
                "auto_below": threshold,
                "applied": s["applied"],
                "coverage": s["coverage"],
                "unsafe_autofix": s["unsafe_autofix"],
            }

    return {
        "auroc": auroc(pos, neg),
        "tuned_threshold": tuned,
        "operating_points": operating_points,
        "impact_prone_scores": sorted(round(p, 4) for p in pos),
        "benign_scores_max": round(max(neg), 4) if neg else None,
        "benign_scores_min": round(min(neg), 4) if neg else None,
        "n_impact_prone": len(pos),
        "n_benign": len(neg),
        "rows": sorted(rows, key=lambda r: -r["risk"]),
        "threshold_sweep": sweep,
    }


# ------------------------------------------------------------------- reporting
def md_table(headers: list[str], rows: Iterable[Iterable[Any]]) -> str:
    lines = ["| " + " | ".join(headers) + " |", "|" + "|".join(["---"] * len(headers)) + "|"]
    for row in rows:
        lines.append("| " + " | ".join(str(c) for c in row) + " |")
    return "\n".join(lines)


def render(results: dict[str, Any]) -> str:
    det = results["detection"]["per_arm"]
    rem = results["remediation"]
    risk = results["risk"]
    out: list[str] = []

    out.append("# CloudGuard - generated results\n")
    out.append(
        "> Auto-generated by `eval/harness.py`. Do not edit by hand: every number "
        "below is recomputed from the scenario corpus and the rule pack.\n"
    )
    out.append(
        md_table(
            ["scenario", "resources", "expected findings", "impact-prone resources"],
            [
                [
                    s["name"],
                    s["resources"],
                    s["expected_findings"],
                    s["impact_prone_resources"],
                ]
                for s in results["scenarios"]
            ],
        )
    )

    out.append("\n## E1 - Detection quality\n")
    out.append(
        md_table(
            ["arm", "TP", "FP", "FN", "precision", "recall", "F1"],
            [
                [arm, m["tp"], m["fp"], m["fn"], m["precision"], m["recall"], m["f1"]]
                for arm, m in det.items()
            ],
        )
    )

    out.append("\n## E2 - Remediation safety\n")
    out.append(
        md_table(
            ["arm", "plannable", "applied", "verified", "gated", "coverage", "unsafe autofix", "unsafe blocked"],
            [
                [
                    name,
                    a["summary"]["plannable"],
                    a["summary"]["applied"],
                    a["summary"]["verified"],
                    a["summary"]["gated"],
                    f"{a['summary']['coverage']*100:.1f}%",
                    a["summary"]["unsafe_autofix"],
                    a["summary"]["unsafe_blocked"],
                ]
                for name, a in rem.items()
            ],
        )
    )

    out.append("\n## E3 - Risk score validity\n")
    out.append(
        f"- AUROC of risk score vs. hidden impact label: **{risk['auroc']}**\n"
        f"- impact-prone changes: n={risk['n_impact_prone']}, scores {risk['impact_prone_scores']}\n"
        f"- benign changes: n={risk['n_benign']}, range "
        f"[{risk['benign_scores_min']}, {risk['benign_scores_max']}]\n"
    )
    out.append("\nOperating points (coverage vs. safety):\n")
    out.append(
        md_table(
            ["arm", "auto_below", "applied", "coverage", "unsafe autofix"],
            [
                [k, v["auto_below"], v["applied"], f"{v['coverage']*100:.1f}%", v["unsafe_autofix"]]
                for k, v in risk["operating_points"].items()
            ],
        )
    )
    out.append("\nThreshold sweep (auto-apply below t):\n")
    out.append(
        md_table(
            ["auto_below", "applied v1", "cov v1", "unsafe v1", "applied v2", "cov v2", "unsafe v2"],
            [
                [
                    s["auto_below"],
                    s["applied_v1"],
                    f"{s['coverage_v1']*100:.1f}%",
                    s["unsafe_v1"],
                    s["applied_v2"],
                    f"{s['coverage_v2']*100:.1f}%",
                    s["unsafe_v2"],
                ]
                for s in risk["threshold_sweep"]
            ],
        )
    )

    out.append("\n## Impact-prone changes and how they were handled (A1)\n")
    rows = [r for r in rem["A1_risk_gated_v1"]["records"] if r["impact"]]
    out.append(
        md_table(
            ["scenario", "rule", "resource", "risk", "autonomy", "handled"],
            [
                [
                    r["scenario"],
                    r["rule_id"],
                    r["resource_id"],
                    r["risk"],
                    r["autonomy"],
                    "BLOCKED (gated)" if r["gated"] else "APPLIED UNATTENDED",
                ]
                for r in rows
            ],
        )
    )
    return "\n".join(out) + "\n"


def main() -> int:
    scenarios = load_all(SCENARIOS)
    engine = Engine.from_yaml(str(RULES))

    lint = engine.lint()
    if lint:
        print("Rule lint warnings:", file=sys.stderr)
        for w in lint:
            print("  -", w, file=sys.stderr)

    results = {
        "scenarios": [sc.summary() for sc in scenarios],
        "detection": experiment_detection(scenarios),
        "remediation": experiment_remediation(scenarios, engine),
        "risk": experiment_risk(scenarios, engine),
        "rules": len(engine.rules),
        "advisory_rules": sum(1 for r in engine.rules if not r.remediation),
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    rendered = render(results)
    (OUT_DIR / "RESULTS.md").write_text(rendered, encoding="utf-8")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
