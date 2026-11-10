# Research questions, hypotheses and falsification criteria

A research question is only usable if you can say **what result would prove it
wrong**. Each RQ below therefore carries: an operationalisation (the measurement),
a null hypothesis, and a falsification condition.

---

## RQ1 — Does context improve detection precision without costing recall?

**Claim.** A detector that models compensating controls produces fewer false
positives than an attribute-only detector applying the same rule intent, while
finding the same true issues. (Dependency fan-in is a *risk* signal, used in
RQ2, not a detection signal.)

**Operationalisation.** Two arms over the same 26-rule pack and the same 6-scenario
corpus. The only difference is rule conditions: the context arm may consult
Block Public Access state, signed-request configuration, environment tags and
`internet_open_all_ports`; the baseline arm may not. `naive_condition` in
`rules/policy.yaml` defines the baseline arm, so the comparison is auditable
line-by-line rather than "two different tools".

**Measure.** Precision, recall, F1 against hand-annotated ground truth
(33 expected findings).

**H0.** Precision(context) = precision(attribute-only).

**Falsified if:** precision does not improve, or recall drops, or the context arm
misses a finding the baseline caught.

**Result.** Precision 0.868 → 1.000; recall 1.000 in both arms. All five
baseline-only findings are auditable: 3 are compensating-control false positives
(`s3-prod-media`, `s3-staging-cdn-origin`, `db-dev-analytics`) and 2 are
duplicates subsumed by a higher-severity finding (`sg-dev-open`). Not falsified.

**Threat to validity.** The corpus was built by the same author as the rules, and
the traps are the traps the author designed. This is a *demonstration* that the
mechanism works, not an estimate of field precision. External validity: §4 of
`06-evaluation-plan.md`.

---

## RQ2 — Can a pre-change risk score predict post-change impact?

**Claim.** A weighted score over observable pre-change signals separates changes
that would cause an outage from those that would not.

**Operationalisation.** Every remediation plan gets a score in [0,1] computed
*before* the change from: exposure, dependency fan-in, environment criticality,
change class, change breadth. The label (impact / no impact) comes from the
fixture's declared failure mode, which the scorer never sees.

**Measure.** AUROC of score vs. label; plus the score distributions of each class.

**H0.** AUROC = 0.5 (score is uninformative).

**Falsified if:** AUROC ≤ 0.5, or the two distributions overlap substantially.

**Result.** AUROC = 1.0; impact-prone scores ∈ [0.42, 0.8033], benign ∈
[0.2333, 0.4033]. Perfectly separated. Not falsified.

**Threat to validity — state this loudly.** AUROC 1.0 on a corpus of this size
(n=10 positive, n=14 negative) is a *feasibility* result. With 10 positives, the
95% confidence interval on AUROC is very wide, and perfect separation is exactly
what you would get if the corpus were designed around the score's factors. The
honest claim is: **the signal set is sufficient on cases built from those signals**.
The extension experiment is to score real infrastructure where the factors were
not chosen by the same person who wrote the labels.

---

## RQ3 — Does autonomy gating reduce unsafe unattended remediation, and at what cost?

**Claim.** Gating autonomy on the risk score reduces the number of outage-causing
changes applied without a human, at the cost of coverage.

**Operationalisation.** Three arms over identical findings: A0 applies every plan
immediately; A1 applies `auto` plans only; A2 applies `auto` plans only, plus a
floor that forces any permission-class change on a production-tagged resource to
`approve`.

**Measures.** *Coverage* = applied / plannable. *Unsafe unattended* = applied
changes whose changed path intersects a declared failure mode. *Verification rate*
= applied changes whose finding disappears on re-scan.

**H0.** Gating does not change the unsafe-unattended count.

**Falsified if:** the gated arm has as many unsafe changes as the naive arm.

**Result.**

| arm | coverage | unsafe unattended | verification |
|---|---|---|---|
| A0 naive | 100% (24/24) | 10 | 24/24 |
| A1 gated v1 | 66.7% (16/24) | 2 | 16/16 |
| A2 gated v2 | 58.3% (14/24) | 0 | 14/14 |

Not falsified. Note the result is **not** monotone in safety for free: coverage
falls 41.7 points from A0 to A2. That trade-off is the substance of the finding,
and the discussion chapter must argue *why* 58% coverage with zero outages is the
right operating point rather than assuming it.

---

## RQ4 — Structural floor vs. tuned threshold?

**Claim.** A hard policy rule ("no unattended permission revocation in
production") achieves the same safety as a threshold fitted to labelled data,
without needing labels.

**Operationalisation.** Four operating points: {A1, A2} × {a-priori threshold
0.45, threshold tuned on the labels (0.404)}.

**Measure.** Coverage and unsafe-unattended count at each point.

**H0.** The floor changes nothing once the threshold is tuned.

**Falsified if:** A2 at the tuned threshold is worse than A1 at the tuned
threshold (i.e. the floor costs coverage without buying safety).

**Result.**

| operating point | coverage | unsafe |
|---|---|---|
| v1, a-priori 0.45 | 66.7% | 2 |
| v1, label-tuned 0.404 | 58.3% | 0 |
| v2, a-priori 0.45 | 58.3% | 0 |
| v2, label-tuned 0.404 | 58.3% | 0 |

The floor at the a-priori threshold lands exactly on the label-tuned optimum —
same coverage, same safety, no labels consumed. Not falsified, and this is the most
defensible engineering result in the project: **a stated policy invariant
substitutes for ground-truth tuning.**

**Caveat to state.** A2 is not a general safety guarantee. The threshold sweep
shows that at permissive thresholds (≥0.65) even the v2 arm produces 3 unsafe
changes, because the floor only constrains the *permission* class. Config-class
changes of high risk still slip through. Report this.

---

## RQ5 — Are applied remediations verifiable and reversible?

**Claim.** Each applied change can be confirmed to have removed the finding, and
undone from a saved snapshot.

**Operationalisation.** After every application the detector re-runs on the
affected resource. The finding must be absent, and no new finding may appear. A
snapshot taken before the change supports rollback.

**Measure.** Verification rate; rollback correctness (unit-tested); count of
newly-introduced findings.

**H0.** Some applied changes leave the finding in place or introduce new ones.

**Result.** Verification 100% in all three arms (24/24, 16/16, 14/14); zero newly
introduced findings; rollback covered by
`tests/test_remediation.py::VerifyTest::test_rollback_restores_state` and by an
explicit negative test showing that an *ineffective* fix fails verification
(`...test_verification_fails_for_ineffective_fix`).

**Important nuance for the write-up:** verification passing tells you the *finding*
is gone, not that the *service* still works. Verification is a config-level
invariant, not an availability check. Do not let the discussion blur these.

---

## Cross-cutting: what this project does *not* answer

Listing non-answers is a strength in a viva, because it shows you know where the
edge of your evidence is.

- Whether these rules generalise to real accounts (no live evaluation).
- Whether real operators accept a 58% automation rate (no user study).
- Whether an outage predicted by the model matches an outage observed in
  production (labels are declared, not observed).
- Whether the risk weights are optimal (hand-set priors; only the threshold was
  swept, not the weights).
- Whether an LLM could generate better remediation actions (out of scope; see
  Toprani & Madisetti as the entry point).

## Evidence matrix

| RQ | Instrument | Artefact location | Status |
|---|---|---|---|
| RQ1 | `eval/harness.py::experiment_detection` | results.json → `detection` | measured |
| RQ2 | `experiment_risk` | results.json → `risk.auroc` | measured |
| RQ3 | `experiment_remediation` | results.json → `remediation` | measured |
| RQ4 | `experiment_risk.operating_points` | results.json → `risk.operating_points` | measured |
| RQ5 | `tests/test_remediation.py`, `Executor.verify` | test suite | measured |
