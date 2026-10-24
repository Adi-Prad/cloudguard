# Methodology

## 1. Research design

**Design-science research** (Hevner et al.'s framing) with a **controlled
simulated evaluation**. The artefact is the detection-and-remediation pipeline;
the evaluation is a three-arm comparison on a labelled corpus.

Why not an empirical field study? Because it is not feasible to run a
final-year project inside production cloud accounts and measure real outages, and
because no public corpus carries remediation-impact labels (§7 of the literature
review). A controlled simulation with declared labels is the strongest design
available at this scale, *provided the construct-validity limit is stated*.

Why not a pure engineering dissertation? Because "I built a scanner" has no
measurable claim. The three-arm comparison produces falsifiable claims (see
`03-research-questions.md`).

## 2. Unit of analysis

The **remediation plan**: one finding, on one resource, with one or more atomic
actions. Everything is measured per plan, then aggregated. This is deliberate —
the interesting question is per-change ("may this be applied unattended?"), not
per-account ("is this account compliant?").

## 3. The corpus

Six scenarios, 37 resources, 33 labelled findings. Seven resources carry declared
failure modes (9 declared paths), which makes 10 of the 24 plannable remediation
plans impact-prone.

| Scenario | Resources | Findings | Impact-prone | Purpose |
|---|---|---|---|---|
| `s1_dev_public_bucket` | 1 | 5 | 0 | Clean positive: safe to auto-fix |
| `s2_prod_cdn_bucket` | 2 | 2 | 1 | Canonical outage: fix breaks the CDN |
| `s3_prod_bastion_sg` | 4 | 3 | 1 | Permission-class change locks out operators |
| `s4_rds_nonprod` | 1 | 3 | 0 | Mixed remediable / non-remediable findings |
| `s5_iam_wildcard_prod` | 4 | 1 | 1 | Wildcard policy with dependent roles |
| `s6_mixed_estate` | 25 | 19 | 4 | Aggregate: controls, FP traps, outage targets |

**Design principles applied to the corpus:**

1. **Every rule must have at least one positive case.** Otherwise the rule is
   untested and its precision is undefined.
2. **Every context-aware rule must have a compensating-control negative case.**
   `s3-prod-media` (public ACL, Block Public Access on) and
   `s3-staging-cdn-origin` (wildcard principal, SourceArn condition) exist only to
   measure false positives.
3. **Every automatable change class must have a benign and a dangerous instance.**
   Configuration changes: `kms-key-rotation` (benign) vs `db-prod-reporting`
   multi-AZ (dangerous). Permission changes: `s1` bucket ACL (benign) vs `s5`
   policy (dangerous).
4. **Compliant controls must be present.** `sg-prod-web` (443 open to the world),
   `sg-prod-admin` (22 open to 10.0.0.0/8), `db-prod-orders`, `pol-prod-s3-read`.
   These are where a noisy scanner shows itself.

## 4. The label-leakage boundary (the methodological core)

A detector evaluated against labels it can see measures nothing. The corpus format
therefore splits state from labels:

```jsonc
{
  "properties": { "acl": "public-read" },        // observable → the graph
  "_breaks_if": {                                 // ground truth → the evaluator only
    "properties.acl": "CloudFront fetches origin objects through the public ACL"
  }
}
```

`scenario.load()` strips every `_`-prefixed key before building the graph and
**asserts** that none survived; `tests/test_scenarios.py` re-checks the invariant
for every scenario, and rejects any unexpected private key. The remediation code
receives a `CloudGraph` and cannot reach `Scenario.breaks_if` — it is a different
object, held by the harness.

This matters because the obvious failure mode in remediation research is a
circular result: the risk model and the "ground truth" being two views of the same
author assumption. The boundary does not eliminate that risk (see §7) but it
eliminates the *mechanical* form of it.

## 5. Experiment design

### E1 — Detection quality (2 arms, factorial on rule condition)

- **Factor:** rule condition (context-aware vs `naive_condition`).
- **Held constant:** rule set, thresholds, corpus, graph construction, severity.
- **Dependent variables:** TP, FP, FN, precision, recall, F1.
- **Run:** `experiment_detection()`.

### E2 — Remediation safety (3 arms, sequential on policy)

- **Factor:** autonomy policy (naive / gated-v1 / gated-v2).
- **Held constant:** findings, risk weights, thresholds (`auto_below = 0.45`,
  `approve_below = 0.68`), execution semantics.
- **Dependent variables:** coverage, unsafe-unattended count, gated count,
  verification rate.
- **Run:** `experiment_remediation()`. Each arm gets a fresh deep copy of the graph
  so state cannot leak between arms.

### E3 — Risk-score validity

- **Measure:** AUROC of plan risk vs. impact label; score distributions; a 21-point
  threshold sweep for both policies; four operating points.
- **Purpose:** separate "is the score informative?" (AUROC) from "is the threshold
  right?" (sweep). These are different questions and conflating them is the most
  common error in thresholded-detector papers.

**Threshold provenance (state this explicitly in the thesis).** `auto_below = 0.45`
and `approve_below = 0.68` were fixed **before** running the evaluation, from
design reasoning: a config-class change on a non-production resource with no
dependents should be automatic; a permission-class change on a production resource
with dependencies should not. The sweep is then reported as sensitivity analysis,
not as tuning. RQ4 exists precisely to show what happens when you *do* tune.

## 6. Metrics and why

| Metric | Why this one |
|---|---|
| Precision / recall / F1 | Standard for detection; recall must not be traded silently for precision (RQ1) |
| **Coverage** (applied / plannable) | The benefit side of automation: how much toil is actually removed |
| **Unsafe unattended** (applied ∧ impact) | The harm side. Counted, not averaged — one outage is not offset by ten successes |
| **Gated** (withheld for a human) | The cost side; the human review load |
| Verification rate | Guards against "we applied something and declared victory" |
| AUROC | Threshold-free discrimination, so the claim does not depend on one chosen cut-off |

Deliberately **not** used: a single composite "automation score". Averaging harm
and benefit hides exactly the trade-off the thesis is about.

## 7. Threats to validity

### Construct validity (the serious one)

The labels are **declared failure modes in fixtures**, not observed outages. The
construct "outage" is operationalised as "a changed configuration path that the
fixture declares to be load-bearing". That is a proxy. It cannot capture partial
degradation, latency effects, downstream retries, or the case where the fix works
but an unrelated thing breaks three hours later.

Mitigations actually taken: the labelled paths are the same paths the system
changes (so the comparison is meaningful), and the labels are author-independent
of the *score* in the sense that the score sees only `fan_in`, `exposed`, tags and
change class.

Residual threat: the score's factors and the chosen failure modes were designed by
the same person in the same sitting. AUROC 1.0 is partly a consequence of that.
**Do not present AUROC 1.0 as a predictive-accuracy claim.** Present it as
"separation is achievable on cases constructed from these signals", and point at
the extension experiment.

### Internal validity

- State leakage between arms: prevented by deep-copying the graph per arm
  (`Scenario.graph.copy()`), and by applying plans in descending risk order so a
  later plan cannot invalidate an earlier one's evidence.
- Label leakage into the system: prevented structurally (§4) and tested.
- Ordering effects: plans are sorted by risk descending; this is deterministic and
  tested, but it *is* a design choice — an examiner may ask what happens under a
  different order. Answer: verification is per-plan and independent of order, so
  the verification rate is order-insensitive; coverage could differ where two
  plans touch the same field. Worth a one-paragraph discussion.

### External validity

The corpus is small, synthetic and AWS-only. Generalisation is not claimed. The
plan to extend it is in `06-evaluation-plan.md` §External validity: real Terraform
corpora for detection, then a disposable AWS account with fault injection for
remediation impact.

### Conclusion validity

Small n (10 positives) → wide confidence intervals on AUROC and on the unsafe
count. Report counts, not just rates, and say "10 of 24" rather than "41.7%".
No significance testing is appropriate at this n; do not add a p-value to look
rigorous, it would be misleading.

## 8. Reproducibility protocol

Everything needed to reproduce every number is in the repository:

```bash
python3 -m pip install -r requirements.txt
export PYTHONPATH=src
python3 -m unittest discover -s tests -t .   # 72 tests
python3 eval/harness.py                      # rewrites docs/generated/
git diff --stat docs/generated/              # must be empty on a clean checkout
```

Determinism: no randomness anywhere (no `random`, no sampling, no clock reads in
the measurement path); iteration order is insertion order from JSON; plans are
sorted by a stable key. Running the harness twice must produce byte-identical
output. Verify this before you submit and mention it in the chapter — it is a
cheap, credible reproducibility claim.

## 9. What would make you abandon the claim

Write this down before you start writing up, because it keeps you honest:

- If a compensating-control FP trap turned out to be a *real* exposure, RQ1's
  precision gain disappears.
- If the naive arm produced **zero** unsafe changes, RQ3 has nothing to compare.
- If AUROC were ≤ 0.5, the risk model would be noise and RQ2/RQ3 would be dead.

None of these happened. `tests/test_eval_properties.py` encodes the first two as
assertions, so the suite fails loudly if a future edit destroys the premise.
