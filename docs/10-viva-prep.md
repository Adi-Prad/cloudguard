# Viva preparation

Write your own answers first, then compare. These are drafted from the artefact's
actual behaviour and results — if you cannot reproduce a number in an answer, do
not use it.

---

## A. The three-minute demo

Rehearse this exactly. It is worth more than any slide.

```bash
export PYTHONPATH=src

# 1. A real finding on a production bucket that a CDN reads.
python3 -m cloudguard.cli scan scenarios/s2_prod_cdn_bucket.json
#    -> two real findings, both HIGH.

# 2. The naive fix, with the risk model's reasoning exposed.
python3 -m cloudguard.cli remediate scenarios/s2_prod_cdn_bucket.json --dry-run
#    -> exposure 0.25 + fan_in 0.0667 + criticality 0.20 + permission 0.12
#       + breadth 0.0333 = 0.670 -> "approve"

# 3. The system refuses to do it unattended.
python3 -m cloudguard.cli remediate scenarios/s2_prod_cdn_bucket.json --policy v2
#    -> applied 0, withheld for a human 2

# 4. Now show it hasn't just become useless: a safe dev bucket gets fixed.
python3 -m cloudguard.cli remediate scenarios/s1_dev_public_bucket.json --policy v2
#    -> applied 3, verified 3

# 5. The aggregate claim.
python3 eval/harness.py | tail -20
```

The story: **same detector, same fix, different context — and context decides who
presses the button.**

---

## B. Questions you will be asked

### 1. "What is novel here? This looks like engineering."

The novelty is not the scanner; it is the **separation of security severity from
remediation operational risk, and the measurement of what that separation buys**.
Prior work contributes detection (van Ede 2022), rule catalogues (Gündüz 2026) or
generative patching (Toprani 2025). None of it decides *whether a given change may
be applied without a human*, and none of it measures the consequence. My measured
claim is that ungated automation caused 10 declared outages and gated automation
caused 0, at a coverage cost of 41.7 points.

### 2. "Isn't this Cloud Custodian with extra steps?"

Cloud Custodian's model is match → act. Given a policy, it applies the action to
every matching resource. There is no first-class notion of "this action is too
risky to apply unattended"; the operator encodes caution per policy, by hand, in
YAML. I move that decision to runtime, per finding, from observable context — and I
measure the difference between having it and not. That is a different layer, not a
better implementation of the same layer.

### 3. "Your AUROC is 1.0. Isn't that suspicious?"

Yes, and I say so in the thesis. It is a feasibility result on a corpus I
constructed: 10 positives, 14 negatives, and the cases were built from the same
signals the score uses. Perfect separation is what that design predicts. The
honest claim is "these five signals are sufficient on cases constructed from these
five signals" — not "this predicts real outages". Closing that gap is Stage 2 of
the evaluation plan.

### 4. "You invented the labels. How is that evidence?"

The labels are declared failure modes — this change breaks that consumer — and they
live in the fixtures, structurally separated from what the system sees: the loader
strips every `_`-prefixed key and a test asserts nothing leaked. That makes the
*comparison between arms* valid: same corpus, same labels, three policies. It does
not make the labels true of the real world, which is a construct-validity limit I
state explicitly and have a plan to close.

### 5. "Why should I believe a 26-rule pack is representative?"

I don't claim it is. It covers 10 AWS services and is mapped to NIST 800-53, CSA
CCM and ATT&CK, but representativeness is not the claim. The claim is about the
*machinery*: given a finding and a change, the risk model and the gate behave as
measured. The rule pack is an instrument, not a survey. What I can defend is the
composition statistic: 7 of 26 rules are deliberately advisory because their fix is
a data migration, a secret rotation, or a human choice — so "100% automation" is a
fiction for any realistic pack.

### 6. "Why didn't you test against real AWS?"

Three reasons, in order: cost and safety (applying security changes to a live
account to measure breakage is not something I should do casually), reproducibility
(a result no one can re-run is weak evidence), and tooling (LocalStack mocks AWS
Config — 38 of 102 operations, and it does not record configuration changes — and
does not list Security Hub, so the real finding flow cannot be reproduced locally).
The consequence is an explicitly stated external-validity gap with a named
experiment to close it.

### 7. "How do you know operators would accept a 58% automation rate?"

I don't. That is Stage 3: 8–12 participants, blind choice of auto/approve/manual,
Cohen's κ against the model. Until then I claim a coverage/safety trade-off, not
acceptance. I'd rather report the trade-off curve and let the organisation pick an
operating point than assert one.

### 8. "What happens when the risk model is wrong?"

Two failure directions, and they are asymmetric. If it under-estimates risk, it
auto-applies a dangerous change: the v1 arm shows exactly this, twice, on
production IAM policies — which is what motivated the structural floor. If it
over-estimates, changes go to a human: toil, not damage. The design is deliberately
biased toward the second error. I also show the residual failure: at permissive
thresholds the v2 arm still lets 3 unsafe config-class changes through, because
the floor only constrains the permission class.

### 9. "Is a weighted sum a justified model?"

It is a *defensible prior*, not an estimate. I chose weights from operational
reasoning before measuring, kept them visible as dataclass fields, and swept the
threshold rather than the weights. A learned model is not available: 10 positive
labels cannot fit anything, and an unexplainable score is unacceptable in a change
management process where a human must justify an automated action. What I can show
is that the factors are individually monotone (tested) and that the score separates
the classes (measured).

### 10. "Why 0.45?"

It was fixed **before** running the evaluation, from two design statements: a
config change on a non-production resource with no dependents should be automatic;
a permission change on a production resource with dependents should not. The sweep
then shows what happens either side. To be candid: 0.45 is 0.046 too permissive on
this corpus, and the sweep identifies 0.404 as the optimum. That is exactly why
RQ4 exists — I'd rather replace the threshold with a structural policy rule than
fit it to labels.

### 11. "What if two remediations conflict?"

The harness orders plans by descending risk, so the highest-risk decision is taken
on the least-mutated state. Each plan is atomic per resource, and verification is
per-resource and independent of order, so the verification rate is order-
insensitive. Coverage could differ where two plans touch the same field; I have not
proven cross-plan independence — it is assumption A5 and it is in the limitations
chapter.

### 12. "How is severity different from risk? Aren't they both 'how bad'?"

Severity answers "how bad is the hole?" — it is a property of the resource and the
control. Risk answers "how dangerous is the fix?" — it is a property of the change
and its blast radius. A CRITICAL finding on an unused dev bucket is trivially safe
to fix; a MEDIUM finding on a shared production database is not. Merging them —
`risk = f(severity, context)` — reproduces the exact failure I am studying, so
severity is never an input to the score. You can verify that in the code: the
`RiskModel.score` signature takes the graph, the resource, the actions and the
change class. No severity parameter.

### 13. "Could an attacker exploit your system?"

The realistic vector is the rule file: a scanner runs with cloud credentials, so
arbitrary code execution in a rule is credential theft. That is why rules are
parsed with `ast` and interpreted against a whitelist, with attribute access
restricted to dict lookup and every call validated at *load* time. My first version
validated calls at evaluation time; two tests caught it and the check moved earlier.
The unsolved problem is the remediation role's own privilege — in production you
need per-service scoped roles and SCP guardrails, which I list as future work.

### 14. "What is the weakest part of the thesis?"

External validity, without competition. Small synthetic corpus, declared rather
than observed impact labels, single provider, no field data. Everything else — the
mechanism, the measurements, the reproducibility — I can defend in detail. That
single weakness is why Chapter 8 exists and why the evaluation plan is specific
about what would fix it.

### 15. "Which result are you most confident in?"

Verification: 24/24, 16/16 and 14/14 applied changes had their finding disappear on
re-scan, with no new findings introduced, across all three arms. It is a
mechanical, order-insensitive, re-runnable property, and it caught a real bug — an
action path applied to the wrong dict, where every change reported success and
changed nothing. A system that had trusted its own return value would have shipped
that.

### 16. "Which result would you defend hardest?"

The structural floor (RQ4). At the a-priori threshold, the floor lands exactly on
the label-tuned optimum: 58.3% coverage, zero unsafe changes, without consuming a
single label. That matters because in production you do not have labelled outages
to tune against. A policy invariant — never auto-revoke a production permission —
substitutes for ground truth. That is the most transferable idea in the project.

### 17. "What would falsify your main claim?"

Any of: the naive arm producing zero unsafe changes (nothing to compare); the
gated arm producing as many as the naive arm; AUROC ≤ 0.5; or a compensating-
control trap turning out to be a real exposure, which would erase the precision
gain. The first two are encoded as assertions in `tests/test_eval_properties.py`,
so the suite fails loudly if a future edit destroys the premise.

### 18. "What's the practical impact? Who would use this?"

A platform or security team running CSPM at scale, and CSPM vendors. The
actionable output is not "more detections" — it is an admission-control layer that
says which findings may be closed automatically. Concretely: 58.3% of plannable
findings closed with no human, with the remaining 41.7% carrying a risk rationale
that makes the human review faster. And, for vendors, the observation that adding
detections has diminishing returns while adding change-risk context does not.

### 19. "If you had six more months?"

Stage 2, without hesitation: re-create four scenarios in a disposable AWS account,
apply the changes, observe real breakage, and report the agreement matrix between
declared and observed impact. That single experiment converts the project from
"demonstrated mechanism" to "validated predictor". Everything else — more rules,
more clouds, a UI — is cheaper and worth less.

### 20. "What did you get wrong, and what did you learn?"

Three things. First, I built the safety layer before validating the labels, so the
strongest evidence came last. Second, I assumed tag-based criticality
(`env=prod`) would be reliable; in real accounts it often is not, and a missing tag
silently lowers risk — the mitigation is "treat untagged as production", which I
have not implemented. Third, I initially wrote rules that fired on inert
misconfigurations, which is the exact alert-fatigue failure the literature warns
about; the compensating-control work came from noticing my own false positives.

---

## C. Things to have open on screen

1. `docs/generated/RESULTS.md` — every number, regenerated.
2. `rules/policy.yaml` — show a `naive_condition` diff live.
3. `src/cloudguard/policy.py` — the whitelist, if asked about the sandbox.
4. `tests/` — `python3 -m unittest discover -s tests -t .` in one command.
5. The risk-factor table from `05-system-design.md` §5.

## D. Things not to say

- "It's just a prototype." → Say what it does and what it does not claim.
- "The results are perfect." → AUROC 1.0 is a corpus artefact; say so first.
- "I didn't have time to test on AWS." → Say what the experiment would be.
- "It detects all misconfigurations." → It detects 26 rules across 12 services.
- "No one has done this before." → "We did not find published evidence of X."
