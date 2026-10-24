# Research proposal

**Title:** Risk-Gated Automated Remediation of Cloud Misconfigurations: Measuring
and Preventing Remediation-Induced Outages

**Candidate:** _[your name]_ · **Supervisor:** _[name]_ · **Date:** October 2026

---

## 1. Problem statement

Cloud security posture management (CSPM) is mature. Open-source rule packs, cloud-
native services and Infrastructure-as-Code (IaC) scanners all detect the common
misconfigurations: public object storage, internet-exposed management ports,
over-privileged identities, disabled audit trails. The operational bottleneck has
moved downstream — from *finding* misconfigurations to *fixing* them — because a
misconfiguration stays exploitable for as long as it takes a human to triage and
remediate it.

Automating that step is attractive and dangerous. The same change that closes an
exposed SSH port can lock out incident responders; making a public bucket private
can take a content-delivery site offline; revoking an over-broad IAM statement can
stop a nightly batch job. Existing automation either stops at advice (scanners
emit remediation text) or fixes everything unconditionally (policy engines apply
actions to whatever matches). Neither behaviour is grounded in a measured model of
*when a fix is safe to apply unattended*.

## 2. Aim

Design, implement and empirically evaluate a remediation pipeline that decides
**per finding** whether to fix automatically, request approval, or escalate to a
human — using an operational-risk estimate derived from observable cloud context
rather than from the finding's severity alone.

## 3. Objectives

1. Build a context-aware detector over a provider-neutral resource graph that
   models compensating controls and inter-resource dependencies. **(O1)**
2. Define and implement an operational-risk model over proposed changes, using
   only signals observable before the change (exposure, dependency fan-in,
   environment criticality, change class, change breadth). **(O2)**
3. Implement a graduated autonomy policy over that score — `auto` / `approve` /
   `manual` — with atomic execution, post-change verification and rollback. **(O3)**
4. Construct a reproducible, ground-truth-labelled corpus of scenarios that
   includes both safe-to-fix and outage-prone cases, with a structural separation
   between observable state and labels. **(O4)**
5. Measure, across arms, (a) detection precision/recall against an attribute-only
   baseline, (b) unsafe unattended changes and coverage for each autonomy policy,
   (c) the discriminative power of the risk score. **(O5)**
6. State the boundaries of the resulting evidence and specify the experiment that
   would extend it to real infrastructure. **(O6)**

## 4. Research questions

- **RQ1** Does modelling compensating controls and the dependency graph improve
  detection precision over attribute-only matching, without reducing recall?
- **RQ2** Can a pre-change risk score separate remediations that would cause an
  outage from those that would not?
- **RQ3** Does autonomy gating reduce unsafe unattended remediation, and what
  coverage does it cost?
- **RQ4** Is a structural policy floor (never auto-revoke a permission in
  production) preferable to tuning the score's threshold?
- **RQ5** Are applied remediations verifiable and reversible?

Full operationalisation, hypotheses and falsification criteria:
[03-research-questions.md](03-research-questions.md).

## 5. Method

Design-science research with a controlled, simulated evaluation. The artefact is
the pipeline. The evaluation is a three-arm comparison on a labelled corpus:
an ungated baseline, a risk-gated policy, and a risk-gated policy plus a
structural floor. Ground-truth impact labels live in the scenario fixtures and are
stripped before the system sees the graph, with the separation asserted by an
automated test — so the measured safety cannot be an artefact of the system
reading its own answer key.

## 6. Expected contributions

1. **Conceptual:** an explicit separation between detection *severity* and
   remediation *operational risk*, with a factor model over observable signals.
2. **Artefact:** an open, tested implementation of context-aware detection plus
   risk-gated remediation, including verification and rollback.
3. **Empirical:** a measured coverage/safety trade-off for three autonomy policies,
   and a demonstration that a structural policy floor matches a label-tuned
   threshold without requiring labels.
4. **Methodological:** a label-leakage-resistant evaluation protocol for
   remediation research, generalisable beyond this artefact.

## 7. Scope boundary

**In:** AWS resource semantics as modelled in a normalised graph; single-account
estates; rule-based detection with graph context; in-place remediation actions.

**Out:** multi-cloud, network-level enforcement (SCPs, firewalls), live-account
deployment, adversarial/red-team evaluation, detection of novel attack paths,
LLM-based remediation generation. Rationale and consequences in
[07-threat-model-and-scope.md](07-threat-model-and-scope.md).

## 8. Feasibility

The artefact is implemented and its results reproduced
([docs/generated/RESULTS.md](generated/RESULTS.md)); the remaining work is
external-validity measurement and writing. No cloud spend is required for the
reported results. A disposable AWS account is optional for the extension
experiment. Timeline: [09-timeline.md](09-timeline.md).
