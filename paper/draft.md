# Risk-Gated Automated Remediation of Cloud Misconfigurations

_Anonymous submission draft. Target: an 8-page IEEE double-column venue (e.g. a
cloud-security workshop). Every number below is produced by `eval/harness.py`;
do not edit by hand. Convert to LaTeX with `pandoc` and an IEEEtran template._

---

## Abstract

Cloud misconfiguration detection is mature: rule packs, posture-management
services and Infrastructure-as-Code scanners reliably identify public object
storage, internet-exposed management ports and over-privileged identities.
Automated *remediation* has not kept pace, and the automation that exists either
stops at advice or applies changes unconditionally. We argue that the missing
component is not better detection but **admission control over the fix**, and that
the relevant signal is operational risk (how dangerous the change is) rather than
finding severity, how bad the hole is. We present a system that separates the two,
scoring each proposed change from observable pre-change context (internet exposure,
dependency fan-in, environment criticality, change class, change breadth) and gating
autonomy on that score across three levels: automatic, human approval, and manual.
On a 6-scenario, 33-finding labelled corpus we measure three policies. Ungated
automation applied all 24 plannable changes and caused 10 declared
remediation-induced failures; risk-gated automation applied 16 with 2 failures; the
gated policy plus a structural floor prohibiting unattended permission revocation
in production applied 14 with 0 failures. All 54 applied changes across arms were
verified by re-scanning the affected resource. Risk-score AUROC against the hidden
impact labels is 1.0, and (the result we consider most transferable) the
structural floor lands on the label-tuned optimum without consuming any labels.
Context-aware conditions also raised detection precision from 0.868 to 1.000 at
unchanged recall by suppressing inert misconfigurations and duplicates. We report
these as feasibility results on a synthetic instrument, specify the experiment that
would extend them to real infrastructure, and argue that a stated policy invariant
is a more deployable safety mechanism than a fitted threshold.

**Keywords:** cloud security, misconfiguration, automated remediation, risk
assessment, change management

---

## 1. Introduction

A misconfigured cloud resource stays exploitable until a human fixes it. Rahman et
al. found hard-coded secrets persisting for a median of 20 months across 15,232
IaC scripts [1]; Verdet et al. found encryption-at-rest practices the most
neglected across 812 Terraform projects [2]. Detection has responded: static IaC
analysis is a surveyed field [3], and graph-based models detect identity
misconfigurations that rule-based tools miss by factors of 3.7 to 6.4× [4]. The
bottleneck has moved to remediation.

Automating remediation is attractive and hazardous. The same change that closes an
exposed management port can lock out incident responders; making a public bucket
private can take a content-delivery site offline; revoking an over-broad IAM
statement can stop a nightly batch job. Existing automation handles this badly in
two different ways. Scanners emit remediation *text* and stop [5], [6], [7]. Policy
engines apply actions to everything that matches, with no first-class notion of a
change being too risky to apply unattended [8]; cloud-native remediation is gated by
*rule type*, not by change risk [9].

We observe that these systems conflate two different questions. **Severity** answers
*how bad is the hole?*, a property of the resource and the missing control.
**Operational risk** answers *how dangerous is the fix?*, a property of the change
and its blast radius. A critical finding on an unused development bucket is
trivially safe to fix; a medium finding on a shared production database is not.

This paper makes four contributions:

1. A **context-aware detector** that models compensating controls, improving
   precision over attribute-only matching without losing recall (§4.1, §5.1).
   Dependency fan-in enters at the risk layer (§4.2), not in detection.
2. A **risk model over proposed changes** using only pre-change observable signals,
   with severity deliberately excluded as an input (§4.2).
3. A **graduated autonomy policy** (auto / approve / manual) over that score, with
   atomic execution, verification by re-scan, and rollback (§4.3).
4. A **label-leakage-resistant evaluation method** for remediation research, and a
   measured three-arm comparison of ungated, gated, and structurally floored
   automation (§3, §5.2).

Our central empirical claim is not that automation can be made perfectly safe, but
that **a per-change risk estimate plus one structural policy invariant removes all
observed unsafe automation at a quantified coverage cost**, and that the invariant,
unlike a fitted threshold, requires no labelled incidents.

## 2. Related work

**IaC detection.** Chiari et al. survey static analysis of IaC [3]; Rahman et al.
define seven IaC security smells and validate a detector at scale [1]; Verdet et
al. measure policy adoption across providers [2]. Notably, this literature reports
no overall precision/recall figure for Terraform scanners as a class, precision
remains an open measurement, which motivates §5.1.

**Graph-based detection.** van Ede et al. model AWS permissions as a graph and
report 3.7 to 6.4× more misconfigurations than rule-based systems at slightly lower
precision [4]. Their result establishes context as a *recall* lever. We use
different context (compensating controls and dependency structure) as a
*precision* lever, and show the two are not in tension: suppressing inert findings
costs no recall.

**Remediation.** Gündüz et al. contribute a catalogue of 20 event, condition, action
rules for an MAPE-K self-healing loop [10]. Toprani and Madisetti present an LLM
agentic workflow for IaC remediation [11]; we cite it as a record only, as its
evaluation could not be independently verified. Both are *generative*: they propose
actions. Neither is *evaluative*: neither reports what happens when those actions
are applied without a human.

**Automation risk.** Google's SRE guidance argues that automation can trigger
outages and that its risk must be assessed rather than assumed [12]. Pohjola shows
configuration drift undermining live fixes [13], a failure mode for any
live-remediation approach. Neither operationalises the concern into a per-change
decision rule, which is our contribution.

**Tooling.** Of the widely used open-source tools, exactly one (Cloud Custodian
[8]) applies changes to live resources proactively, and its model is match → act.
AWS Config remediation exists but is restricted to non-service-linked rules [9].
Commercial CSPM products describe auto-remediation with approval workflows, without
published measurements of induced disruption. Our comparison is therefore against
the *policy model* of existing automation, not against a named product.

## 3. Evaluation method

**Corpus.** Six scenarios, 37 resources, 33 labelled findings. Seven resources
carry declared failure modes, making 10 of 24 plannable plans impact-prone: an
isolated dev bucket (safe to fix), a production CDN-backed bucket (fix
breaks the origin), a production bastion security group (fix locks out operators),
a non-production RDS instance (mixed remediable / non-remediable), a production
wildcard IAM policy with dependent roles, and a 25-resource mixed estate containing
compliant controls, two compensating-control false-positive traps, and four
outage-prone targets.

**Label-leakage boundary.** Each resource carries observable `properties` and a
separate `_breaks_if` map declaring which configuration paths are load-bearing and
why. The scenario loader strips every `_`-prefixed key before building the graph
and asserts that none survived; a test re-checks the invariant for every scenario.
The remediation path receives only the graph. The evaluator, the only component
holding impact labels, sits outside the pipeline. This does not remove the risk
that labels and risk factors share an author, but it removes the mechanical form of
circularity, and we flag the residual threat in §6.

**Arms.** E1 varies rule condition (context-aware vs. a `naive_condition` baseline
declared alongside each rule, so the ablation is line-by-line auditable). E2 varies
autonomy policy (A0 ungated, A1 risk-gated, A2 risk-gated plus a structural floor).
E3 measures score discrimination (AUROC), a 21-point threshold sweep, and four
operating points.

**Determinism.** No randomness, sampling or clock reads in the measurement path;
plans are sorted by a stable key; the harness produces byte-identical output across
runs.

## 4. Design

### 4.1 Detection

A provider-neutral `Resource` (id, type, properties, tags) and a `CloudGraph` with a
reverse-reference index. Rules are YAML data with conditions in a sandboxed
expression language: an `ast`-based interpreter over a whitelisted node subset, in
which attribute access is dict-key lookup only and every call is validated against
a fixed whitelist **at load time**. Rules are attacker-writable data in any
realistic deployment, and a scanner holds cloud credentials; `eval` over a rule
file would be remote code execution.

The pack contains 26 rules across 10 AWS services, mapped to NIST SP 800-53 Rev. 5,
CSA CCM v4.1 domains and MITRE ATT&CK. Notably, **7 of 26 are deliberately
advisory**: their fix is a data migration (RDS encryption at rest), a human choice
of destination (access logging, flow logs), a secret rotation (plaintext Lambda
credential), or a cost decision (versioning). Full automation coverage is therefore
not attainable for a realistic pack.

### 4.2 Risk model

For a proposed change to resource *r*:

```
risk = min(1, 0.25·exposure + 0.20·min(fan_in/3, 1) + 0.20·criticality
            + 0.20·change_class + 0.10·min(|actions|/3, 1))
```

`exposure` ∈ {0,1} from internet-reachability markers; `fan_in` is the number of
resources referencing *r*; `criticality` ∈ {0,0.5,1} from `env` and
`data_classification` tags; `change_class` ∈ {config 0.0, permission 0.6,
destructive 1.0}; breadth saturates at three actions. Weights were fixed from
operational reasoning before measurement and are exposed as fields; only the
threshold is swept (§5.3). **Severity is not an input**, the signature takes the
graph, resource, actions and change class, and nothing else.

We report one worked example, the production CDN bucket: exposure 0.25 + fan-in
0.0667 + criticality 0.20 + permission 0.12 + breadth 0.0333 = **0.670**, against a
`auto` band of `<0.45`. The system classifies it `approve`. That classification is
the paper's argument in one number.

### 4.3 Autonomy, execution, verification

Bands: `auto` < 0.45 ≤ `approve` < 0.68 ≤ `manual`. The **structural floor** (A2)
additionally forces any `permission`-class change on a production-tagged resource
to `approve`, regardless of score. The floor is a policy statement, *never revoke
a production permission grant without a human*, not a fitted parameter.

Actions are atomic per resource against a clone; any failure restores the snapshot.
After application the detector re-runs on the affected resource: the triggering
finding must be absent **and** no new finding may appear. Verification is a
configuration invariant, not an availability check, and we do not blur the two.

## 5. Results

### 5.1 Detection quality (E1)

| Arm | TP | FP | FN | Precision | Recall |
|---|---|---|---|---|---|
| Context-aware | 33 | 0 | 0 | **1.000** | 1.000 |
| Attribute-only | 33 | 5 | 0 | 0.868 | 1.000 |

All five baseline-only findings are auditable false positives: three are inert
misconfigurations suppressed by compensating controls (a public ACL rejected by
Block Public Access; a wildcard bucket principal constrained by a `SourceArn`
condition; a non-Multi-AZ instance that is not production-tagged) and two are
duplicates subsumed by a CRITICAL all-ports finding. Precision improves with no
recall cost, which contrasts with the recall-for-precision trade-off reported for
graph-based IAM anomaly detection [4], the difference being that disambiguating
context and broadening context are not the same operation.

### 5.2 Remediation safety (E2)

| Arm | Plannable | Applied | Verified | Gated | Coverage | Unsafe unattended |
|---|---|---|---|---|---|---|
| A0 ungated | 24 | 24 | 24 | 0 | 100% | **10** |
| A1 risk-gated | 24 | 16 | 16 | 8 | 66.7% | 2 |
| A2 gated + floor | 24 | 14 | 14 | 10 | 58.3% | **0** |

Every applied change verified in every arm (54 applications, 0 unverified, 0 newly
introduced findings). The two A1 failures are both permission-class changes on
production IAM principals with exactly one consumer: fan-in saturation places them
at 0.420, just inside the `auto` band. That is the shape of a typical IAM policy,
one attaching role, which is why the class-level floor, not the score, is the
appropriate remedy.

### 5.3 Score validity (E3)

AUROC against the hidden impact labels is **1.0** (n₊ = 10, n₋ = 14); impact-prone
scores span [0.420, 0.803] and benign scores [0.233, 0.403], disjoint. We treat
this as a feasibility result, not a predictive-accuracy claim: the corpus was
constructed from the same signals the score consumes, and 10 positives cannot
support an interval estimate.

The threshold sweep localises the sensitivity: coverage rises from 45.8% to 100%
between t = 0.40 and t = 0.85, with unsafe changes appearing at t ≥ 0.45 (v1) and
t ≥ 0.60 (v2). Four operating points:

| Operating point | Coverage | Unsafe |
|---|---|---|
| v1, a-priori 0.45 | 66.7% | 2 |
| v1, label-tuned 0.404 | 58.3% | 0 |
| v2, a-priori 0.45 | 58.3% | 0 |
| v2, label-tuned 0.404 | 58.3% | 0 |

The floor at the a-priori threshold attains the label-tuned optimum without
consuming labels. Because production environments do not offer labelled outages to
tune against, we consider this the most deployable of our results.

## 6. Limitations

**Construct validity.** Impact labels are *declared* failure modes in fixtures, not
observed outages. The construct "outage" is operationalised as "a changed
configuration path the fixture declares load-bearing"; it cannot capture partial
degradation, latency, or delayed cascades. Labels and risk factors share an author,
so AUROC 1.0 is partly a property of the instrument.

**Scale.** Ten positives, one provider, one account shape, synthetic resources. No
field claims are made.

**Tag dependence.** Criticality derives from `env` and `data_classification` tags.
In real accounts these are frequently absent, which silently lowers risk to the
non-production band. Treating untagged resources as production is the obvious
mitigation and is not implemented here.

**The floor is class-scoped.** At permissive thresholds (t ≥ 0.60) A2 still applies
3 unsafe config-class changes; the floor constrains permission changes only.

**Cross-plan independence.** Plans are applied in descending risk order and
verification is per-resource, making the verification rate order-insensitive. We
have not proven that concurrently applied plans cannot interact.

**No adversarial evaluation.** A rule pack can be evaded by an attacker who knows
it; we do not measure evasion.

## 7. Conclusion and future work

Automating cloud remediation requires admission control, not more detection. We
separated finding severity from change risk, scored changes from pre-change
observable context, and measured three autonomy policies on a labelled corpus:
ungated automation caused 10 declared failures, gated automation caused 2, and a
gated policy with one structural invariant caused none, at 58.3% coverage with
every change verified.

The immediate extension is external validity in two stages: precision on real
Terraform at scale (the TerraDS corpus [14], hand-annotated), then fault injection
in a disposable account to test whether declared failure modes predict observed
breakage. Beyond that, the floor generalises into a family of class-scoped policy
invariants, and IaC-rooted remediation would address the drift problem [13] that
undermines live fixes.

## References

[1] A. Rahman, C. Parnin, L. Williams, "The Seven Sins: Security Smells in
Infrastructure as Code Scripts," ICSE 2019. doi:10.1109/ICSE.2019.00033

[2] A. Verdet, M. Hamdaqa, L. Da Silva, F. Khomh, "Assessing the adoption of
security policies by developers in terraform across different cloud providers,"
Empirical Software Engineering 30(3), Art. 74, 2025. doi:10.1007/s10664-024-10610-0

[3] M. Chiari, M. De Pascalis, M. Pradella, "Static Analysis of Infrastructure as
Code: a Survey," ICSA-C 2022, pp. 218 to 225. doi:10.1109/ICSA-C54293.2022.00049

[4] T. van Ede, N. Khasuntsev, B. Steen, A. Continella, "Detecting Anomalous
Misconfigurations in AWS Identity and Access Management Policies," CCSW 2022,
pp. 63 to 74. doi:10.1145/3560810.3564264

[5] Prowler. https://github.com/prowler-cloud/prowler (Apache-2.0)

[6] Checkov. https://github.com/bridgecrewio/checkov (Apache-2.0)

[7] ScoutSuite. https://github.com/nccgroup/ScoutSuite (GPL-2.0)

[8] Cloud Custodian. https://github.com/cloud-custodian/cloud-custodian (Apache-2.0)

[9] AWS Config remediation. https://docs.aws.amazon.com/config/latest/developerguide/remediation.html

[10] N. G. Gündüz, F. Hofer, C. Pahl, "Infrastructure as Code: A Rule Catalog for
Incident Self-Healing," CLOSER 2026, pp. 225 to 234. doi:10.5220/0014798000004039

[11] D. Toprani, V. K. Madisetti, "LLM Agentic Workflow for Automated Vulnerability
Detection and Remediation in Infrastructure-as-Code," IEEE Access 13, pp.
69175 to 69181, 2025. doi:10.1109/ACCESS.2025.3560911

[12] D. Challoner et al., "Operational Efficiency: Eliminating Toil," Site
Reliability Engineering Workbook, Google. https://sre.google/workbook/eliminating-toil/

[13] O. Pohjola, "Mitigating configuration drift in infrastructure-as-code
systems," MSc thesis, Aalto University, 2025. urn:nbn:fi:aalto-202505203880

[14] TerraDS: Terraform dataset. https://zenodo.org/records/20339474

---

### Draft status

| Section | State |
|---|---|
| Abstract, 1, 2, 5, 6, 7 | drafted with measured numbers |
| §3 method | drafted; add corpus table (Table I) |
| §4.1 `ast` sandbox detail | drafted; add one code listing |
| §5.3 sweep figure | to plot from `results.json` |
| Related work | add 1 to 2 2026 papers from a fresh search before submission |
