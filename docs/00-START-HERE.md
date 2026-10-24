# START HERE — the guided tour

This document is the walkthrough. Read it top to bottom once; it tells you what
exists, why it exists in that form, and what to do next. Everything else in
`docs/` is the material you will actually submit or present.

---

## 1. What you were given, and why it is shaped this way

Your topic — *Cloud Misconfiguration Detection and Automated Remediation* — has a
trap in it. The first half is a well-trodden problem with a dozen mature tools.
If you build "a scanner that finds public buckets", you will be marked on
engineering, not research, and an examiner will ask "what is new here?".

So this repository is deliberately **not** another scanner. It is an argument
about the second half of the title:

> Detection produces a finding. A finding is not an action. The step from finding
> to action is where automated remediation causes outages, and that step has
> almost no measurement behind it.

Three things follow from that framing, and they are the spine of the whole
project:

1. **Severity ≠ risk.** A CRITICAL finding on a bucket nothing depends on is safe
   to fix unattended. A MEDIUM finding on a database three services read from is
   not. Detection severity ranks *what is wrong*; operational risk estimates
   *what happens if we fix it*. Conflating them is the root cause of
   remediation-induced outages.
2. **Context beats attributes.** A public ACL on a bucket with Block Public
   Access enabled is inert. An attribute-only rule flags it, an operator learns
   to ignore the scanner, and the scanner's value decays. Measured in E1.
3. **A safety claim needs a falsifiable experiment.** "Our system is safe" is
   not a result. "Across N labelled cases, the ungated arm caused 10 outages and
   the gated arm caused 0, with every applied change verified" is.

The repository is the evidence for those three statements.

## 2. The five-minute demo

```bash
export PYTHONPATH=src

# A production bucket that a CDN reads. The finding is real.
python3 -m cloudguard.cli scan scenarios/s2_prod_cdn_bucket.json

# The naive fix: make it private. Watch what the risk model says about it.
python3 -m cloudguard.cli remediate scenarios/s2_prod_cdn_bucket.json --dry-run

# The gated system refuses to do it unattended. That refusal is the result.
python3 -m cloudguard.cli remediate scenarios/s2_prod_cdn_bucket.json --policy v2
```

The dry run prints a risk decomposition — exposure 0.25, fan-in 0.0667,
criticality 0.20, change class 0.12, breadth 0.0333, total 0.670 — and classifies
it `approve`, not `auto`. That number is the thesis.

## 3. How the code maps onto the research questions

| Research question | Where it is answered | Evidence |
|---|---|---|
| RQ1: Can context-aware detection improve precision without losing recall? | `engine.py`, `rules/policy.yaml` (`naive_condition`), harness E1 | 0.868 → 1.000 precision, recall unchanged |
| RQ2: Can a risk score predict which remediations are dangerous? | `remediation.py` (`RiskModel`), harness E3 | AUROC 1.0 on the corpus; scores disjoint ([0.42,0.80] vs [0.23,0.40]) |
| RQ3: Does autonomy gating reduce unsafe unattended changes, and at what coverage cost? | `Remediator`, harness E2 | 10 → 2 → 0 unsafe; coverage 100% → 66.7% → 58.3% |
| RQ4: Is a structural policy floor more reliable than a tuned threshold? | `prod_permission_floor`, E3 operating points | Floor matches label-tuned v1 exactly, without labels |
| RQ5: Are applied remediations verifiable and reversible? | `Executor.apply/verify/rollback` | 100% verification rate; rollback test in the suite |

## 4. Reading order

1. **`01-proposal.md`** — one page. If you can't defend this, nothing else matters.
2. **`02-literature-review.md`** — every citation verified with a URL. Read §4
   (the gap) twice; that section is your viva ammunition.
3. **`03-research-questions.md`** — RQs, hypotheses, and what would falsify each.
4. **`05-system-design.md`** — architecture, the risk model's weights, and the
   two design decisions an examiner will probe (label-leakage boundary;
   severity/risk separation).
5. **`06-evaluation-plan.md`** — internal validity done; external validity is the
   work remaining.
6. **`08-thesis-outline.md`** — chapter-by-chapter, with word budgets.
7. **`09-timeline.md`** — 30 weeks, with the critical path marked.
8. **`10-viva-prep.md`** — 20 likely questions with drafted answers.

## 5. What is genuinely done vs. what is a stub

**Done and verified** (you can demo it, it is tested):
detection over a normalised model, 26 rules with standards mappings, the sandboxed
policy language with 72 passing tests, risk scoring, autonomy gating, execution
with atomic rollback, post-change verification, the evaluation harness, and the
measured results.

**Not done, on purpose** (declared as limitations/future work):
live AWS adapters, Terraform plan ingestion, a second cloud, a UI, real-outage
experiments. Each is scoped in `08-thesis-outline.md`. Do not add them before the
write-up is drafted — breadth is cheap, a defensible measurement is not.

## 6. The honest weak point, and how to handle it

The impact labels ("this change breaks the CDN") are **declared in the fixtures**,
not observed from real outages. That is a construct-validity gap and an examiner
will find it. Handle it head-on:

- State it plainly in the methodology and the limitations chapter.
- Frame the corpus as a *controlled instrument*, like a fault-injection lab, not
  as a sample of reality.
- Point at `06-evaluation-plan.md` §External validity for the plan to close it
  (blind double annotation, then AWS Fault Injection Service on a disposable
  account).

The students who lose marks here are the ones who overclaim. The ones who do well
say "here is exactly how far this evidence reaches, and here is the experiment
that would extend it".

## 7. Your next five actions

1. Read `01-proposal.md` and rewrite the title in your own words — if your version
   is weaker, keep theirs; if stronger, tell your supervisor why.
2. Get the supervisor to sign off the **scope boundary** in `07-threat-model-and-scope.md`
   §Out of scope. Scope creep is the main way this project fails.
3. Register the project title and ethics position (`11-ethics-and-legal.md`).
4. Re-run `eval/harness.py` yourself and confirm the numbers in
   `docs/generated/RESULTS.md`. Never submit a number you have not reproduced.
5. Do the month-1 item in `09-timeline.md`: annotate five *real* Terraform
   repositories from the TerraDS corpus to test whether your rules survive
   contact with real IaC. That is the single highest-value hour of work available
   to you right now.
