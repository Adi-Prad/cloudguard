"""Command line interface.

    python -m cloudguard.cli rules
    python -m cloudguard.cli scenarios
    python -m cloudguard.cli scan s2_prod_cdn_bucket
    python -m cloudguard.cli remediate s2_prod_cdn_bucket --policy v2

The CLI is deliberately label-blind: it never reads a scenario's ground-truth
impact labels.  Labels are consumed only by ``eval/harness.py``, so you cannot
accidentally "verify" the system using the answer key.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .engine import Engine
from .remediation import Remediator, RiskModel
from .report import findings_table, plans_table, report_summary, risk_factor_table, table
from .scenario import ScenarioError, load, load_all

REPO = Path(__file__).resolve().parents[2]
DEFAULT_RULES = REPO / "rules" / "policy.yaml"
DEFAULT_SCENARIOS = REPO / "scenarios"


def _engine(args) -> Engine:
    return Engine.from_yaml(str(args.rules))


def _scenario(args):
    return load(args.scenario)


def cmd_rules(args) -> int:
    engine = _engine(args)
    rows = [
        (
            r.id,
            r.severity,
            r.service,
            "yes" if r.remediation else "advisory",
            (r.remediation or {}).get("change_class", "-"),
            r.condition.strip()[:64],
        )
        for r in engine.rules
    ]
    print(table(["rule", "severity", "service", "automatable", "change class", "condition"], rows))
    print(
        f"\n{len(engine.rules)} rules, "
        f"{sum(1 for r in engine.rules if not r.remediation)} deliberately advisory."
    )
    return 0


def cmd_scenarios(args) -> int:
    scenarios = load_all(DEFAULT_SCENARIOS)
    print(
        table(
            ["scenario", "resources", "expected findings", "impact-prone resources", "description"],
            [
                (s.name, len(s.graph.resources), len(s.expected), len(s.breaks_if), s.description[:70])
                for s in scenarios
            ],
        )
    )
    return 0


def cmd_scan(args) -> int:
    scenario = _scenario(args)
    findings = _engine(args).scan(scenario.graph)
    print(f"# {scenario.name}\n\n{scenario.description}\n")
    print(findings_table(findings))
    print(f"\n{len(findings)} findings across {len(scenario.graph.resources)} resources.")
    return 0


def cmd_remediate(args) -> int:
    scenario = _scenario(args)
    engine = _engine(args)
    model = RiskModel(prod_permission_floor=args.policy == "v2")
    graph = scenario.graph.copy()

    if args.dry_run:
        reports = Remediator(graph, engine, risk_model=model, mode=args.mode).plan_all(
            engine.scan(graph)
        )
        print(f"# {scenario.name} - dry run (plans only)\n")
        print(plans_table(reports))
        print("\n## Risk decomposition\n")
        print(risk_factor_table(reports))
        return 0

    report = Remediator(graph, engine, risk_model=model, mode=args.mode, dry_run=False).run(
        engine.scan(graph)
    )
    print(f"# {scenario.name} - mode={args.mode}, policy={args.policy}\n")
    print(report_summary(report))
    if report.records:
        print("\n## Plans, highest operational risk first\n")
        print(plans_table([r.plan for r in report.records]))
    if report.advisory:
        print("\n## Advisory findings (no automated fix by design)\n")
        print(findings_table(report.advisory))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="cloudguard", description=__doc__.splitlines()[0])
    p.add_argument("--rules", type=Path, default=DEFAULT_RULES, help="policy pack path")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("rules", help="list the rule pack").set_defaults(func=cmd_rules)

    sub.add_parser("scenarios", help="list the scenario corpus").set_defaults(func=cmd_scenarios)

    for name, func, help_text in (
        ("scan", cmd_scan, "detect misconfigurations in a scenario"),
        ("remediate", cmd_remediate, "plan/apply remediation for a scenario"),
    ):
        sp = sub.add_parser(name, help=help_text)
        sp.add_argument("scenario", type=Path, help="path to a scenario JSON file")
        sp.set_defaults(func=func)
        if name == "remediate":
            sp.add_argument("--mode", choices=["gated", "naive"], default="gated")
            sp.add_argument("--policy", choices=["v1", "v2"], default="v2")
            sp.add_argument("--dry-run", action="store_true", help="show plans without applying")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except ScenarioError as exc:
        print(f"scenario error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
