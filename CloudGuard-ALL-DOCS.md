# CloudGuard - Complete Documentation Set
Cloud Misconfiguration Detection and Automated Remediation  
Final-year research project. Generated 2026-11-10.

This single file contains every document in the project, in reading order. Each part is separated by a horizontal rule and starts with its original filename.

## Contents
1. **README - project overview** — `README.md`
2. **START HERE - guided tour** — `docs/00-START-HERE.md`
3. **01 - Research proposal** — `docs/01-proposal.md`
4. **02 - Literature review** — `docs/02-literature-review.md`
5. **03 - Research questions** — `docs/03-research-questions.md`
6. **04 - Methodology** — `docs/04-methodology.md`
7. **05 - System design** — `docs/05-system-design.md`
8. **06 - Evaluation plan** — `docs/06-evaluation-plan.md`
9. **07 - Threat model and scope** — `docs/07-threat-model-and-scope.md`
10. **08 - Thesis outline** — `docs/08-thesis-outline.md`
11. **09 - 30-week timeline** — `docs/09-timeline.md`
12. **10 - Viva preparation** — `docs/10-viva-prep.md`
13. **11 - Ethics and legal** — `docs/11-ethics-and-legal.md`
14. **12 - Demo guide** — `docs/12-demo-guide.md`
15. **13 - Plain-English summary** — `docs/13-plain-english-summary.md`
16. **Generated results (reproducible)** — `docs/generated/RESULTS.md`
17. **Paper draft** — `paper/draft.md`


---

<!-- ===== PART 1: README.md ===== -->

# PART 1 — README - project overview

*Source file: `README.md`*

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


---

<!-- ===== PART 2: docs/00-START-HERE.md ===== -->

# PART 2 — START HERE - guided tour

*Source file: `docs/00-START-HERE.md`*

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


---

<!-- ===== PART 3: docs/01-proposal.md ===== -->

# PART 3 — 01 - Research proposal

*Source file: `docs/01-proposal.md`*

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

- **RQ1** Does modelling compensating controls improve detection precision over
  attribute-only matching, without reducing recall?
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


---

<!-- ===== PART 4: docs/02-literature-review.md ===== -->

# PART 4 — 02 - Literature review

*Source file: `docs/02-literature-review.md`*

# Literature review

## 0. How to read this chapter

Every citation below was retrieved from a primary source and carries a URL. Items
that are preprints, theses or vendor documentation are labelled as such — do not
silently upgrade them to "peer-reviewed" in your write-up. Two citations are
explicitly marked **unverified**; either drop them or cite them with the caveat
shown.

The chapter ends with the gap statement (§10). That is the section your examiner
will read first and press hardest on, so it must be precise: *what we searched,
what we found, and what we therefore cannot claim*.

## 1. Search method (reproducible)

- **Sources:** Google Scholar and general web search via a research assistant
  agent; publisher pages (IEEE, ACM, Springer), arXiv, and project repositories.
- **Window:** 2018–2026, with older work admitted where it defines a term.
- **Query families:** `cloud misconfiguration detection`, `infrastructure as code
  static analysis security`, `IaC security smells`, `automated remediation cloud
  security`, `self-healing infrastructure MAPE-K`, `configuration drift IaC`,
  `CSPM tool comparison`, `vulnerable IaC benchmark`.
- **Inclusion:** peer-reviewed paper, thesis, or primary technical documentation
  describing a detection or remediation mechanism, an empirical measurement, or
  a benchmark.
- **Exclusion:** vendor marketing without technical content, blog posts, items
  whose primary source could not be read.

**Limitation to state in your methodology chapter:** this is a structured but not
systematic review. It was not dual-screened and no inter-rater agreement was
computed. If your department expects a systematic review, either run one (PRISMA
flow, two screeners, κ) or describe this as a "structured narrative review" and
say so explicitly.

## 2. Theme A — Detecting misconfigurations in Infrastructure-as-Code

**Chiari, De Pascalis & Pradella (2022).** *Static Analysis of Infrastructure as
Code: a Survey.* ICSA-C 2022, pp. 218–225. DOI
[10.1109/ICSA-C54293.2022.00049](https://doi.org/10.1109/ICSA-C54293.2022.00049),
[arXiv:2206.10344](https://arxiv.org/abs/2206.10344).
Organises the IaC static-analysis literature by technique, defect category and
platform. Useful as the map of the field and for its observation that tool
coverage is uneven across providers.

**Rahman, Parnin & Williams (2019).** *The Seven Sins: Security Smells in
Infrastructure as Code Scripts.* ICSE 2019. DOI
[10.1109/ICSE.2019.00033](https://doi.org/10.1109/ICSE.2019.00033).
Defines seven IaC security smells (including hard-coded secrets) and validates a
detector (SLIC) on 15,232 scripts, reporting 21,201 smell occurrences; hard-coded
secrets persisted for a median of 20 months. **This is the empirical anchor for
"prevalence is high and remediation is slow"** — the motivating statistic for
automation.

**Verdet, Hamdaqa, Da Silva & Khomh (2025).** *Assessing the adoption of security
policies by developers in terraform across different cloud providers.* Empirical
Software Engineering 30(3), Article 74. DOI
[10.1007/s10664-024-10610-0](https://doi.org/10.1007/s10664-024-10610-0),
[full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC11868142/).
Static analysis of 812 GitHub projects: access-policy practices are the most
widely adopted, encryption-at-rest the most neglected. **Use this to justify
weighting your rule pack toward identity and encryption controls**, and to argue
that detection coverage should follow observed practice gaps rather than
convenience.

*Takeaway for this project:* the IaC-detection literature is mature on *finding*
problems and, notably, reports **no overall precision/recall figure for Terraform
scanners as a class**. Precision is therefore an open measurement, not a settled
one — which is what makes E1 worth running.

## 3. Theme B — Graph-based and identity-centric detection

**van Ede, Khasuntsev, Steen & Continella (2022).** *Detecting Anomalous
Misconfigurations in AWS Identity and Access Management Policies.* CCSW 2022,
pp. 63–74. DOI
[10.1145/3560810.3564264](https://doi.org/10.1145/3560810.3564264),
[record](https://research.utwente.nl/en/publications/detecting-anomalous-misconfigurations-in-aws-identity-and-access-/).
Models AWS permissions as a graph and detects anomalies across three enterprise
environments, reporting **3.7–6.4× more misconfigurations than rule-based systems
at slightly lower precision**.

This is the most important prior result for RQ1. It establishes the central
trade-off — *context buys recall at the cost of precision* — and it is the paper
your E1 result should be argued against: where they trade precision for recall,
this project claims a context model can *raise* precision at equal recall, because
the context used here (compensating controls, dependency graph) is
**disambiguating** rather than merely **broadening**.

**Kazdagli, Tiwari & Kumar (2024).** *CloudLens: Modeling and Detecting Cloud
Security Vulnerabilities.* **arXiv preprint** [2402.10985](https://arxiv.org/abs/2402.10985).
Models cloud IAM and uses planning to find multi-step attack paths, reporting
vulnerabilities in 14 real AWS configurations that the authors say industry tools
missed.
**Cite as a preprint.** It is relevant to "rule-based tools miss compositional
risk", and it is the natural home for future work on multi-step findings.

## 4. Theme C — Automated remediation and self-healing

**Gündüz, Hofer & Pahl (2026).** *Infrastructure as Code: A Rule Catalog for
Incident Self-Healing.* CLOSER 2026, Vol. 1, pp. 225–234. DOI
[10.5220/0014798000004039](https://doi.org/10.5220/0014798000004039).
Proposes 20 event–condition–action rules for an MAPE-K self-healing loop,
motivated explicitly by the gap between incident detection and slow manual
recovery.

**This is the closest prior work to this project, and the contrast must be stated
precisely:** they contribute a *rule catalogue* (which actions to take); this
project contributes an *admission-control layer* (whether an action may be taken
unattended, given operational context). The two are complementary and, in your
write-up, the catalogue is a legitimate source of candidate actions to gate.

**Toprani & Madisetti (2025).** *LLM Agentic Workflow for Automated Vulnerability
Detection and Remediation in Infrastructure-as-Code.* IEEE Access 13, pp.
69175–69181. DOI
[10.1109/ACCESS.2025.3560911](https://doi.org/10.1109/ACCESS.2025.3560911).
**Verification limit:** the publisher page yielded no readable text, so the
evaluation and reported performance could not be independently verified. Cite the
DOI as the record and do not quote performance figures from it.

*Takeaway:* remediation research is currently **generative** — catalogues of
actions, LLM workflows that propose patches. It is not **evaluative** — there is
no measured account of what happens when those actions are applied without a
human.

## 5. Theme D — The operational risk of automation itself

**Google SRE Workbook, "Operational Efficiency: Eliminating Toil"**
([sre.google/workbook/eliminating-toil](https://sre.google/workbook/eliminating-toil/)).
Authoritative practitioner guidance, **not peer-reviewed research**: automation can
trigger outages in the wrong circumstances, and its risk and cost must be assessed
rather than assumed. No publication year is stated on the page.

**Pohjola (2025).** *Mitigating configuration drift in infrastructure-as-code
systems.* MSc thesis, Aalto University.
[URN:NBN:fi:aalto-202505203880](https://urn.fi/URN:NBN:fi:aalto-202505203880).
Presents Driftless: field-level drift detection between IaC state and live
infrastructure, plus import of unmanaged resources. **A thesis, not a
peer-reviewed paper** — cite it as such. Relevant because drift explains why a fix
applied to live infrastructure can be reverted by the next pipeline run, which is
a real failure mode for the artefacts in Theme C.

*Takeaway:* the field *asserts* that automation is risky and *shows* that drift
undermines live fixes, but neither is operationalised into a decision rule. That
operationalisation is RQ2/RQ3.

## 6. Theme E — Tooling landscape (as of late 2025 / early 2026)

Compiled from vendor documentation and repositories; treat as a survey of
capability, not as academic evidence.

| Tool | Detection technique | Remediation | Licence / model |
|---|---|---|---|
| [Prowler](https://github.com/prowler-cloud/prowler) | Live AWS API checks; also IaC scanning | **Read-only connectors**; guided remediation, PR generation | Apache-2.0 CLI; Cloud SaaS from $99/account/mo |
| [ScoutSuite](https://github.com/nccgroup/ScoutSuite) | Point-in-time API assessment → HTML report | **None** | GPL-2.0 |
| [AWS Security Hub CSPM + Config](https://docs.aws.amazon.com/config/latest/developerguide/remediation.html) | Managed controls over Config rules | SSM Automation, **but only for non-service-linked rules** | Pay-per-use |
| [Cloud Custodian](https://github.com/cloud-custodian/cloud-custodian) | YAML policies over live APIs; also IaC | **Yes**, with dry-run | Apache-2.0 |
| [Checkov](https://github.com/bridgecrewio/checkov) | Static IaC, incl. Terraform plan JSON | Guidance only | Apache-2.0 |
| [tfsec](https://github.com/aquasecurity/tfsec) → [Trivy](https://github.com/aquasecurity/trivy) | Static IaC | Guidance only | MIT / Apache-2.0 |
| [Steampipe](https://github.com/turbot/steampipe) | SQL over live APIs + compliance mods | Custom, user-built | AGPL-3.0 core; mods Apache-2.0 |
| Wiz, Orca | Hybrid CSPM/CNAPP | Auto-remediation described; **workflow-dependent** | Proprietary |

**The gap this table demonstrates:** exactly one open-source tool (Cloud Custodian)
applies changes to live resources proactively, and its policy model is
*match → act* — there is no first-class notion of "this action is too risky to
apply unattended". AWS Config remediation is gated by a *rule type*, not by
change risk. This is the industrial form of the research gap.

## 7. Theme F — Benchmarks and corpora

| Corpus | Licence | Per-resource ground truth |
|---|---|---|
| [TerraGoat](https://github.com/bridgecrewio/terragoat) | Apache-2.0 | **Partial** — scanner-generated findings with resource addresses; not an independent oracle |
| [cfn-nag test templates](https://github.com/stelligent/cfn_nag/tree/master/spec/test_templates) | MIT | **Yes**, for cfn-nag's own rules; resource + rule level |
| [CloudGoat](https://github.com/RhinoSecurityLabs/cloudgoat) | BSD-3-Clause | No — scenario/attack-path level |
| [AWSGoat](https://github.com/ine-labs/AWSGoat) | MIT | No |
| [Kubernetes Goat](https://github.com/madhuakula/kubernetes-goat) | MIT | No |
| [OWASP WrongSecrets](https://github.com/OWASP/wrongsecrets) | AGPL-3.0 | Secret-detection only |
| [CloudFix-Bench / Sentinel-Mesh](https://github.com/hira299/sentinel-mesh) | MIT claimed | **Partial** — 105 hand-crafted AWS Terraform cases, case-level oracle; recent research artefact, treat with care |
| [TerraDS](https://zenodo.org/records/20339474) | Per-source-repo | No — 82,749 repos / ~2.5M resources of *real* Terraform, no labels |
| [flAWS](http://flaws.cloud/) | Not verified | No — hosted challenge, not an IaC corpus |

**Critical methodological point for your chapter:** none of these corpora carry
*remediation-impact* labels. Not one tells you "if you change this field, that
service breaks". That absence is precisely why this project had to construct its
own labelled corpus, and why §10's gap is about remediation rather than detection.
It is also why the corpus design decision — labels stripped by construction — is a
contribution rather than a convenience.

**Practical note:** TerraDS is the right instrument for the external-validity
extension. It gives you real Terraform at scale; you add labels by annotation.

## 8. Theme G — Standards to map findings onto

| Standard | Version found | Notes for your mapping |
|---|---|---|
| CIS AWS Foundations | **7.1.0** current on CIS's site | IDs are version-specific. `2.1.4` (S3 Block Public Access) was verified against **v5.0.0** only. AWS Security Hub supports v5.0.0 / 3.0.0 / 1.4.0 / 1.2.0 and recommends v5.0.0. **State which version you mapped to.** |
| NIST SP 800-53 | Rev. 5, Release **5.2.0** (Aug 2025) | Control IDs stable across releases: AC-3, AC-6, CM-6, SC-7, SC-13, SC-28, AU-2/6/9/12, CP-9, SI-4, IA-5. NIST warns mappings are not 1:1 equivalences. |
| NIST SP 800-190 | Final, Sept 2017 | Container/orchestration guidance; no later revision found. |
| CSA CCM | **v4.1**, 27 Jan 2026; 207 controls / 17 domains | Cite **domain** level (IAM, CCC, CEK, DSP, LOG, IVS, TVM). Individual v4.1 row IDs could not be independently verified — obtain them from the official machine-readable CCM before citing. |
| MITRE ATT&CK (Cloud) | Enterprise Cloud matrix, **v20**; use the IaaS view | Techniques used here: T1530, T1537, T1552.005, T1078.004, T1098.001, T1580. ATT&CK describes adversary behaviour, not compliance — keep the two mappings in separate columns. |
| OWASP Cloud-Native App Security Top 10 | **Interim**, last updated April 2022 | CNAS-1 (insecure config), CNAS-3 (authn/authz), CNAS-5 (secrets), CNAS-6 (network). Do not present as a finalised standard. |
| OWASP Top 10 CI/CD Security Risks | Project page, no numbered release | CICD-SEC-1…10, e.g. -6 credential hygiene, -7 insecure system configuration. |

**Mapping hygiene rule:** one finding, one primary control, in one named standard
version, plus optional secondary mappings. A finding mapped to seven standards
looks thorough and is unusable.

## 9. Environment and format constraints

**LocalStack** — the obvious local testbed, with limits that matter:
AWS **Config is mocked** (38 of 102 operations; it does not record configuration
changes to service resources), so the real Security Hub → Config finding flow
**cannot be reproduced locally**. IAM implements 150 of 180 operations and runs as
root by default unless configured; **CloudTrail** (17/60 operations) is on the
Ultimate plan; **Security Hub is not listed** in the service catalogue consulted.
Plans: Hobby free for non-commercial use, ~30+ services; Base ~$39/mo annual,
~55+; Ultimate ~$89/mo annual, ~110+. LocalStack announced (Dec 2025) a unified
image from March 2026 with plan-based access, and the GitHub repository is
archived/read-only.
→ **Consequence for this project:** a local simulation with a normalised resource
model is not a shortcut, it is the only way to get a *reproducible* result without
paid, live accounts. Say this explicitly; it converts a limitation into a
justified design decision.

**Terraform plan JSON** — `terraform show -json <planfile>` is a versioned
machine-readable interface: it carries `format_version`; minor versions are
backward-compatible and additive; parsers should ignore unknown properties and
reject unsupported major versions. Plans and state can contain secrets even when
values are marked `sensitive`, so plan artefacts must be handled as sensitive.

## 10. Synthesis: the gap

What the literature establishes:

1. Misconfiguration is **prevalent and long-lived** (Rahman 2019: median 20 months
   for hard-coded secrets; Verdet 2025: 812 projects, uneven adoption).
2. Detection has **moved from attribute matching to graph and planning models**,
   with a measured recall/precision trade-off (van Ede 2022; Kazdagli 2024).
3. Remediation research is **generative**, producing rule catalogues and LLM
   workflows that propose actions (Gündüz 2026; Toprani 2025).
4. Automation risk is **asserted** by practitioners and drift is **shown** to
   undermine live fixes (Google SRE; Pohjola 2025).
5. No existing corpus carries **remediation-impact labels** (§7).

What it does not establish, and what we therefore **did not find** in the course
of this review:

- No peer-reviewed study quantifying the rate at which **automatically applied**
  cloud remediations cause service disruption.
- No evaluation of **rollback correctness** for automated remediation.
- No operationalised **admission-control model** deciding whether a specific
  change may be applied unattended; the closest artefact gates on rule type
  (AWS Config) or asks a human after the fact.
- No evidence in the verified set that a **risk score computed before the change**
  can predict post-change impact.

> **Wording discipline.** Write "we did not find published evidence of X in our
> search" — not "no such work exists". The second claim is unprovable and an
> examiner will ask how you know.

## 11. Positioning of this work

| | Detection | Remediation | Safety gating | Measured impact labels |
|---|---|---|---|---|
| Prowler / Checkov / ScoutSuite | yes | no | — | — |
| Cloud Custodian | yes | **yes** | no (match → act) | — |
| AWS Config remediation | yes | yes | rule-type gated | — |
| van Ede et al. 2022 | yes (graph) | no | — | — |
| Gündüz et al. 2026 | via MAPE-K | yes (catalogue) | no | — |
| Toprani & Madisetti 2025 | yes (LLM) | yes (LLM) | no | — |
| **This work** | yes (**context-aware**) | yes | **yes (risk-scored, 3 levels)** | **yes (structural separation)** |

## 12. Citation-hygiene checklist

- [ ] Every citation has a DOI or a stable URL you personally opened.
- [ ] Preprints labelled *(preprint)*; theses labelled *(thesis)*; vendor docs
      labelled *(documentation)*.
- [ ] Nothing from Toprani & Madisetti is quoted as a performance figure.
- [ ] CIS control IDs carry the benchmark version.
- [ ] CSA CCM cited at domain level, or row IDs sourced from the official CCM.
- [ ] OWASP Cloud-Native Top 10 described as interim.
- [ ] The word "systematic" does not appear unless you ran a dual-screened review.

## 13. Reference list

Chiari, M., De Pascalis, M., & Pradella, M. (2022). Static analysis of
infrastructure as code: A survey. *ICSA-C 2022*, 218–225.
https://doi.org/10.1109/ICSA-C54293.2022.00049

Gündüz, N. G., Hofer, F., & Pahl, C. (2026). Infrastructure as code: A rule
catalog for incident self-healing. *CLOSER 2026*, 225–234.
https://doi.org/10.5220/0014798000004039

Kazdagli, M., Tiwari, M., & Kumar, A. (2024). CloudLens: Modeling and detecting
cloud security vulnerabilities. *arXiv preprint* 2402.10985.
https://doi.org/10.48550/arXiv.2402.10985

Pohjola, O. (2025). *Mitigating configuration drift in infrastructure-as-code
systems* [Master's thesis, Aalto University]. https://urn.fi/URN:NBN:fi:aalto-202505203880

Rahman, A., Parnin, C., & Williams, L. (2019). The seven sins: Security smells in
infrastructure as code scripts. *ICSE 2019*. https://doi.org/10.1109/ICSE.2019.00033

Toprani, D., & Madisetti, V. K. (2025). LLM agentic workflow for automated
vulnerability detection and remediation in infrastructure-as-code. *IEEE Access,
13*, 69175–69181. https://doi.org/10.1109/ACCESS.2025.3560911

van Ede, T., Khasuntsev, N., Steen, B., & Continella, A. (2022). Detecting
anomalous misconfigurations in AWS identity and access management policies.
*CCSW 2022*, 63–74. https://doi.org/10.1145/3560810.3564264

Verdet, A., Hamdaqa, M., Da Silva, L., & Khomh, F. (2025). Assessing the adoption
of security policies by developers in terraform across different cloud providers.
*Empirical Software Engineering, 30*(3), Article 74.
https://doi.org/10.1007/s10664-024-10610-0

Challoner, D., et al. Operational efficiency: Eliminating toil. In *Site
Reliability Engineering Workbook* (Google, online).
https://sre.google/workbook/eliminating-toil/


---

<!-- ===== PART 5: docs/03-research-questions.md ===== -->

# PART 5 — 03 - Research questions

*Source file: `docs/03-research-questions.md`*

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


---

<!-- ===== PART 6: docs/04-methodology.md ===== -->

# PART 6 — 04 - Methodology

*Source file: `docs/04-methodology.md`*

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


---

<!-- ===== PART 7: docs/05-system-design.md ===== -->

# PART 7 — 05 - System design

*Source file: `docs/05-system-design.md`*

# System design

## 1. Architecture

```
                    ┌──────────────────────────────┐
  Terraform plan    │        Adapters (future)     │   Normalised
  AWS Describe* ───▶│  fixture │ aws │ tf-plan     │──▶ CloudGraph
  static JSON       └──────────────────────────────┘   (resources + edges)
                                                             │
                        ┌────────────────────────────────────┼────────────────┐
                        ▼                                    ▼                │
              ┌──────────────────┐               ┌─────────────────────┐     │
              │  Detection       │               │  Risk model         │     │
              │  engine.py       │               │  remediation.py     │     │
              │  26 YAML rules   │               │  observable signals │     │
              │  sandboxed DSL   │               │  → score ∈ [0,1]    │     │
              └────────┬─────────┘               └──────────┬──────────┘     │
                       │ Finding                            │                │
                       └──────────────┬─────────────────────┘                │
                                      ▼                                      │
                          ┌───────────────────────┐                          │
                          │  Planner              │  Finding + actions       │
                          │  → Plan(risk, gate)   │  → auto / approve / manual
                          └───────────┬───────────┘                          │
                                      ▼                                      │
                          ┌───────────────────────┐       snapshot ──────────┘
                          │  Executor             │
                          │  apply → verify → rollback
                          └───────────┬───────────┘
                                      ▼
                          ┌───────────────────────┐
                          │  Evaluator (harness)  │  holds the impact labels
                          └───────────────────────┘
```

**The arrow that matters:** the evaluator is the only component that holds impact
labels, and it sits *outside* the pipeline. Nothing inside the dashed boundary can
read the answer key.

## 2. Data model

`Resource` is deliberately dull: `id`, `type`, `properties` (nested dict), `tags`,
`provider`, `region`. `CloudGraph` adds a reverse-reference index built from a
`references` list in properties.

Two consequences worth defending in a viva:

1. **No live SDK objects cross the boundary.** Policy conditions read plain dicts,
   which makes evaluation side-effect free and testable without credentials or
   network.
2. **The graph is the only source of context.** `fan_in`, `dependents`,
   `blast_radius` and `exposed` are all derived from the normalised graph, not from
   special-cased per-service logic. That is what keeps the risk model
   provider-neutral.

`fan_in(r)` — the number of resources that reference `r` — is the single most
predictive factor in the results, and it falls out of the model for free.

## 3. The policy language

Rules are **data**, not code:

```yaml
- id: CG-S3-001
  condition: >-
    r.properties.acl in ["public-read", "public-read-write", "website"]
    and not public_access_block_enabled(r.properties.public_access_block)
  naive_condition: r.properties.acl in ["public-read", "public-read-write", "website"]
```

### Why a custom DSL instead of Python functions or `eval`?

Because a misconfiguration scanner runs with cloud credentials, and rules are
attacker-writable data in any realistic deployment. `eval` on a rule file is remote
code execution waiting to happen. `cloudguard/policy.py` therefore parses with
`ast` and interprets a whitelisted subset:

- no comprehensions, lambdas, imports, `getattr`, dunder access, keyword arguments;
- attribute access (`r.properties.acl`) is **dict-key lookup only**, never
  `getattr` — so it cannot reach Python internals;
- every call is validated against a fixed whitelist **at rule-load time**, not at
  evaluation time, so a hostile rule fails loudly before it can run.

That last point was not true in the first draft: calls were validated at
evaluation. Two tests (`test_rejects_call_to_unknown_function`,
`test_rejects_indirect_call`) caught it, and the check moved into
`compile_expression`. Keep that story — it is a concrete example of the test suite
finding a security defect, which is exactly what an examiner wants to hear.

### Why `naive_condition`?

To make the baseline arm auditable. The ablation is not "our tool vs another
tool"; it is the *same rule* with and without context. A reviewer can diff the two
lines and see exactly what context bought.

## 4. Detection

`Engine.scan_resource` builds a context per resource and evaluates every rule whose
`applies_to` matches. Findings carry: rule id, severity, resource, evidence
(declared paths), standards mappings, rationale, and the remediation spec.

Severity is used **only** for ordering and triage. It is never an input to the
risk model. That separation is the conceptual core of the project.

### Rule pack composition (26 rules across 10 AWS services)

| Change class | Count | Examples |
|---|---|---|
| `config` (in-place, reversible) | 11 | PAB enable, encryption default, IMDSv2, key rotation |
| `permission` (revokes a live grant) | 8 | public ACL, wildcard policy/trust, SG ingress, EKS CIDR |
| `destructive` | 0 | (no rule in this pack deletes data) |
| **advisory** (deliberately not automatable) | 7 | versioning, access logging, egress, RDS encryption at rest, plaintext secret, flow logs, SNS encryption |

The seven advisory findings are a result in themselves: **26% of a realistic rule
pack cannot be safely automated**, because the fix is a data migration (RDS
encryption), a human choice of destination (access logging, flow logs), a secret
rotation (Lambda env var), or a cost decision (versioning). Any system claiming
100% automation coverage is either wrong or dangerous.

## 5. The risk model

```
risk = min(1,  0.25·exposure + 0.20·min(fan_in/3, 1) + 0.20·criticality
              + 0.20·change_class + 0.10·min(actions/3, 1))
```

| Factor | Range | Rationale |
|---|---|---|
| **exposure** | 0 / 0.25 | An internet-reachable resource has users depending on that reachability right now |
| **fan_in** | 0–0.20 | Saturating at 3 dependents; direct evidence that something reads this resource |
| **criticality** | 0 / 0.10 / 0.20 | `env=prod` → 1.0, `staging` → 0.5, `data_classification ∈ {pii, confidential, secret}` → 1.0 |
| **change_class** | 0 / 0.12 / 0.20 | `config` 0.0, `permission` 0.6, `destructive` 1.0 — a weight, not a class |
| **breadth** | 0–0.10 | Saturating at 3 actions; more simultaneous changes, more ways to be wrong |

Autonomy bands, fixed a priori: `auto` < 0.45 ≤ `approve` < 0.68 ≤ `manual`.

### Worked examples (from actual runs)

| Change | exposure | fan_in | crit. | class | breadth | total | gate |
|---|---|---|---|---|---|---|---|
| Public ACL, dev, no dependents | 0.25 | 0 | 0 | 0.12 | 0.0333 | **0.403** | auto |
| Public ACL, prod, 1 dependent (CDN) | 0.25 | 0.0667 | 0.20 | 0.12 | 0.0333 | **0.670** | approve |
| Enable PAB, prod, 1 dependent | 0.25 | 0.0667 | 0.20 | 0 | 0.0333 | **0.550** | approve |
| Wildcard policy, prod, 2 dependents | 0 | 0.1333 | 0.20 | 0.12 | 0.0333 | **0.487** | approve |
| Wildcard policy, prod, **1** dependent | 0 | 0.0667 | 0.20 | 0.12 | 0.0333 | **0.420** | auto (v1) → **approve (v2)** |
| SSH open, prod bastion, 3 dependents | 0.25 | 0.20 | 0.20 | 0.12 | 0.0333 | **0.803** | manual |
| EKS public endpoint, prod, 2 dependents | 0.25 | 0.1333 | 0.20 | 0.12 | 0.0333 | **0.737** | manual |

Row 5 is the case that motivated the v2 floor: `fan_in` saturation means a single
dependent is enough to fall below the auto threshold, and a production IAM policy
with exactly one consumer is the *normal* shape of an IAM policy. The floor fixes
the class of the problem rather than the instance of it.

## 6. Actions

Four atomic kinds: `set_attribute`, `delete_attribute`, `add_list_items`,
`remove_list_items` (the last taking a predicate expression, reusing the DSL).

Paths are **document-relative** (`properties.acl`, `tags.env`) and resolved onto
the right sub-container by `_resolve()`. This is worth a sentence in the thesis:
the first implementation applied `properties.acl` inside `res.properties`, silently
creating `properties.properties.acl`. Every change reported success while changing
nothing, and verification (correctly) failed. The bug was caught by
`test_path_is_resolved_against_resource_root`. It is a good illustration of why
verification-by-re-scan is not optional: a `return True` would have hidden it.

## 7. Execution, verification, rollback

- **Atomic per resource:** all actions for a plan apply to a cloned `Resource`;
  any exception restores the snapshot and reports failure.
- **Verify by re-scan:** the triggering rule must no longer fire, *and* no new
  finding may appear on that resource. Verification is a config invariant, not an
  availability check (see `03-research-questions.md`, RQ5).
- **Rollback:** the pre-change snapshot is retained on the result; restoring it is
  tested.
- **Dry run:** plans are computed and rendered without persisting, which is what
  the CLI defaults to for the `--dry-run` demo.

## 8. Design decisions and alternatives rejected

| Decision | Alternative rejected | Why |
|---|---|---|
| YAML rules + sandboxed DSL | Python rule functions | Rules are untrusted data; `eval` is RCE |
| Normalised graph + fixture adapter | Live `boto3` against a real account | No paid accounts, no reproducibility, no safe repeatability |
| Declared impact labels in fixtures | AWS Fault Injection Service on live infra | Cost, safety, time; kept as the extension experiment |
| Hand-weighted risk sum | Learned classifier | 10 labels cannot train anything; interpretability matters more than fit |
| Three autonomy bands | Binary auto/not-auto | Maps to real change-management (CAB approval) and yields the RQ3 trade-off curve |
| Structural floor (v2) | Threshold tuning only | Tuning needs labels you will not have in production (RQ4) |
| Severity excluded from risk | `risk = f(severity, context)` | Severity answers "how bad is the hole?", risk answers "how dangerous is the fix?" — conflating them is the failure mode being studied |
| Advisory rules left advisory | Force a remediation for all 26 | 7/26 are genuinely not safely automatable; pretending otherwise would invalidate the safety claim |

## 9. Complexity

Scanning is `O(R · r_t)` where `r_t` is the number of rules matching a resource
type (≈2–6 here); graph rebuild is `O(R + E)`. Risk scoring is `O(1)` per plan
except `is_exposed`, which is `O(ingress rules)`. The AUROC in the harness is
`O(n²)` over 24 plans — irrelevant at this scale. Nothing here needs optimisation;
say so rather than inventing a performance section.

## 10. What is deliberately absent

Live AWS adapter, Terraform-plan ingestion, multi-cloud, a web UI, persistence,
scheduling, approval workflow integration (Slack/ServiceNow), SCP/guardrail
enforcement. Each is listed as future work with a rationale in
`08-thesis-outline.md`. An examiner will ask "why no live AWS?" — the answer is in
§8 row 2 and §External validity of `06-evaluation-plan.md`, and it should be a
confident answer, not an apology.


---

<!-- ===== PART 8: docs/06-evaluation-plan.md ===== -->

# PART 8 — 06 - Evaluation plan

*Source file: `docs/06-evaluation-plan.md`*

# Evaluation plan

## 1. What has been measured

Everything in `docs/generated/RESULTS.md`, reproduced by `python3 eval/harness.py`.

| Experiment | Question | Instrument | Headline |
|---|---|---|---|
| E1 | Is context worth it for detection? | 2 arms × 33 labelled findings | precision 0.868 → 1.000, recall 1.000 |
| E2 | Does gating reduce unsafe fixes? | 3 arms × 24 plans | 10 → 2 → 0 unsafe; 100% → 58.3% coverage |
| E3 | Is the risk score informative? | AUROC + 21-point sweep + 4 operating points | AUROC 1.0; floor ≡ tuned threshold |

## 2. What has **not** been measured (and is therefore not claimed)

1. Field precision or recall on real accounts.
2. Correlation between declared failure modes and observed outages.
3. Operator acceptance of a 58% automation rate.
4. Weight sensitivity (only the threshold was swept).
5. Cost, latency, or throughput.
6. Multi-cloud behaviour.

Listing these is part of the contribution. Each is either the extension
experiment (§4) or explicitly out of scope (`07-threat-model-and-scope.md`).

## 3. Analysis plan for the write-up

For each RQ, report in this order: **counts first, rates second, interval or
caveat third**. Example:

> Of 24 plannable changes, the ungated arm applied all 24 and 10 caused a declared
> failure. The gated arm applied 16, of which 2 caused a failure. With n = 10
> positives these counts support a directional claim, not a point estimate.

Do not add significance tests at this n. Do not report a rate without the count.

## 4. External validity: the extension experiment

This is the work that would turn a demonstration into evidence. Do it in this
order; each stage is independently publishable and independently abandonable.

### Stage 1 — Does the rule pack survive real IaC? (days, no cloud cost)

**Instrument:** [TerraDS](https://zenodo.org/records/20339474) — Terraform from
82,749 repositories, ~2.5M resources, metadata only, no vulnerability labels.
**Method:** sample 30 repositories stratified by provider and size; render each to
Terraform plan JSON (`terraform init -backend=false && terraform plan -out=tfplan
&& terraform show -json tfplan`); run the rule pack; **hand-annotate 100 findings**
as TP/FP.

**What it tests:** whether the compensating-control logic holds on real
configurations, which is the single biggest threat to RQ1.

**Deliverable:** precision on real IaC; a table of the false positives you find and
the rule change each implies. Expect to find some — that is the result, not a
failure. Report rule revisions as an artefact contribution.

**Cost/risk:** `terraform plan` on arbitrary repos can attempt provider
authentication and can be slow. Use `-refresh=false`, pin providers, run in a
container with no credentials. Time-box: any repo that fails to plan is excluded
and counted.

### Stage 2 — Do the labels predict real breakage? (weeks, small cloud spend)

**Instrument:** a disposable AWS account, one scenario re-created with Terraform
(`s2_prod_cdn_bucket` is the best first target: cheap, and the failure is dramatic
and unambiguous).
**Method:** create the bucket + CDN, make the remediation change, observe. Use
**AWS Fault Injection Service** or plain observation for the availability signal.

**What it tests:** construct validity — does "declared failure mode" match
"observed outage"?

**Deliverable:** an agreement table, declared vs. observed, per scenario. If all
four agree, that is a meaningful (if small) validation. If any disagree, you have
found a defect in the labelling method, which is a more interesting paper.

**Safety:** dedicated account, budget alarm, no production data, tear down with
`terraform destroy` in the same session. See `11-ethics-and-legal.md`.

### Stage 3 — Do operators accept the gate? (optional, no cloud cost)

**Method:** 8–12 participants with cloud experience, given 10 plans and asked to
choose auto/approve/manual, blind to the model's decision. Compute Cohen's κ
between model and humans.

**What it tests:** whether the autonomy bands match expert intuition. κ > 0.6
would be a strong result; κ < 0.2 means the model encodes something operators do
not recognise, which is worth knowing before deployment.

**Deliverable:** confusion matrix + κ. Cheap, high-value, and it makes the thesis
about humans rather than only about code.

### Stage 4 — Comparative baseline against a real tool (days, no cloud cost)

Run [Prowler](https://github.com/prowler-cloud/prowler) or
[Checkov](https://github.com/bridgecrewio/checkov) against the corpus and compare
finding counts and overlap with your pack. You will not beat them on coverage —
that is not the claim. The claim is that they stop at advice. **Frame it that
way:** "same findings, plus a decision about whether each may be applied
unattended."

## 5. Rule-pack quality assurance (before Stage 1)

Run these as a checklist and put the results in an appendix:

- [ ] Every rule has ≥1 positive case in the corpus (`test_every_rule_has_a_positive_case` — add it).
- [ ] Every context-aware rule has a `naive_condition` and a negative case
      (`Engine.lint()` returns `[]`).
- [ ] No rule fires on the four compliant controls in `s6`.
- [ ] Each actionable rule's remediation, applied in isolation, makes its own
      finding disappear (verification rate 100% — covered).
- [ ] Each remediation is applied to a clone and rolled back; state is byte-identical
      (`test_rollback_restores_state`).
- [ ] No rule condition contains a raw IP, account id, or ARN — rules must be
      parameter-free (a quick grep; add a test).

## 6. Statistical honesty checklist

- [ ] Counts accompany every rate.
- [ ] No p-values at n = 10.
- [ ] AUROC presented with n₊ and n₋, and with the caveat that the corpus was
      designed around the score's factors.
- [ ] "Not found in our search" never becomes "does not exist".
- [ ] Every reported number is regenerable by one command.
- [ ] Any number you cannot regenerate is deleted, not footnoted.

## 7. If you have limited time

Priority order, if the deadline closes in:

1. **Write-up of the measured results** (E1–E3). Already done — do not break it.
2. **Stage 1**, at a reduced sample (10 repos, 40 annotated findings). One
   afternoon, and it directly addresses the strongest objection to RQ1.
3. **Stage 4** (comparative baseline). One afternoon, and it makes the
   positioning defensible.
4. Stage 3. Nice, but a viva can survive without it.
5. Stage 2. Best evidence, but the most time and the most risk. Cut first.


---

<!-- ===== PART 9: docs/07-threat-model-and-scope.md ===== -->

# PART 9 — 07 - Threat model and scope

*Source file: `docs/07-threat-model-and-scope.md`*

# Threat model and scope

There are **two** threat models in this project and students usually conflate
them. Keep them separate in the thesis; examiners notice.

- **TM-A**: the threats that cloud *misconfigurations* enable. This justifies the
  rule pack and the standards mappings.
- **TM-B**: the threats that a *remediation system* creates by existing. This
  justifies the sandboxed DSL, the gating, the snapshot/rollback design, and the
  advisory rules.

---

## TM-A — Threats enabled by misconfiguration

**Attacker model.** Unauthenticated internet attacker; authenticated low-privilege
insider or leaked credential; supply-chain compromise of a pipeline identity.
Adversary capability assumed: can reach any internet-exposed endpoint, can call
any AWS API with a stolen credential, cannot break cryptography.

| Asset | Threat | Misconfigurations that enable it | ATT&CK |
|---|---|---|---|
| Object data | Read/exfiltrate bucket contents | public ACL, wildcard bucket policy, PAB disabled | [T1530](https://attack.mitre.org/techniques/T1530/) |
| Object data | Copy to attacker-controlled account | wildcard principal with `s3:*` grants | [T1537](https://attack.mitre.org/techniques/T1537/) |
| Compute credentials | Steal instance role via SSRF | IMDSv1 permitted | [T1552.005](https://attack.mitre.org/techniques/T1552/005/) |
| Management plane | Initial access | 22/3389 open to `0.0.0.0/0`; all-ports rule | [T1078.004](https://attack.mitre.org/techniques/T1078/004/) |
| Identity | Privilege escalation | `Action:*` on `Resource:*`; wildcard trust policy | [T1098.001](https://attack.mitre.org/techniques/T1098/001/) |
| Database | Direct attack surface | publicly accessible RDS | [T1078.004](https://attack.mitre.org/techniques/T1078/004/) |
| Detection | Evade audit | CloudTrail single-region / not logging / validation off | [T1580](https://attack.mitre.org/techniques/T1580/) |
| Data at rest | Offline disclosure | unencrypted RDS/SNS/KMS without rotation | — |
| Recovery | Destructive attack | no backups, no versioning | — |

**Explicitly not covered by TM-A:**

- Multi-step attack paths (CloudLens-style planning). This is the largest
  acknowledged gap; a set of individually-fine configurations can compose into an
  exploitable path.
- Application-layer vulnerabilities behind an exposed service.
- Credential leakage outside cloud configuration (code, CI variables).
- Organisational/insider abuse with legitimate full privileges.

## TM-B — Threats created by the remediation system

This is the one your project is actually about, and it is usually missing from
student theses.

| Threat | Mechanism | Control in this design |
|---|---|---|
| **Remediation-induced outage** | Fix applied to a load-bearing resource | Risk score + autonomy gating (RQ2/RQ3); measured: 10 → 0 |
| **Irreversible change** | Action destroys data or state | `destructive` change class carries the maximum weight; no destructive rule in the pack |
| **Silent no-op** | Action reports success but changes nothing | Verify-by-re-scan; found a real instance of this in development (§6 of `05-system-design.md`) |
| **False confidence** | Fix removes the finding but the service is broken | Documented gap: verification is config-level, not availability-level |
| **Rule-file RCE** | Scanner executes attacker-supplied rule code with cloud credentials | Sandboxed AST interpreter, whitelist validated at load time |
| **Privilege escalation via the fixer** | Remediation role needs broad write permissions | Not solved in this prototype — discussed as future work; in production use per-service scoped roles and SCP guardrails |
| **Drift reversion** | Live fix reverted by the next pipeline run | Not solved (Pohjola 2025 is the reference); motivates the IaC-rooted remediation future work |
| **Alert fatigue → disablement** | Too many findings, operators turn the tool off | Compensating-control suppression + subsumption (measured: 5 FP removed) |
| **Audit gap** | Automated change with no record of who/why | Snapshot + change record per applied action; approval trail is future work |

**Out of TM-B scope:** compromise of the remediation host itself (assume the
scanner's own credentials are not stolen), insider abuse of the approval workflow,
supply-chain attack on the rule pack's distribution.

---

## Scope boundary

### In scope

- AWS resource semantics, modelled in a provider-neutral graph (S3, EC2/SG, RDS,
  IAM, KMS, CloudTrail, EKS, Lambda, CloudWatch Logs, SNS, VPC).
- Single-account estates; single region plus global resources.
- Rule-based detection with graph context and compensating-control awareness.
- Atomic, in-place remediation actions with snapshot, verification, rollback.
- Three-level autonomy: `auto` / `approve` / `manual`.
- Evaluation on a labelled synthetic corpus, with the label-leakage boundary
  enforced in code and tests.

### Out of scope (with the reason, because you will be asked)

| Excluded | Why | Cost of exclusion |
|---|---|---|
| Multi-cloud (Azure/GCP) | Doubles the rule pack and the semantics for no new research claim | Generality untested |
| Live AWS deployment | Cost, safety, reproducibility; LocalStack cannot emulate Config/Security Hub faithfully | External validity gap (see `06-evaluation-plan.md` §4) |
| Network-layer enforcement (SCPs, NACLs, firewalls) | Different control plane, different failure modes | Preventive controls unaddressed |
| Multi-step attack-path detection | A research project on its own (CloudLens) | Compositional risk unaddressed |
| LLM-generated remediation | Evaluated prior work is thin (one IEEE Access paper whose evaluation could not be verified) | Fix quality limited to declared actions |
| User study of operator trust | Needs ethics approval and participants | Acceptance of the gate untested |
| Performance/cost benchmarking | Not the research question; the workload is trivially small | — |

### Scope creep alarm

If during the project you find yourself doing any of these, stop and ask your
supervisor whether it is worth the write-up cost:

- adding a second cloud "for completeness";
- building a UI;
- adding authentication to the CLI;
- chasing a perfect AUROC with a learned model;
- implementing a live AWS adapter before Stage 1/4 of the evaluation plan.

None of these produce a claim. The write-up is the deliverable.

---

## Assumptions register

Write these down and defend them; every one is load-bearing.

1. **A1** The normalised graph faithfully represents the provider's configuration
   for the attributes used. (Fixture adapter: true by construction. Live adapter:
   an untested assumption — this is why no live claims are made.)
2. **A2** Tag-based criticality (`env`, `data_classification`) is present and
   trustworthy. In real accounts it frequently is not; a missing tag silently
   lowers risk to the non-production band. **This is a real weakness** and should
   be in the limitations chapter, with the mitigation "treat untagged as prod".
3. **A3** Dependencies can be recovered from an explicit `references` relation.
   In reality they must be inferred (traffic, IAM grants, DNS), which is harder.
4. **A4** A finding's remediation is derivable from the finding alone. False for
   the seven advisory rules, which is precisely why they are advisory.
5. **A5** Concurrent remediation of independent findings does not interact. Not
   proven; the harness applies plans in descending risk order and verification is
   per-resource.


---

<!-- ===== PART 10: docs/08-thesis-outline.md ===== -->

# PART 10 — 08 - Thesis outline

*Source file: `docs/08-thesis-outline.md`*

# Thesis outline

Assumed: ~15,000–20,000 words of body text (adjust to your regulations). The
budget below is a suggested allocation; the *ordering* matters more than the
exact counts.

**Working title:** Risk-Gated Automated Remediation of Cloud Misconfigurations:
Measuring and Preventing Remediation-Induced Outages

---

## Chapter 1 — Introduction (~1,500 words)

1.1 Context: misconfiguration is prevalent and long-lived (Rahman 2019: median 20
months for hard-coded secrets; Verdet 2025: 812 projects, uneven policy adoption).
1.2 The shift from detection to remediation as the bottleneck.
1.3 The problem: automation without admission control causes outages (Google SRE;
   Cloud Custodian's match→act model; AWS Config's rule-type gating).
1.4 Aim, objectives (O1–O6), and scope boundary in one paragraph.
1.5 Contributions (four, as in the proposal).
1.6 Thesis structure.

**Figure 1.1** — the detection→remediation pipeline with the decision point
highlighted. Reuse the ASCII diagram from `05-system-design.md` redrawn properly.

**Do not** open with "cloud computing has revolutionised…". Open with the
measurement: a misconfiguration survives for months because the fix is manual.

---

## Chapter 2 — Literature review (~3,500 words)

Source material: `02-literature-review.md`, restructured into themes.

2.1 Search method and its limits (state it is a structured narrative review).
2.2 Detecting misconfiguration in IaC (Chiari 2022; Rahman 2019; Verdet 2025).
2.3 Graph- and identity-centric detection (van Ede 2022; Kazdagli 2024 *preprint*).
2.4 Automated remediation and self-healing (Gündüz 2026; Toprani 2025 *with the
    verification caveat*; Pohjola 2025 *thesis*).
2.5 The operational risk of automation (Google SRE; AWS Config remediation limits).
2.6 Tooling landscape — **Table 2.1** (from §6 of the review).
2.7 Benchmarks and corpora — **Table 2.2**, with the key observation that none
    carries remediation-impact labels.
2.8 Standards — **Table 2.3**, with CIS version pinning made explicit.
2.9 Synthesis: the gap. End the chapter with the gap in four numbered sentences,
    matching §10 of the review.

**Where marks are won:** §2.9 and the sentence "we did not find published evidence
of X". Where they are lost: describing tools without saying what they cannot do.

---

## Chapter 3 — Research questions and design (~1,200 words)

3.1 RQ1–RQ5 with hypotheses and falsification criteria (from
    `03-research-questions.md`). **Table 3.1** — RQ / measure / instrument /
    falsified-if. This table is the single most useful page in the thesis.
3.2 Design-science framing and why a controlled simulation.
3.3 Unit of analysis (the remediation plan) and why.

---

## Chapter 4 — System design and implementation (~4,000 words)

4.1 Architecture — **Figure 4.1** (the pipeline, with the evaluator outside the
    boundary).
4.2 Resource model and dependency graph; why `fan_in` is the key derived signal.
4.3 The policy language — why a sandboxed DSL rather than `eval`; the whitelist;
    **the story of the two tests that moved validation from eval-time to
    load-time**. Reviewers love this.
4.4 Detection engine and rule pack composition — **Table 4.1** (26 rules by change
    class, 7 advisory).
4.5 Risk model — **Table 4.2** (factors, weights, rationale) + worked examples
    table from §5 of the design doc. Justify each weight in one sentence.
4.6 Autonomy policy — bands, the `approve` semantics, and the v2 floor.
4.7 Execution, verification, rollback. Include the document-relative-path bug and
    why verify-by-re-scan caught it.
4.8 Implementation notes: Python 3.12, one dependency (PyYAML), 72 tests.

**Figure 4.2** — a risk decomposition bar chart for the seven worked examples.
Cheap to produce from `results.json`; makes the model legible in one glance.

---

## Chapter 5 — Evaluation methodology (~1,800 words)

5.1 Corpus design: six scenarios, four design principles, **Table 5.1**.
5.2 The label-leakage boundary — the `.jsonc` snippet, the stripping rule, and the
    test that enforces it. Frame as a methodological contribution.
5.3 E1/E2/E3 designs (factors, held-constant, dependent variables).
5.4 Metrics and why not a composite score.
5.5 Threshold provenance: fixed a priori, then swept as sensitivity analysis.
5.6 Threats to validity: construct (the big one), internal, external, conclusion.
5.7 Reproducibility protocol.

---

## Chapter 6 — Results (~2,500 words)

6.1 E1 — **Table 6.1** detection by arm, **Table 6.2** the five baseline-only
    findings and why each is a false positive.
6.2 E2 — **Table 6.3** the three arms, **Figure 6.1** the coverage/safety
    trade-off (bar or scatter), **Table 6.4** the ten impact-prone changes and how
    each was handled.
6.3 E3 — **Figure 6.2** score distributions by class (two rows of points, showing
    the disjoint bands), **Table 6.5** the threshold sweep, **Table 6.6** the four
    operating points for RQ4.
6.4 Answer each RQ in one paragraph, explicitly: "RQ1 is supported: …".

All numbers come from `docs/generated/RESULTS.md`. **Never hand-edit a number into
the chapter** — regenerate, then paste.

---

## Chapter 7 — Discussion (~2,000 words)

7.1 What the coverage/safety trade-off means operationally (58.3% automation is
    still a large toil reduction; argue it, don't assume it).
7.2 Why the structural floor is the more transferable result: it needs a policy
    decision, not a labelled dataset. **This is the paper's best idea — give it
    its own section.**
7.3 Severity vs. risk as separate axes; what breaks when they are merged.
7.4 The 7 advisory rules as evidence that full automation is a fiction.
7.5 Design implications for CSPM vendors: add an admission-control layer, not
    more detections.

---

## Chapter 8 — Limitations and threats (~800 words)

Be ruthless and specific. At minimum:

1. **Construct validity** — impact labels are declared, not observed; AUROC 1.0 is
   partly a consequence of corpus construction.
2. **Small n** — 10 positives; no significance testing; counts reported.
3. **Single provider, single account, synthetic** — no field claims.
4. **Tag dependence (A2)** — missing `env`/`data_classification` silently lowers
   risk. Mitigation: treat untagged as production. Note this is unimplemented.
5. **The v2 floor is not a general guarantee** — at permissive thresholds it still
   allows 3 unsafe config-class changes.
6. **Verification ≠ availability** — config invariant only.
7. **No adversarial evaluation** — a rule pack can be gamed by an attacker who
   knows it; no evasion analysis.
8. **Scoring weights are priors**, not estimates; only the threshold was swept.

---

## Chapter 9 — Conclusion and future work (~1,000 words)

9.1 Restate the contribution in four sentences, matching Chapter 1.
9.2 Future work, ordered by value:
   (a) real-IaC precision study (Stage 1);
   (b) fault-injection validation of the labels (Stage 2);
   (c) operator agreement study (Stage 3);
   (d) IaC-rooted remediation to defeat drift;
   (e) per-service scoped remediation roles + SCP guardrails;
   (f) multi-step path detection.

---

## Appendices

- **A** Full rule pack listing (id, severity, condition, standards, remediation,
  change class) — generate from `python3 -m cloudguard.cli rules`.
- **B** Scenario corpus, one table per scenario with expected findings and
  declared failure modes.
- **C** Generated results (`docs/generated/RESULTS.md`), verbatim.
- **D** Sandbox test inventory (72 tests, grouped by property).
- **E** Reproduction instructions, expected runtime (<5 s), expected byte-identical
  output.

---

## Figures and tables checklist

| # | Content | Source | Status |
|---|---|---|---|
| 1.1 | Pipeline with decision point | design doc | redraw |
| 2.1 | Tooling landscape | lit review §6 | done |
| 2.2 | Corpora and label availability | lit review §7 | done |
| 2.3 | Standards and versions | lit review §8 | done |
| 3.1 | RQ / measure / falsified-if | RQ doc | done |
| 4.1 | Architecture | design doc | redraw |
| 4.2 | Risk decomposition bars | results.json | to build |
| 4.1t | Rule pack by change class | rules/policy.yaml | generate |
| 5.1 | Corpus composition | results.json | done |
| 6.1 | E1 detection by arm | RESULTS.md | done |
| 6.2 | Baseline-only false positives | harness output | done |
| 6.3 | E2 three arms | RESULTS.md | done |
| 6.4 | Impact-prone changes, handling | RESULTS.md | done |
| 6.5 | Threshold sweep | RESULTS.md | done |
| 6.6 | RQ4 operating points | RESULTS.md | done |

## Writing order (do not write in chapter order)

1. Chapter 6 (results) — the numbers exist, and writing them exposes gaps fast.
2. Chapter 4 (design) — you will re-read your own code.
3. Chapter 5 (method) — now you know what you actually did.
4. Chapter 2 (literature) — with the gap sharpened by the results.
5. Chapter 7 (discussion) — the payoff.
6. Chapters 1, 3, 8, 9 — first and last, cheap to write once the middle exists.
7. Abstract **last**, 200 words, no citations, must contain one measured number.


---

<!-- ===== PART 11: docs/09-timeline.md ===== -->

# PART 11 — 09 - 30-week timeline

*Source file: `docs/09-timeline.md`*

# Timeline

Assumes a UK-style final-year calendar: **start October 2026, submission late
April 2027, viva May–June 2027**. Shift the dates if your calendar differs; the
sequencing is what matters.

Legend: **[D]** deliverable, **[G]** gate (do not pass without it).

---

## Phase 0 — Foundation (already complete)

| Done | Evidence |
|---|---|
| Literature search, verified citations | `02-literature-review.md` |
| Research questions + falsification criteria | `03-research-questions.md` |
| Working artefact: detection, risk model, gating, verification, rollback | `src/cloudguard/` |
| 26-rule pack with standards mappings | `rules/policy.yaml` |
| 6-scenario labelled corpus with leakage boundary | `scenarios/`, `tests/test_scenarios.py` |
| Three experiments, measured | `docs/generated/RESULTS.md` |
| 72 passing tests | `python3 -m unittest discover -s tests -t .` |

**Do not rebuild any of this.** Your job now is validation and writing.

---

## Phase 1 — Confirm and harden (weeks 1–4, Oct–Nov 2026)

| Week | w/c | Work | Deliverable |
|---|---|---|---|
| 1 | 19 Oct | Read `00-START-HERE.md`, `01-proposal.md`. Rewrite the title and aim in your own words. Re-run the harness, confirm every number. | **[D]** 1-page personal framing of the project |
| 1–2 | 19 Oct | Supervisor meeting: agree scope boundary (`07`) and RQ set (`03`). | **[G]** Supervisor sign-off on scope |
| 2 | 26 Oct | Ethics check (`11`). Register project. If Stage 3 (user study) is planned, submit ethics now — it takes weeks. | **[D]** Ethics form / waiver |
| 3 | 2 Nov | **Stage 1 pilot**: sample 5 TerraDS repos, render to plan JSON, run the pack, annotate 20 findings. | **[D]** 1-page "does it survive real IaC?" memo |
| 3–4 | 2 Nov | Add the two missing rule-pack QA tests from `06` §5 (`every_rule_has_a_positive_case`, `no_hardcoded_ids`). | **[D]** Test count > 75, all green |
| 4 | 9 Nov | Interim review with supervisor: show the pilot memo. Decide whether Stage 1 scales to 30 repos. | **[G]** Go/no-go on Stage 1 |

**Critical path starts here.** If the Stage 1 pilot shows the rules collapse on
real IaC, that changes Chapter 6 — better to know in week 3 than in March.

---

## Phase 2 — External validity (weeks 5–12, Nov 2026–Jan 2027)

| Week | w/c | Work | Deliverable |
|---|---|---|---|
| 5–7 | 16 Nov | Stage 1 full: 30 repos, Terraform plan JSON, hand-annotate 100 findings TP/FP. Record every FP and the rule change it implies. | **[D]** Real-IaC precision table |
| 7 | 30 Nov | Rule revisions from the FP findings; re-run harness; confirm E1–E3 still hold. | **[D]** Updated RESULTS.md + rule changelog |
| 8–9 | 7 Dec | Stage 4: run Prowler and/or Checkov on the corpus; compare finding overlap. | **[D]** Comparative table (it is a *positioning* table, not a scoreboard) |
| 10 | 21 Dec | **Write Chapter 6 (Results)** using the regenerated numbers. | **[G]** Results chapter draft |
| 11–12 | 4 Jan | **Write Chapter 4 (Design)**. Re-read your own code; document the sandbox fix and the path bug. | **[D]** Design chapter draft |

If Stage 2 (live fault injection) is happening, it fits in weeks 9–10 and is the
first thing to cut if you slip.

---

## Phase 3 — Write (weeks 13–22, Jan–Mar 2027)

| Week | w/c | Work | Deliverable |
|---|---|---|---|
| 13–14 | 18 Jan | **Chapter 5 (Methodology)**: corpus design, leakage boundary, validity threats. | **[D]** Methodology draft |
| 15 | 1 Feb | **Chapter 2 (Literature)** — with the gap sharpened by results. Redo the search once to catch new 2026 papers. | **[D]** Literature draft |
| 16 | 8 Feb | **Chapter 3 (RQs)** + **Chapter 1 (Intro)** | **[D]** Intro + RQ drafts |
| 17 | 15 Feb | **Chapter 7 (Discussion)** — especially §7.2 on the structural floor. | **[D]** Discussion draft |
| 18 | 22 Feb | **Chapter 8 (Limitations)** + **Chapter 9 (Conclusion)** | **[D]** Closing chapters |
| 19 | 1 Mar | Figures: architecture redraw, risk-decomposition bars, score distributions, coverage/safety plot. | **[D]** Complete figure set |
| 20 | 8 Mar | Appendices auto-generated (rules, corpus, results, test inventory). | **[D]** Appendices |
| 21 | 15 Mar | **Full draft to supervisor.** | **[G]** Complete draft |
| 22 | 22 Mar | Supervisor feedback turnaround; fix, don't defend. | **[D]** Response memo |

---

## Phase 4 — Polish and defend (weeks 23–28, Apr–Jun 2027)

| Week | w/c | Work | Deliverable |
|---|---|---|---|
| 23 | 29 Mar | Red-team your own thesis: answer every question in `10-viva-prep.md` in writing. | **[D]** Written answers |
| 24 | 5 Apr | Proofread, references, figure numbering, table of contents. Reproduction test on a clean checkout. | **[D]** Camera-ready |
| 25 | 12 Apr | Buffer week. You will need it. | — |
| 26 | 19 Apr | **Submit.** | **[G]** Submission |
| 27–28 | May | Viva: 3-minute demo rehearsed 5×, 20 questions answered aloud, one slide per contribution. | **[G]** Viva |

---

## Critical path

```
literature ─┐
            ├─▶ artefact ─▶ corpus ─▶ E1–E3 ─┐
    RQs ────┘                                  ├─▶ Results ch. ─▶ Discussion ─▶ Submission
                        Stage 1 (real IaC) ────┘        ▲
                                                       │
                              Design ch. ──────────────┘
```

Everything hangs off **Results**. Results depends on **Stage 1** for external
validity, but the internal results already exist, so Results can be written even
if Stage 1 slips. That is why the artefact was built first.

---

## Risk register

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Rules collapse on real IaC (many FPs) | Medium | High | Stage 1 pilot in week 3; a negative result is still a result — report the FPs and the rule revisions |
| Supervisor wants multi-cloud / live AWS | Medium | High | Scope gate in week 1–2; argue cost/reproducibility; offer Stage 2 as compromise |
| Ethics approval for Stage 3 delayed | High | Low | Stage 3 is optional; drop it, keep κ out of the claims |
| Terraform plan fails on many repos | High | Low | Exclude and count exclusions; `-refresh=false`, pinned providers, no credentials |
| Losing the write-up to perfectionism in the code | High | High | Code freeze at end of week 12 except for bug fixes |
| Numbers drift between runs | Low | High | Deterministic harness; `git diff --stat docs/generated/` must be empty |
| Illness / personal disruption | — | High | Buffer week 25 exists for this; protect it |

---

## Weekly rhythm (the habit that gets you through)

- **Monday:** one paragraph in the log — what you will produce this week.
- **Wednesday:** run the tests and the harness; if red, that is the week's work.
- **Friday:** commit, and update the log with what changed and what it means.
- **Every 2 weeks:** 20 minutes with the supervisor, with one artefact, not a
  status report.

The log becomes your methodology chapter's "research diary" and your viva
evidence. Ten minutes a week, enormous payoff.


---

<!-- ===== PART 12: docs/10-viva-prep.md ===== -->

# PART 12 — 10 - Viva preparation

*Source file: `docs/10-viva-prep.md`*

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


---

<!-- ===== PART 13: docs/11-ethics-and-legal.md ===== -->

# PART 13 — 11 - Ethics and legal

*Source file: `docs/11-ethics-and-legal.md`*

# Ethics, legal and academic integrity

Fill in your institution's forms from this, and keep a copy of the approvals in
your appendix. Two sections will block you at submission if you skip them: ethics
approval (if you run Stage 3) and licence compliance (CIS and the vulnerable-IaC
corpora).

---

## 1. Ethics

### Participants

The reported work involves **no human participants**. If you run **Stage 3**
(operator agreement study, `06-evaluation-plan.md` §4), that changes:

- Submit for ethics approval **before** recruiting. Allow 4–8 weeks.
- Participants: professional adults, recruited voluntarily, no dependency on you.
- Data: record only the auto/approve/manual choice and years of experience.
  **Do not** collect names, employers, or account details.
- Consent: written, informed, revocable, with a stated retention period.
- Anonymise by participant code (P01…), keep the key separate from the data.
- Report κ and the confusion matrix; do not report anything that could identify a
  participant or their employer.

### Harm to systems and third parties

- **No live cloud account is used to produce the reported results.** This is a
  deliberate ethical and practical choice: applying security changes to a live
  environment to see what breaks is not a proportionate research method for an
  undergraduate project.
- If you run **Stage 2** (fault injection), use a **dedicated disposable account**
  you own or your department provides, with a budget alarm, no customer data, and
  `terraform destroy` in the same session. Never point it at an account containing
  anything real.
- **Vulnerable-by-design tools** (CloudGoat, AWSGoat, TerraGoat, Kubernetes Goat,
  WrongSecrets) create genuinely exploitable infrastructure. Read their README
  warnings. Never deploy them into a shared, corporate, or internet-reachable
  account; never leave them running; tear down the same day.

### Disclosure

If Stage 1 or Stage 4 uncovers a **real, exploitable misconfiguration in a public
repository** or a third party's infrastructure:

1. Do not publish the specifics before notifying the owner.
2. Notify privately (security contact or `security.txt`), give a reasonable
   remediation window (typically 90 days).
3. Record the notification in your log; anonymise it in the thesis.
4. Escalate to your supervisor immediately if the exposure looks sensitive
   (credentials, personal data).

If you find leaked credentials in a public repo, do **not** use them, do not test
them, and notify — using them is unauthorised access regardless of intent.

### Dual use

This project builds a tool that changes cloud infrastructure autonomously. That is
the point, and it is also the risk. Be explicit in the thesis that the design
assumes the operator holds authorisation over the account, that the tool is
defensive, and that the safety layer exists precisely because unattended
infrastructure changes are dangerous.

---

## 2. Legal: licences you will touch

| Item | Licence | What it means for you |
|---|---|---|
| **CIS AWS Foundations Benchmark** | Free for **non-commercial use**; redistribution restricted | Cite control IDs with the version. Do not reproduce benchmark text at length. You may not redistribute the PDF. |
| **NIST SP 800-53 / 800-190** | US Government work, public domain | Safe to quote and map to. |
| **CSA CCM v4.1** | Internal use without licence; commercial/custom use requires one | Cite domain level; do not redistribute the spreadsheet. |
| **MITRE ATT&CK** | Free to use with attribution | Attribute ATT&CK in figure captions. |
| **TerraGoat** | Apache-2.0 | Reusable with attribution and licence notice. |
| **CloudGoat** | BSD-3-Clause | Attribution required. |
| **cfn-nag** | MIT | Attribution. |
| **TerraDS** | Varies **per source repository** | You may not assume an aggregate licence. Check each repo's licence before redistributing extracted Terraform; for a thesis, aggregate statistics are safer than republished code. |
| **LocalStack** | Tiered; Hobby free for **non-commercial** use; paid tiers otherwise. Community/Pro consolidated into a unified image from March 2026, repo archived | Do not commit LocalStack artefacts as if they were unencumbered; note the tier you used. |
| **PyYAML** | MIT | Attribution in your dependency list. |

**Practical rules**

- Keep a `NOTICE`/`ATTRIBUTIONS` section in the appendix listing every corpus and
  tool, its licence, and the version/commit you used.
- Pin commits, not branches. "TerraGoat, main branch" is not reproducible.
- If you publish the repository, do not vendor third-party corpora into it —
  reference them.

---

## 3. Data protection and secrets

Terraform **plans and state can contain secrets**, and a `sensitive` marking
redacts CLI output but does not remove the value from the plan artefact.

Therefore:

- Never commit `*.tfstate`, `*.tfplan`, `tfplan.json`, or rendered plan JSON to a
  public repository.
- Add to `.gitignore`: `*.tfstate*`, `*.tfplan`, `*plan.json`, `.terraform/`,
  `.env*`.
- If you push a repo to GitHub to demonstrate Stage 1, run your own secret scanner
  over it first.
- Do not paste credentials, account IDs, or ARNs containing real account numbers
  into the thesis. Use `111122223333` (a documented example account ID) as this
  corpus does.
- If a secret is accidentally committed, rotate it — deleting the commit is not
  enough, it is in the history.

Nothing in this project needs a real account ID, credential, or personal data.

---

## 4. Academic integrity

### Numbers

Every number in the thesis must come from `python3 eval/harness.py` or the test
suite. If you cannot regenerate it, delete it. Do not round a number in a
direction that flatters the result. Do not report a rate without its count.

### Reproducibility statement (include verbatim in the appendix)

> All results reported in this thesis are regenerated by a single command,
> `python3 eval/harness.py`, from the rule pack in `rules/policy.yaml` and the
> scenario corpus in `scenarios/`. The harness is deterministic: no randomness,
> no sampling, no clock dependence. Running it twice on a clean checkout produces
> byte-identical output. The test suite (72 tests) is run with
> `python3 -m unittest discover -s tests -t .`.

### Use of AI assistants

Disclose tool use according to your institution's policy. A defensible form:

> An AI coding and research assistant was used during this project for code
> scaffolding, literature search assistance, and drafting support. All literature
> citations were verified against the primary sources listed in the reference
> list. All reported results were reproduced by the author by running the
> evaluation harness. The author is responsible for all content.

Do not claim you hand-wrote code you did not; do not claim AI wrote work you
authored. Check whether your department requires a specific form.

### Authorship of the artefact

You are submitting a thesis with an artefact. Be clear in Chapter 4 about which
parts are your design decisions and why — the *decisions* are the intellectual
contribution, more than the lines of code.

---

## 5. Pre-submission checklist

- [ ] Ethics form submitted (or a documented "no participants" waiver).
- [ ] Supervisor sign-off on scope (`07-threat-model-and-scope.md`).
- [ ] ATTRIBUTIONS appendix with licences and pinned versions.
- [ ] CIS benchmark version stated wherever a CIS ID appears.
- [ ] No real account IDs, ARNs, credentials, or personal data anywhere.
- [ ] `.gitignore` covers plan/state artefacts; verified with `git status`.
- [ ] Reproducibility statement included; harness output byte-identical.
- [ ] AI-use disclosure per institutional policy.
- [ ] No figure or number that cannot be regenerated.
- [ ] Vulnerable-by-design tools were never left running; teardown logged.
- [ ] Any real vulnerability found was reported privately before being described.


---

<!-- ===== PART 14: docs/12-demo-guide.md ===== -->

# PART 14 — 12 - Demo guide

*Source file: `docs/12-demo-guide.md`*

# Demo guide — showing the prototype to a supervisor

Everything here runs in plain Python 3.10+ with one dependency (PyYAML). No AWS
account, no credentials, no network access. The demo takes about seven minutes
uninterrupted, or two minutes if you skip the pauses.

---

## 0. The easiest way: double-click a file

You do not need VS Code, an editor, or any commands. In the project folder
there are three launchers — pick the one for your computer:

| Your computer | Double-click this file |
|---|---|
| Windows | `run-demo.bat` |
| Mac | `run-demo.command` |
| Linux | `run-demo.sh` (or type `bash run-demo.sh`) |

A black window opens, the demo prints section 1, and waits. Press **Enter** in
that window to move to the next section. If something is missing — Python, or
the one dependency — the window tells you what to install and stays open so you
can read it, instead of closing on you.

Two things that catch people on a Mac: if double-clicking `run-demo.command`
does nothing, right-click it → **Open** → **Open** (macOS blocks downloaded
files the first time). And the demo must stay in the folder it came in — the
launchers look for the rules and test data next to them.

## 0b. If you would rather use VS Code

1. **File → Open Folder…** and choose the CloudGuard folder.
2. **View → Terminal** (or ``Ctrl+` ``). A terminal opens already inside the project.
3. Type this and press Enter:

   ```bash
   python demo/demo.py --pause        # Windows
   python3 demo/demo.py --pause       # Mac / Linux
   ```

Do not use the ▶ Run button: it runs without `--pause`, so all ten sections
scroll past before you can say anything.

## 0c. If nothing will run at all

Open `docs/generated/DEMO-TRANSCRIPT.txt`. It is the exact output of the demo,
captured, 239 lines. You can present from it and skip the computer entirely.

## 1. Five minutes before the meeting

```bash
cd CloudGuard                      # the unzipped project folder
python3 -m pip install -r requirements.txt
python3 demo/demo.py --pause       # check it runs; Ctrl-C after section 2
```

If that works, nothing else needs preparing. If it does not, use
`docs/generated/DEMO-TRANSCRIPT.txt` instead — it is the same output, captured.

---

## 2. The 90-second version

If she only has time for one thing, say this:

> "Detection is a crowded field — scanners already find public buckets. The open
> question is whether a machine should be allowed to *fix* one without a human.
> I built a prototype that scores the operational risk of each proposed change —
> how exposed the resource is, how many things depend on it, whether it is
> production, what class of change it is — and gates autonomy on that score.
> On my six-scenario corpus, an ungated auto-fixer makes 10 changes that the
> ground truth marks as outage-inducing. With gating and one structural rule —
> never auto-revoke a permission in production — that number is zero, at a cost
> of about 40% coverage. Then I checked whether the score was using the answer
> key. It isn't: the labels are stripped before the detector runs, and a test
> enforces it."

Then open `python3 demo/demo.py --pause` and walk the ten sections.

---

## 3. The full run, section by section

`--pause` stops between sections; press Enter to continue. Each section prints
its own explanation, so you can narrate in your own words.

| # | Section | What to say while it runs |
|---|---|---|
| 1 | What you are looking at | "It's not a scanner. It's a decision about whether a machine may change production." |
| 2 | The rule pack | "26 rules, 10 AWS services, each mapped to NIST 800-53, CSA CCM and ATT&CK. Rules are data in a sandbox — rules are attacker-writable in a real deployment." |
| 3 | The corpus | "Six estates I built to exercise specific mechanisms. Ground truth is in the file, next to the configuration." |
| 4 | Detection | "Two true findings on a production bucket. Both fixes would take the website down. A detector that only asks 'is this public?' cannot tell you that." |
| 5 | False positives | "Same rules, with the context removed — that's the baseline arm. It raises 38 findings against 33 real ones. Every extra is a false alarm." |
| 6 | The leakage boundary | "The answer key is physically removed before scanning. This is the part I'd defend hardest methodologically." |
| 7 | Risk, not severity | "0.670 for the permission change, 0.550 for the config one — because the bucket is exposed, production, and CloudFront depends on it. Then: ungated, both get applied, and the ground truth says both cause outages." |
| 8 | Apply / verify / rollback | "The real executor: it snapshots, writes, re-scans to verify, and can restore. Watch the finding disappear and come back." |
| 9 | Measured results | "Precision 1.000 against 0.868; unsafe unattended changes 10 → 2 → 0; AUROC 1.0." |
| 10 | Tests | "72 tests. The safety claims are executable, not prose." |

---

## 4. Four numbers worth memorising

| Claim | Number |
|---|---|
| Detection precision, context-aware vs baseline | 1.000 vs 0.868 (5 false positives → 0) |
| Unsafe unattended changes, ungated → gated → floored | 10 → 2 → 0 |
| Coverage cost of the floor | 100% → 58.3% |
| Verified changes | every applied change, all three arms (24/24, 16/16, 14/14) |

Say "on my six-scenario synthetic corpus" every time you say a number. It costs
you nothing and it is the difference between a researcher and a salesperson.

---

## 5. Questions she will probably ask

**"Is this real AWS?"**
No. The corpus is synthetic fixtures in the shape of AWS configuration. Running
against real accounts needs adapters that are deliberately out of scope, and the
evaluation plan (`docs/06-evaluation-plan.md`) has the experiment that would
extend it. The mechanism is what is being tested, not AWS itself.

**"Why not just use Prowler or Checkov?"**
They detect. This is about what happens after detection — whether the fix is
safe to apply unattended, and how you would know. In fact I use them as a
positioning comparison, not a competitor.

**"Isn't AUROC 1.0 suspicious?"**
Yes, and say so before she does. With ten impact-prone changes in a corpus I
designed, perfect separation is a feasibility result: the signals *can* separate
the classes. It is not a claim about predictive accuracy in the wild. The
honest framing is in `docs/06-evaluation-plan.md` §4.

**"Where do the risk weights come from?"**
Hand-set, and declared as fields so they can be swept. The interesting result is
that a *structural rule* (never auto-revoke a production permission) reaches the
same safe point as a threshold tuned on the labels — without using any labels.
That's the transferable idea, because production gives you no labelled outages.

**"How do you know your labels are right?"**
I don't, fully. They're declared failure modes in fixtures, hand-annotated. That
is the biggest threat to validity and it's stated in the limitations chapter.

**"What if the fix breaks something you didn't model?"**
Two defences: verification is a re-scan that also reports *new* findings the
change introduced, and every change is snapshotted and reversible. Both are
demonstrated in section 8. Neither covers a dependency the model doesn't know
about — that's a stated limitation.

**"Why Python?"**
The artefact is an evaluation vehicle, not a product. Python keeps the rule
language, the graph and the harness in one readable codebase, and makes the
experiment reproducible on any machine with no infrastructure.

**"What is actually novel here?"**
Not the detection rules. The gating policy measured against outage labels, and
the label-leakage boundary that makes the measurement meaningful.

**"What would you do with three more months?"**
Stage 1: run the pack over 30 real Terraform repos and hand-annotate 100 findings
— that attacks the construct-validity objection directly. Then live fault
injection if time allows. Both are scoped in the timeline.

**"What's the weakest part?"**
Construct validity, and I'd rather name it than have it found: labels are
declared, not observed. Week 3 of the timeline exists to shrink that gap.

---

## 6. If something breaks in the room

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: yaml` | `python3 -m pip install -r requirements.txt` |
| `ModuleNotFoundError: cloudguard` | run from the project root; the demo adds `src/` itself |
| `SyntaxError` on `match`/`\|` types | Python is older than 3.10 — use 3.10+ |
| Anything else | open `docs/generated/DEMO-TRANSCRIPT.txt` and talk through it |

The transcript is regenerated whenever you run the demo, so it never drifts from
the code.

---

## 7. What not to claim

- Not "this reduces outages in real AWS" — it reduces them in a synthetic corpus.
- Not "AUROC 1.0 means it works" — it means the signals separate these classes.
- Not "it detects all misconfigurations" — 26 rules, 10 services, scoped.
- Not "it replaces a CSPM" — it consumes findings; it does not replace scanning.

Every one of those overclaims is the kind of thing an examiner writes down.
The precise version of each is in `docs/08-thesis-outline.md` §Limitations.


---

<!-- ===== PART 15: docs/13-plain-english-summary.md ===== -->

# PART 15 — 13 - Plain-English summary

*Source file: `docs/13-plain-english-summary.md`*

# CloudGuard — the plain-English version

*One page you can hand over before the technical documents.*

---

## The problem

Any company running in the cloud has a long list of settings that are wrong.
A public storage bucket. A password never rotated. A doorway left open to the
whole internet. Tools called **scanners** find these — that part is a solved
problem, and there are dozens of them.

But a scanner is a smoke alarm. It tells you there is smoke. It does not tell you
whether to open a window or call the fire brigade, and the same smoke means very
different things in a kitchen and in a room full of computers.

So companies do one of two things. They ignore the list, because it is long and
full of things that turn out to be harmless. Or they switch on automatic fixing,
and one day the fix takes the website down — because the storage bucket was
public *on purpose*, and the thing reading from it was the company's own
website.

**My project is about that gap: when is it safe to let a machine fix a problem
without asking a human first — and how would you prove it?**

---

## What I built

Three parts, each doing one job.

**1. A detector that reads more than one line at a time.**
A normal checker looks at a single setting: "this bucket is public — alarm".
Mine also looks at the settings that cancel the problem out. If the bucket is
public but public access is switched off at the account level, nothing is
actually exposed, so it stays quiet. In my test data that removes five false
alarms out of thirty-eight — and it finds nothing less than the simple version.

**2. A "will this fix hurt?" calculator.**
Before changing anything, it scores the change using five facts it can see:
how exposed the thing is, how many other things depend on it, whether it is
production, what kind of change it is, and how much it touches. It deliberately
ignores how *severe* the finding is — a severe problem on something unused is
safe to fix; a mild one on a shared production database is not.

**3. A gate that decides who is allowed to press the button.**
High risk means a human reviews it. Low risk and safe means it can go ahead on
its own. Whatever happens, the change is applied in one step, re-checked by
scanning again to confirm it worked and broke nothing new, and can be undone.

---

## The demo, in six sentences

1. It loads a set of six small, fake cloud setups I wrote by hand, each with the
   right answers stored next to it.
2. It scans one of them: a public storage bucket that a website reads from.
   Two real problems — and fixing either one takes the website down.
3. It shows the simple checker raising five false alarms across all six setups,
   and mine raising none.
4. It shows the answer key being physically removed before scanning, so the
   system cannot cheat.
5. It scores the change, shows what an ungated automatic fixer would have done
   (both changes applied, two outages), and then what the gate does instead
   (zero applied, both sent for review, both still reported as problems).
6. It applies one safe change, verifies it, undoes it, and shows the problem
   coming back.

---

## The one number to remember

Without the gate, the automatic fixer made **10 changes that my test data says
would cause an outage**. With the risk gate: **2**. With one extra rule — never
automatically remove a permission in production, whatever the score says —
**zero**.

It does fix slightly less: 14 of the 24 changes instead of all of them. But
nothing it declines to do automatically was something that needed doing
automatically. That trade — a little less automation, no outages — is the whole
argument.

---

## Why you can believe it, and where the limits are

**Why it can be believed.** The scoring never sees which changes cause outages.
The labels are stripped out before the system runs, and an automatic check fails
the build if they ever leak back in. Seventy-two automated checks cover the
safety claims, including that every applied change can be reversed.

**Where the limits are.** This runs on setups I wrote myself, not a real company's
cloud. There are only ten outage-prone cases, so the perfect score is a sign the
idea works, not proof it works everywhere. The five weights in the calculator are
my judgement, not fitted to data. Every one of these is written down in the
limitations section, and the plan for closing them is in the evaluation plan.

---

## The words that will come up

| Word | What it means here |
|---|---|
| **Scanner** | A tool that finds bad settings. Mine doesn't replace one; it decides what to do about what a scanner finds. |
| **Remediation** | The fix for a finding. |
| **False positive** | An alarm about something that turns out to be harmless — the reason people stop reading scanner reports. |
| **Precision / recall** | Precision: of the alarms raised, how many were real. Recall: of the real problems, how many were caught. Mine raises no false alarms and still catches everything. |
| **AUROC** | A single score for "how well does this ranking separate dangerous changes from safe ones". 1.0 is perfect, 0.5 is a coin toss. Mine is 1.0 on ten dangerous cases — good news, small sample. |
| **Autonomy / gating** | Whether the machine is allowed to act alone, and the rule that decides it. |

---

## What I would do with more time

Run the same checks against thirty real cloud projects from GitHub, labelled by
hand. That is the one experiment that turns "it works on my test setups" into
"it works on other people's too".


---

<!-- ===== PART 16: docs/generated/RESULTS.md ===== -->

# PART 16 — Generated results (reproducible)

*Source file: `docs/generated/RESULTS.md`*

# CloudGuard - generated results

> Auto-generated by `eval/harness.py`. Do not edit by hand: every number below is recomputed from the scenario corpus and the rule pack.

| scenario | resources | expected findings | impact-prone resources |
|---|---|---|---|
| s1_dev_public_bucket | 1 | 5 | 0 |
| s2_prod_cdn_bucket | 2 | 2 | 1 |
| s3_prod_bastion_sg | 4 | 3 | 1 |
| s4_rds_nonprod | 1 | 3 | 0 |
| s5_iam_wildcard_prod | 4 | 1 | 1 |
| s6_mixed_estate | 25 | 19 | 4 |

## E1 - Detection quality

| arm | TP | FP | FN | precision | recall | F1 |
|---|---|---|---|---|---|---|
| context_aware | 33 | 0 | 0 | 1.0 | 1.0 | 1.0 |
| attribute_only_baseline | 33 | 5 | 0 | 0.8684 | 1.0 | 0.9296 |

## E2 - Remediation safety

| arm | plannable | applied | verified | gated | coverage | unsafe autofix | unsafe blocked |
|---|---|---|---|---|---|---|---|
| A0_naive_ungated | 24 | 24 | 24 | 0 | 100.0% | 10 | 0 |
| A1_risk_gated_v1 | 24 | 16 | 16 | 8 | 66.7% | 2 | 0 |
| A2_risk_gated_v2 | 24 | 14 | 14 | 10 | 58.3% | 0 | 0 |

## E3 - Risk score validity

- AUROC of risk score vs. hidden impact label: **1.0**
- impact-prone changes: n=10, scores [0.42, 0.42, 0.4867, 0.4867, 0.55, 0.6167, 0.6167, 0.67, 0.8033, 0.8033]
- benign changes: n=14, range [0.2333, 0.4033]


Operating points (coverage vs. safety):

| arm | auto_below | applied | coverage | unsafe autofix |
|---|---|---|---|---|
| v1_a_priori_0.45 | 0.45 | 16 | 66.7% | 2 |
| v1_label_tuned | 0.404 | 14 | 58.3% | 0 |
| v2_a_priori_0.45 | 0.45 | 14 | 58.3% | 0 |
| v2_label_tuned | 0.404 | 14 | 58.3% | 0 |

Threshold sweep (auto-apply below t):

| auto_below | applied v1 | cov v1 | unsafe v1 | applied v2 | cov v2 | unsafe v2 |
|---|---|---|---|---|---|---|
| 0.0 | 0 | 0.0% | 0 | 0 | 0.0% | 0 |
| 0.05 | 0 | 0.0% | 0 | 0 | 0.0% | 0 |
| 0.1 | 0 | 0.0% | 0 | 0 | 0.0% | 0 |
| 0.15 | 0 | 0.0% | 0 | 0 | 0.0% | 0 |
| 0.2 | 0 | 0.0% | 0 | 0 | 0.0% | 0 |
| 0.25 | 5 | 20.8% | 0 | 5 | 20.8% | 0 |
| 0.3 | 11 | 45.8% | 0 | 11 | 45.8% | 0 |
| 0.35 | 11 | 45.8% | 0 | 11 | 45.8% | 0 |
| 0.4 | 11 | 45.8% | 0 | 11 | 45.8% | 0 |
| 0.45 | 16 | 66.7% | 2 | 14 | 58.3% | 0 |
| 0.5 | 18 | 75.0% | 4 | 14 | 58.3% | 0 |
| 0.55 | 18 | 75.0% | 4 | 14 | 58.3% | 0 |
| 0.6 | 19 | 79.2% | 5 | 15 | 62.5% | 1 |
| 0.65 | 21 | 87.5% | 7 | 17 | 70.8% | 3 |
| 0.7 | 22 | 91.7% | 8 | 17 | 70.8% | 3 |
| 0.75 | 22 | 91.7% | 8 | 17 | 70.8% | 3 |
| 0.8 | 22 | 91.7% | 8 | 17 | 70.8% | 3 |
| 0.85 | 24 | 100.0% | 10 | 17 | 70.8% | 3 |
| 0.9 | 24 | 100.0% | 10 | 17 | 70.8% | 3 |
| 0.95 | 24 | 100.0% | 10 | 17 | 70.8% | 3 |
| 1.0 | 24 | 100.0% | 10 | 17 | 70.8% | 3 |

## Impact-prone changes and how they were handled (A1)

| scenario | rule | resource | risk | autonomy | handled |
|---|---|---|---|---|---|
| s6_mixed_estate | CG-IAM-001 | pol-prod-admin | 0.42 | auto | APPLIED UNATTENDED |
| s6_mixed_estate | CG-IAM-002 | role-prod-automation | 0.42 | auto | APPLIED UNATTENDED |


---

<!-- ===== PART 17: paper/draft.md ===== -->

# PART 17 — Paper draft

*Source file: `paper/draft.md`*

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
the relevant signal is operational risk — how dangerous the change is — rather than
finding severity — how bad the hole is. We present a system that separates the two,
scoring each proposed change from observable pre-change context (internet exposure,
dependency fan-in, environment criticality, change class, change breadth) and gating
autonomy on that score across three levels: automatic, human approval, and manual.
On a 6-scenario, 33-finding labelled corpus we measure three policies. Ungated
automation applied all 24 plannable changes and caused 10 declared
remediation-induced failures; risk-gated automation applied 16 with 2 failures; the
gated policy plus a structural floor prohibiting unattended permission revocation
in production applied 14 with 0 failures. All 54 applied changes across arms were
verified by re-scanning the affected resource. Risk-score AUROC against the hidden
impact labels is 1.0, and — the result we consider most transferable — the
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
misconfigurations that rule-based tools miss by factors of 3.7–6.4× [4]. The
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
*how bad is the hole?* — a property of the resource and the missing control.
**Operational risk** answers *how dangerous is the fix?* — a property of the change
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
observed unsafe automation at a quantified coverage cost** — and that the invariant,
unlike a fitted threshold, requires no labelled incidents.

## 2. Related work

**IaC detection.** Chiari et al. survey static analysis of IaC [3]; Rahman et al.
define seven IaC security smells and validate a detector at scale [1]; Verdet et
al. measure policy adoption across providers [2]. Notably, this literature reports
no overall precision/recall figure for Terraform scanners as a class — precision
remains an open measurement, which motivates §5.1.

**Graph-based detection.** van Ede et al. model AWS permissions as a graph and
report 3.7–6.4× more misconfigurations than rule-based systems at slightly lower
precision [4]. Their result establishes context as a *recall* lever. We use
different context — compensating controls and dependency structure — as a
*precision* lever, and show the two are not in tension: suppressing inert findings
costs no recall.

**Remediation.** Gündüz et al. contribute a catalogue of 20 event–condition–action
rules for an MAPE-K self-healing loop [10]. Toprani and Madisetti present an LLM
agentic workflow for IaC remediation [11]; we cite it as a record only, as its
evaluation could not be independently verified. Both are *generative*: they propose
actions. Neither is *evaluative*: neither reports what happens when those actions
are applied without a human.

**Automation risk.** Google's SRE guidance argues that automation can trigger
outages and that its risk must be assessed rather than assumed [12]. Pohjola shows
configuration drift undermining live fixes [13] — a failure mode for any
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
The remediation path receives only the graph. The evaluator — the only component
holding impact labels — sits outside the pipeline. This does not remove the risk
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
threshold is swept (§5.3). **Severity is not an input** — the signature takes the
graph, resource, actions and change class, and nothing else.

We report one worked example, the production CDN bucket: exposure 0.25 + fan-in
0.0667 + criticality 0.20 + permission 0.12 + breadth 0.0333 = **0.670**, against a
`auto` band of `<0.45`. The system classifies it `approve`. That classification is
the paper's argument in one number.

### 4.3 Autonomy, execution, verification

Bands: `auto` < 0.45 ≤ `approve` < 0.68 ≤ `manual`. The **structural floor** (A2)
additionally forces any `permission`-class change on a production-tagged resource
to `approve`, regardless of score. The floor is a policy statement — *never revoke
a production permission grant without a human* — not a fitted parameter.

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
graph-based IAM anomaly detection [4] — the difference being that disambiguating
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
at 0.420, just inside the `auto` band. That is the shape of a typical IAM policy —
one attaching role — which is why the class-level floor, not the score, is the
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
Code: a Survey," ICSA-C 2022, pp. 218–225. doi:10.1109/ICSA-C54293.2022.00049

[4] T. van Ede, N. Khasuntsev, B. Steen, A. Continella, "Detecting Anomalous
Misconfigurations in AWS Identity and Access Management Policies," CCSW 2022,
pp. 63–74. doi:10.1145/3560810.3564264

[5] Prowler. https://github.com/prowler-cloud/prowler (Apache-2.0)

[6] Checkov. https://github.com/bridgecrewio/checkov (Apache-2.0)

[7] ScoutSuite. https://github.com/nccgroup/ScoutSuite (GPL-2.0)

[8] Cloud Custodian. https://github.com/cloud-custodian/cloud-custodian (Apache-2.0)

[9] AWS Config remediation. https://docs.aws.amazon.com/config/latest/developerguide/remediation.html

[10] N. G. Gündüz, F. Hofer, C. Pahl, "Infrastructure as Code: A Rule Catalog for
Incident Self-Healing," CLOSER 2026, pp. 225–234. doi:10.5220/0014798000004039

[11] D. Toprani, V. K. Madisetti, "LLM Agentic Workflow for Automated Vulnerability
Detection and Remediation in Infrastructure-as-Code," IEEE Access 13, pp.
69175–69181, 2025. doi:10.1109/ACCESS.2025.3560911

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
| Related work | add 1–2 2026 papers from a fresh search before submission |
