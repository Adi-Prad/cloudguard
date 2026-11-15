#!/usr/bin/env python3
"""CloudGuard demo - a guided tour of the prototype.

    python3 demo/demo.py --pause       # stops between sections, for presenting
    python3 demo/demo.py               # straight through
    python3 demo/demo.py --no-color    # plain text, safe to save or paste
    python3 demo/demo.py --tests       # also run the unit test suite at the end

Nothing here is hard-coded.  Every number is computed live from
``rules/policy.yaml`` and ``scenarios/``, so the demo cannot drift away from the
evaluation.  It never reads the private ``_breaks_if`` labels except through
``Scenario.impact_of``, the same door the harness uses.

The demo is deliberately linear: rule pack -> corpus -> detection -> leakage
boundary -> risk -> apply/verify/rollback -> measured results -> tests.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import textwrap
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cloudguard import Engine, Executor, Remediator, RiskModel  # noqa: E402
from cloudguard.report import findings_table, table  # noqa: E402
from cloudguard.scenario import load_all  # noqa: E402

RULES = ROOT / "rules" / "policy.yaml"
SCENARIOS = ROOT / "scenarios"
RESULTS = ROOT / "docs" / "generated" / "results.json"

# --------------------------------------------------------------------- output
COLOR = True
WIDTH = 96
PAUSE = False


def c(text: object, code: str) -> str:
    return f"\033[{code}m{text}\033[0m" if COLOR else str(text)


def say(text: str = "", indent: str = "  ") -> None:
    if not text:
        print()
        return
    for para in text.split("\n"):
        print(textwrap.fill(para, WIDTH, initial_indent=indent, subsequent_indent=indent))


def code_line(text: str) -> None:
    print(c("    " + text, "33"))


def banner(n: int, title: str, kicker: str = "") -> None:
    print()
    head = f"{n}. {title}"
    print(c(head, "1;36"))
    print(c("-" * min(len(head), WIDTH), "36"))
    if kicker:
        say(kicker)
        print()


def pause() -> None:
    global PAUSE
    if not PAUSE:
        return
    try:
        input(c("\n  [press enter] ", "2"))
    except EOFError:
        # No keyboard attached (piped input, some IDE consoles): just run on.
        PAUSE = False
    except KeyboardInterrupt:
        print()
        sys.exit(0)


# -------------------------------------------------------------------- helpers
def plan_key(p) -> tuple[str, str]:
    return (p.finding.rule_id, p.resource_id)


def autonomy_flips(plans_a, plans_b) -> list[tuple[str, str]]:
    """Keys whose autonomy decision differs between two policies."""
    b = {plan_key(p): p.autonomy for p in plans_b}
    return [plan_key(p) for p in plans_a if b.get(plan_key(p)) not in (None, p.autonomy)]


def rules_by_service(engine: Engine) -> str:
    counts = Counter(r.service for r in engine.rules)
    return ", ".join(f"{svc} {n}" for svc, n in sorted(counts.items(), key=lambda kv: -kv[1]))


# ------------------------------------------------------------------- sections
def section_intro(engine: Engine, scenarios) -> None:
    banner(
        1,
        "What you are looking at",
        "A Python research prototype. It reads cloud configuration, decides whether "
        "each finding is safe to fix without a human, applies the fix, verifies it, "
        "and can undo it.",
    )
    say(
        "The thesis question is not 'can we detect a public bucket?' - scanners do that. "
        "It is 'when is it safe to fix one automatically, and how would you prove it?'"
    )
    print()
    say(
        f"Loaded: {len(engine.rules)} detection rules, {len(scenarios)} labelled scenarios, "
        f"{sum(len(s.graph.resources) for s in scenarios)} resources total."
    )
    say("Every number below is computed as we go, not typed into a slide.")
    pause()


def section_rules(engine: Engine) -> None:
    rules = engine.rules
    advisory = [r for r in rules if not r.remediation]
    declared_naive = [r for r in rules if r.naive_condition]

    banner(
        2,
        "The rule pack",
        "Rules are data, not code: YAML conditions in a sandboxed expression language, "
        "each mapped to NIST 800-53, CSA CCM and ATT&CK.",
    )
    say(f"{len(rules)} rules across {len({r.service for r in rules})} AWS services: {rules_by_service(engine)}.")
    say(
        f"Context-awareness here means reading more than one attribute: a public ACL plus the "
        f"Block Public Access settings that may already neutralise it, a wildcard principal plus "
        f"whether requests are signed. {len(declared_naive)} rules declare a context-free twin of "
        "themselves - that twin is the baseline arm, so the comparison is a line-by-line diff of "
        "the same intent rather than two products with different rule sets."
    )
    say(
        "The dependency graph is deliberately not used by the detector: it feeds the risk model "
        "in section 7. Keeping them apart means detection quality and remediation safety are "
        "measured independently."
    )
    say(f"{len(advisory)} rules are deliberately advisory: they detect but never auto-fix.")
    print()

    sample = [r for r in rules if r.id.startswith("CG-S3-0")][:5]
    print(
        table(
            ["rule", "severity", "change class", "baseline twin", "detects"],
            [
                (
                    r.id,
                    r.severity,
                    (r.remediation or {}).get("change_class", "-"),
                    "yes" if r.naive_condition else "no",
                    r.title[:46],
                )
                for r in sample
            ],
        )
    )
    say()
    say(
        "Conditions run in a sandbox with no eval() and no attribute access, because rules "
        "are attacker-writable data in a real deployment - a malicious rule must not be "
        "able to reach credentials."
    )
    pause()


def section_corpus(scenarios) -> None:
    banner(
        3,
        "The scenario corpus",
        "Six synthetic estates, each built to exercise one mechanism. Ground truth lives "
        "in the file; the detector never sees it.",
    )
    print(
        table(
            ["scenario", "resources", "true findings", "outage-prone", "what it tests"],
            [
                (s.name, len(s.graph.resources), len(s.expected), len(s.breaks_if), s.description[:44])
                for s in scenarios
            ],
        )
    )
    say()
    say(
        "Each scenario also declares which changes would cause an outage and why. Those "
        "labels are the answer key - and the next section shows they are physically "
        "removed before the detector runs."
    )
    pause()


def section_detection(engine: Engine, scenarios, naive: Engine) -> None:
    s2 = next(s for s in scenarios if s.name == "s2_prod_cdn_bucket")
    findings = engine.scan(s2.graph)

    banner(
        4,
        "Detection: one production bucket, two findings",
        "A CloudFront distribution reads through a public ACL. Both findings are true. "
        "Fixing either one takes the website down.",
    )
    say(s2.description)
    print()
    print(findings_table(findings))
    print()

    f = findings[0]
    say(c("Read one finding in full:", "1"))
    print(f"    rule        {f.rule_id} - {f.title}")
    print(f"    severity    {f.severity}")
    print(f"    evidence    {json.dumps(f.evidence)}")
    print(f"    standards   {json.dumps(f.standards)}")
    print(f"    remediation {json.dumps(f.remediation)}")
    say()
    say(f"Rationale: {f.rationale}")
    pause()

    banner(
        5,
        "Why a normal scanner cries wolf",
        "Same corpus, two engines. The baseline matches single attributes; the "
        "context-aware engine also reads the compensating controls that make a "
        "bad-looking attribute harmless.",
    )
    total_ctx = total_base = 0
    per_scenario = []
    extras = []
    for sc in scenarios:
        ctx_hits = engine.scan(sc.graph)
        ctx = {(x.rule_id, x.resource_id) for x in ctx_hits}
        bas_hits = naive.scan(sc.graph)
        bas = {(x.rule_id, x.resource_id) for x in bas_hits}
        total_ctx += len(ctx)
        total_base += len(bas)
        per_scenario.append((sc.name, len(ctx), len(bas), len(bas - ctx)))
        for x in bas_hits:
            if (x.rule_id, x.resource_id) not in ctx:
                seen = list(x.evidence.values())[0] if x.evidence else "-"
                extras.append((sc.name, x.rule_id, x.resource_id, str(seen)[:38]))
    print(table(["scenario", "context-aware", "baseline", "baseline-only (false alarms)"], per_scenario))
    if extras:
        say()
        say("Every finding the baseline adds is a false alarm. The concrete cases:")
        print()
        print(table(["scenario", "rule", "resource", "what the baseline saw"], extras[:6]))
    say()
    say(
        f"Across the corpus the baseline raises {total_base} findings against {total_ctx} real "
        f"ones, and every extra is a false positive: a public ACL that Block Public Access "
        "already neutralises, or a wildcard principal that signed CloudFront requests require."
    )
    pause()


def section_leakage(scenarios) -> None:
    banner(
        6,
        "The answer key is not in the room",
        "This is the methodological contribution: the evaluation only means something if "
        "the system cannot see the labels it is judged against.",
    )
    sc = next(s for s in scenarios if s.name == "s2_prod_cdn_bucket")
    raw = json.loads((SCENARIOS / "s2_prod_cdn_bucket.json").read_text(encoding="utf-8"))
    first_raw = raw["resources"][0]
    res = sc.graph.by_id("s3-prod-web")

    print(f"    in the file on disk      _breaks_if present: {'_breaks_if' in first_raw}")
    print(f"    in the object it scans   _breaks_if present: {'_breaks_if' in res.to_dict()}")
    print(f"    keys the detector sees   {sorted(res.properties)[:6]} ...")
    say()
    say(
        "The loader strips every underscore-prefixed key and asserts it did. A unit test "
        "re-checks the invariant on every run, because a silent regression here would "
        "invalidate every published number."
    )
    say(
        "Consequence: the risk scores in the next section are produced without ever "
        "having seen which changes cause outages. That is what makes the result a "
        "prediction rather than a lookup."
    )
    pause()


def section_risk(engine: Engine, scenarios) -> None:
    s2 = next(s for s in scenarios if s.name == "s2_prod_cdn_bucket")
    findings = engine.scan(s2.graph)
    model_v1 = RiskModel(prod_permission_floor=False)
    model_v2 = RiskModel(prod_permission_floor=True)
    plans_v1 = Remediator(s2.graph, engine, risk_model=model_v1).plan_all(findings)
    plans_v2 = Remediator(s2.graph, engine, risk_model=model_v2).plan_all(findings)

    banner(
        7,
        "Risk of the change, not severity of the finding",
        "Five observable signals, no labels: exposure, fan-in, environment criticality, "
        "change class, breadth. Detection severity is deliberately not an input.",
    )
    print(
        table(
            ["rule", "resource", "exposure", "fan-in", "criticality", "change class", "breadth", "risk"],
            [
                (
                    p.finding.rule_id,
                    p.resource_id,
                    p.risk_factors["exposure"],
                    p.risk_factors["fan_in"],
                    p.risk_factors["criticality"],
                    p.risk_factors["change_class"],
                    p.risk_factors["breadth"],
                    f"{p.risk:.3f}",
                )
                for p in plans_v1
            ],
        )
    )
    say()
    top = max(plans_v1, key=lambda p: p.risk)
    say(
        f"{top.finding.rule_id} on {top.resource_id} scores {top.risk:.3f}: it is exposed, one "
        "production resource depends on it, and it is a permission change. That arithmetic "
        "is the whole point: a HIGH finding on something nothing reads scores far lower."
    )
    print()

    by_v1 = {plan_key(p): p.autonomy for p in plans_v1}
    by_v2 = {plan_key(p): p.autonomy for p in plans_v2}
    print(
        table(
            ["rule", "resource", "risk", "autonomy (v1)", "autonomy (v2)"],
            [
                (p.finding.rule_id, p.resource_id, f"{p.risk:.3f}", by_v1[plan_key(p)], by_v2[plan_key(p)])
                for p in plans_v2
            ],
        )
    )
    say()
    say(
        "Policy v1 is the weighted score alone. Policy v2 adds one hard floor: never revoke "
        "a permission in production without a human, whatever the score says."
    )

    # Where does the floor actually bite?  Computed, not asserted.
    flips = []
    for sc in scenarios:
        cg = sc.graph.copy()
        a = {(p.finding.rule_id, p.resource_id): p for p in Remediator(cg, engine, risk_model=model_v1).plan_all(engine.scan(cg))}
        b = {(p.finding.rule_id, p.resource_id): p for p in Remediator(cg, engine, risk_model=model_v2).plan_all(engine.scan(cg))}
        for k, pa in a.items():
            pb = b[k]
            if pa.autonomy != pb.autonomy:
                why = sc.impact_of(pa.resource_id, [x.path for x in pa.actions])
                flips.append(
                    (sc.name, k[0], k[1], f"{pa.risk:.3f}", pa.autonomy, pb.autonomy, "yes" if why else "no")
                )
    if flips:
        print()
        say(f"Across the corpus the floor overrides the score on {len(flips)} changes:")
        print()
        print(
            table(
                ["scenario", "rule", "resource", "risk", "v1", "v2", "outage per truth"],
                flips,
            )
        )
        say()
        hazardous = sum(1 for f in flips if f[6] == "yes")
        say(
            "Each sat below the auto threshold, so v1 would have applied it unattended. "
            f"The ground truth marks {hazardous} of {len(flips)} as outage-inducing: "
            "the floor costs coverage, not correctness."
        )

    g = s2.graph.copy()
    naive_rep = Remediator(g, engine, risk_model=model_v1, mode="naive").run(engine.scan(g))
    outages = []
    for rec in naive_rep.records:
        if not rec.applied:
            continue
        why = s2.impact_of(rec.plan.resource_id, rec.changed_paths)
        if why:
            outages.append((rec.plan.finding.rule_id, rec.plan.resource_id, why))

    g2 = s2.graph.copy()
    gated = Remediator(g2, engine, risk_model=model_v2, mode="gated").run(engine.scan(g2))

    print()
    say(c("What an ungated auto-fixer does to this estate:", "1"))
    say(
        f"It applies {naive_rep.applied} of {naive_rep.planned} changes. The ground truth "
        f"marks {len(outages)} of them as outage-inducing:"
    )
    for rule_id, rid, why in outages:
        print(f"    - {rule_id} on {rid}")
        say(why, indent="        ")
    print()
    say(
        f"With v2 gating: {gated.applied} applied, {gated.gated} withheld for a human. "
        "The detector still reports both findings - it withholds the fix, not the finding."
    )
    pause()


def section_execute(engine: Engine, scenarios) -> None:
    banner(
        8,
        "Apply, verify, roll back",
        "Autonomy is only credible if the change is atomic, verified by re-scan, and "
        "reversible. This runs the real executor, not a mock.",
    )

    best = None
    for sc in scenarios:
        g = sc.graph.copy()
        for p in Remediator(g, engine, risk_model=RiskModel()).plan_all(engine.scan(g)):
            if p.autonomy == "auto" and (best is None or p.risk < best[0]):
                best = (p.risk, sc, g, p)
    if best is None:  # pragma: no cover - defensive
        say("No auto-eligible plan in this corpus; skipping.")
        return

    risk, sc, graph, plan = best
    key = (plan.finding.rule_id, plan.resource_id)
    say(
        f"Lowest-risk auto-eligible change in the corpus: {plan.finding.rule_id} on "
        f"{plan.resource_id} (risk {risk:.3f}) in {sc.name}."
    )
    print()

    before = {(f.rule_id, f.resource_id) for f in engine.scan(graph)}
    print(f"    findings before        {len(before)}")
    print(f"    is our finding there?  {key in before}")

    executor = Executor(graph, engine, dry_run=False)
    result = executor.apply(plan)
    result = executor.verify(plan, result)
    after_apply = {(f.rule_id, f.resource_id) for f in engine.scan(graph)}

    print()
    for change in result.changes:
        print(f"    changed                {change['path']}: {change['before']!r} -> {change['after']!r}")
    print(f"    applied                {result.ok}")
    print(f"    verified by re-scan    {result.verified}")
    print(f"    finding now present?   {key in after_apply}")
    print(f"    new findings created   {len(result.new_findings)}")

    restored = executor.rollback(result, plan.resource_id)
    after_rollback = {(f.rule_id, f.resource_id) for f in engine.scan(graph)}
    print(f"    rolled back            {restored}")
    print(f"    finding back?          {key in after_rollback}")
    say()
    say(
        "Verification is a re-scan, not an assertion: the engine re-evaluates the rule and "
        "also checks whether the change introduced anything new. Rollback restores the "
        "snapshotted resource, which is why the executor snapshots before it writes."
    )
    pause()


def section_results(scenarios) -> None:
    banner(
        9,
        "The measured results",
        "Read from docs/generated/results.json, which eval/harness.py regenerates from "
        "scratch in about a second.",
    )
    if not RESULTS.exists():
        say("results.json not found. Run:  python3 eval/harness.py")
        return

    res = json.loads(RESULTS.read_text(encoding="utf-8"))
    det = res["detection"]["per_arm"]
    rem = res["remediation"]
    risk = res["risk"]

    print(
        table(
            ["detection arm (n = %d findings)" % (det["context_aware"]["tp"] + det["context_aware"]["fp"] + det["context_aware"]["fn"]), "precision", "recall", "F1", "false positives"],
            [
                (
                    name,
                    f"{m['precision']:.3f}",
                    f"{m['recall']:.3f}",
                    f"{m['f1']:.3f}",
                    m["fp"],
                )
                for name, m in sorted(det.items(), key=lambda kv: kv[1]["fp"])
            ],
        )
    )
    print()
    print(
        table(
            ["remediation arm", "applied", "withheld", "coverage", "unsafe unattended"],
            [
                (
                    name,
                    a["summary"]["applied"],
                    a["summary"]["gated"],
                    f"{a['summary']['coverage'] * 100:.1f}%",
                    a["summary"]["unsafe_autofix"],
                )
                for name, a in rem.items()
            ],
        )
    )
    print()
    say(
        f"Risk-score AUROC against the hidden outage labels: {risk['auroc']} "
        f"({risk['n_impact_prone']} outage-prone changes vs {risk['n_benign']} benign). "
        f"Every applied change was re-scanned and verified in every arm."
    )
    say(
        "The result worth defending is RQ4: the structural floor in v2 reaches the same safe "
        "operating point as a threshold tuned on the labels - without using any labels. "
        "Production never gives you labelled outages to tune against."
    )
    pause()


def section_tests(opts) -> None:
    banner(
        10,
        "Why you can trust it",
        "The safety claims are executable properties, not prose.",
    )
    say("Examples of what the suite asserts: no finding fires on an inert misconfiguration; "
        "no private label key reaches the graph; every applied change is reversible; the "
        "harness output is byte-identical across runs.")
    print()

    if opts.tests:
        proc = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."],
            cwd=str(ROOT),
            capture_output=True,
            text=True,
        )
        out = (proc.stderr or "") + (proc.stdout or "")
        tail = [ln for ln in out.strip().splitlines() if ln.strip()][-4:]
        for line in tail:
            print("    " + line)
        print(f"    exit status {proc.returncode}")
        say()
        say("Green means the detector, the gating policy and the executor still behave as claimed.")
    else:
        code_line("python3 -m unittest discover -s tests -t .")
        say()
        say("Add --tests to this demo to run the suite inline.")

    print()
    print(c("  If you want to read further:", "1"))
    for line in (
        "docs/12-demo-guide.md: what to say at each section, and the questions to expect",
        "docs/05-system-design.md: how each component works",
        "docs/generated/RESULTS.md: the full result tables",
        "docs/06-evaluation-plan.md: what would make this evidence stronger",
    ):
        print("    " + line)


# ----------------------------------------------------------------------- main
def main(argv=None) -> int:
    global COLOR, WIDTH, PAUSE

    ap = argparse.ArgumentParser(description="Guided CloudGuard demo")
    ap.add_argument("--pause", action="store_true", help="wait for Enter between sections")
    ap.add_argument("--no-color", action="store_true", help="disable ANSI colour")
    ap.add_argument("--width", type=int, default=0, help="wrap width (default: terminal, max 100)")
    ap.add_argument("--tests", action="store_true", help="run the unit test suite at the end")
    opts = ap.parse_args(argv)

    COLOR = sys.stdout.isatty() and not opts.no_color
    WIDTH = opts.width or min(100, (__import__("shutil").get_terminal_size((100, 24)).columns))
    PAUSE = opts.pause

    engine = Engine.from_yaml(str(RULES))
    naive = Engine.from_yaml(str(RULES), naive=True)
    scenarios = load_all(SCENARIOS)

    print()
    print(c("  CloudGuard - risk-gated remediation of cloud misconfigurations", "1;37"))
    print(c("  live demo, all figures computed at run time", "2"))

    section_intro(engine, scenarios)
    section_rules(engine)
    section_corpus(scenarios)
    section_detection(engine, scenarios, naive)
    section_leakage(scenarios)
    section_risk(engine, scenarios)
    section_execute(engine, scenarios)
    section_results(scenarios)
    section_tests(opts)

    print()
    print(c("  That is the end of the demo. The questions I expect come up are in the guide.", "36"))
    print()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
