# CloudGuard

**Risk-Gated Automated Remediation of Cloud Misconfigurations**

A research prototype for a final-year project on the *safety* of automated cloud
remediation: not "can we detect a public S3 bucket?" but "when is it safe to fix
one without a human, and how would you prove it?".

---

## The argument in one paragraph

Detection is a solved-ish problem: rule packs, CSPM services and IaC scanners all
find public buckets and open security groups. Remediation is where it breaks.
The literature documents rules, catalogues and agentic workflows for fixing
findings, but contains no verified measurement of how often automated fixes cause
outages, whether they can be rolled back, or how autonomy should be gated. This
project makes three contributions: a **context-aware detector** that models
compensating controls, a **risk-scored remediation planner** that separates security severity from operational risk and gates
autonomy on that score, and a **reproducible evaluation method** that keeps
ground-truth impact labels structurally out of the system's sight.

## Measured results

Run `python3 eval/harness.py` to regenerate these. Full tables in
[docs/generated/RESULTS.md](docs/generated/RESULTS.md).

| | attribute-only baseline | context-aware |
|---|---|---|
| Detection precision (n=33) | 0.868 (5 FP) | **1.000 (0 FP)** |
| Detection recall | 1.000 | 1.000 |

| remediation arm | coverage | unsafe unattended fixes |
|---|---|---|
| A0 naive (fix everything now) | 100% | **10** |
| A1 risk-gated v1 | 66.7% | 2 |
| A2 risk-gated v2 (+ prod permission floor) | 58.3% | **0** |

Every applied change was re-scanned and verified in all three arms (24/24, 16/16,
14/14). Risk-score AUROC against the hidden impact labels is 1.0.

> These numbers come from a 6-scenario, 33-finding *synthetic* corpus built to
> exercise specific mechanisms. They demonstrate that the mechanism works; they
> are not a claim about real AWS accounts. See
> [docs/06-evaluation-plan.md](docs/06-evaluation-plan.md) for the external
> validity plan.

## Quickstart

```bash
python3 -m pip install -r requirements.txt      # PyYAML only
export PYTHONPATH=src                            # or: pip install -e .

python3 -m cloudguard.cli rules                  # the 26-rule pack
python3 -m cloudguard.cli scenarios              # the labelled corpus
python3 -m cloudguard.cli scan scenarios/s2_prod_cdn_bucket.json
python3 -m cloudguard.cli remediate scenarios/s2_prod_cdn_bucket.json --dry-run
python3 -m cloudguard.cli remediate scenarios/s2_prod_cdn_bucket.json --policy v2

python3 demo/demo.py --pause                    # guided demo (start here)
python3 -m unittest discover -s tests -t .       # 72 tests
python3 eval/harness.py                          # regenerate all results
```

## Repository map

```
rules/policy.yaml          26 detection rules, CIS/NIST/ATT&CK mapped, with
                           remediation specs and a `naive_condition` baseline arm
scenarios/*.json           6 labelled scenarios: ground truth findings, false-
                           positive traps, and hidden outage-impact labels
src/cloudguard/
  model.py                 provider-neutral resource + dependency graph
  policy.py                sandboxed expression language + domain helpers
  engine.py                rule loading, evaluation, findings
  remediation.py           actions, risk model, autonomy gates, executor, rollback
  scenario.py              loader that enforces the label-leakage boundary
  report.py, cli.py        presentation
eval/harness.py            three experiments -> docs/generated/
tests/                     72 tests, incl. the safety claims as properties
docs/                      proposal, literature review, methodology, design,
                           evaluation plan, thesis outline, timeline, viva prep
paper/draft.md              paper skeleton with the measured numbers wired in
```

## Where to start reading

1. [docs/00-START-HERE.md](docs/00-START-HERE.md) — the guided tour, in order
2. [docs/01-proposal.md](docs/01-proposal.md) — the one-page research proposal
3. [docs/02-literature-review.md](docs/02-literature-review.md) — verified citations and the gap
4. [docs/05-system-design.md](docs/05-system-design.md) — how the prototype works

## Status

Implemented and verified: detection, risk model, autonomy gating, execution,
verification, rollback, evaluation harness, test suite.

Not implemented (deliberately, and documented as future work): live AWS adapters,
Terraform-plan ingestion, multi-cloud, a UI. See
[docs/08-thesis-outline.md](docs/08-thesis-outline.md) §Limitations.
