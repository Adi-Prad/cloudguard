# Literature review

## 0. How to read this chapter

Every citation below was retrieved from a primary source and carries a URL. Items
that are preprints, theses or vendor documentation are labelled as such, do not
silently upgrade them to "peer-reviewed" in your write-up. Two citations are
explicitly marked **unverified**; either drop them or cite them with the caveat
shown.

The chapter ends with the gap statement (§10). That is the section your examiner
will read first and press hardest on, so it must be precise: *what we searched,
what we found, and what we therefore cannot claim*.

## 1. Search method (reproducible)

- **Sources:** Google Scholar and general web search via a research assistant
  agent; publisher pages (IEEE, ACM, Springer), arXiv, and project repositories.
- **Window:** 2018 to 2026, with older work admitted where it defines a term.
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

## 2. Theme A, Detecting misconfigurations in Infrastructure-as-Code

**Chiari, De Pascalis & Pradella (2022).** *Static Analysis of Infrastructure as
Code: a Survey.* ICSA-C 2022, pp. 218 to 225. DOI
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
"prevalence is high and remediation is slow"**, the motivating statistic for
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
one, which is what makes E1 worth running.

## 3. Theme B, Graph-based and identity-centric detection

**van Ede, Khasuntsev, Steen & Continella (2022).** *Detecting Anomalous
Misconfigurations in AWS Identity and Access Management Policies.* CCSW 2022,
pp. 63 to 74. DOI
[10.1145/3560810.3564264](https://doi.org/10.1145/3560810.3564264),
[record](https://research.utwente.nl/en/publications/detecting-anomalous-misconfigurations-in-aws-identity-and-access-/).
Models AWS permissions as a graph and detects anomalies across three enterprise
environments, reporting **3.7 to 6.4× more misconfigurations than rule-based systems
at slightly lower precision**.

This is the most important prior result for RQ1. It establishes the central
trade-off (*context buys recall at the cost of precision*) and it is the paper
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

## 4. Theme C, Automated remediation and self-healing

**Gündüz, Hofer & Pahl (2026).** *Infrastructure as Code: A Rule Catalog for
Incident Self-Healing.* CLOSER 2026, Vol. 1, pp. 225 to 234. DOI
[10.5220/0014798000004039](https://doi.org/10.5220/0014798000004039).
Proposes 20 event, condition, action rules for an MAPE-K self-healing loop,
motivated explicitly by the gap between incident detection and slow manual
recovery.

**This is the closest prior work to this project, and the contrast must be stated
precisely:** they contribute a *rule catalogue* (which actions to take); this
project contributes an *admission-control layer* (whether an action may be taken
unattended, given operational context). The two are complementary and, in your
write-up, the catalogue is a legitimate source of candidate actions to gate.

**Toprani & Madisetti (2025).** *LLM Agentic Workflow for Automated Vulnerability
Detection and Remediation in Infrastructure-as-Code.* IEEE Access 13, pp.
69175 to 69181. DOI
[10.1109/ACCESS.2025.3560911](https://doi.org/10.1109/ACCESS.2025.3560911).
**Verification limit:** the publisher page yielded no readable text, so the
evaluation and reported performance could not be independently verified. Cite the
DOI as the record and do not quote performance figures from it.

*Takeaway:* remediation research is currently **generative**, catalogues of
actions, LLM workflows that propose patches. It is not **evaluative**, there is
no measured account of what happens when those actions are applied without a
human.

## 5. Theme D, The operational risk of automation itself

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
peer-reviewed paper**, cite it as such. Relevant because drift explains why a fix
applied to live infrastructure can be reverted by the next pipeline run, which is
a real failure mode for the artefacts in Theme C.

*Takeaway:* the field *asserts* that automation is risky and *shows* that drift
undermines live fixes, but neither is operationalised into a decision rule. That
operationalisation is RQ2/RQ3.

## 6. Theme E, Tooling landscape (as of late 2025 / early 2026)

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
*match → act*; there is no first-class notion of "this action is too risky to
apply unattended". AWS Config remediation is gated by a *rule type*, not by
change risk. This is the industrial form of the research gap.

## 7. Theme F, Benchmarks and corpora

| Corpus | Licence | Per-resource ground truth |
|---|---|---|
| [TerraGoat](https://github.com/bridgecrewio/terragoat) | Apache-2.0 | **Partial**, scanner-generated findings with resource addresses; not an independent oracle |
| [cfn-nag test templates](https://github.com/stelligent/cfn_nag/tree/master/spec/test_templates) | MIT | **Yes**, for cfn-nag's own rules; resource + rule level |
| [CloudGoat](https://github.com/RhinoSecurityLabs/cloudgoat) | BSD-3-Clause | No, scenario/attack-path level |
| [AWSGoat](https://github.com/ine-labs/AWSGoat) | MIT | No |
| [Kubernetes Goat](https://github.com/madhuakula/kubernetes-goat) | MIT | No |
| [OWASP WrongSecrets](https://github.com/OWASP/wrongsecrets) | AGPL-3.0 | Secret-detection only |
| [CloudFix-Bench / Sentinel-Mesh](https://github.com/hira299/sentinel-mesh) | MIT claimed | **Partial**, 105 hand-crafted AWS Terraform cases, case-level oracle; recent research artefact, treat with care |
| [TerraDS](https://zenodo.org/records/20339474) | Per-source-repo | No, 82,749 repos / ~2.5M resources of *real* Terraform, no labels |
| [flAWS](http://flaws.cloud/) | Not verified | No, hosted challenge, not an IaC corpus |

**Critical methodological point for your chapter:** none of these corpora carry
*remediation-impact* labels. Not one tells you "if you change this field, that
service breaks". That absence is precisely why this project had to construct its
own labelled corpus, and why §10's gap is about remediation rather than detection.
It is also why the corpus design decision (labels stripped by construction) is a
contribution rather than a convenience.

**Practical note:** TerraDS is the right instrument for the external-validity
extension. It gives you real Terraform at scale; you add labels by annotation.

## 8. Theme G, Standards to map findings onto

| Standard | Version found | Notes for your mapping |
|---|---|---|
| CIS AWS Foundations | **7.1.0** current on CIS's site | IDs are version-specific. `2.1.4` (S3 Block Public Access) was verified against **v5.0.0** only. AWS Security Hub supports v5.0.0 / 3.0.0 / 1.4.0 / 1.2.0 and recommends v5.0.0. **State which version you mapped to.** |
| NIST SP 800-53 | Rev. 5, Release **5.2.0** (Aug 2025) | Control IDs stable across releases: AC-3, AC-6, CM-6, SC-7, SC-13, SC-28, AU-2/6/9/12, CP-9, SI-4, IA-5. NIST warns mappings are not 1:1 equivalences. |
| NIST SP 800-190 | Final, Sept 2017 | Container/orchestration guidance; no later revision found. |
| CSA CCM | **v4.1**, 27 Jan 2026; 207 controls / 17 domains | Cite **domain** level (IAM, CCC, CEK, DSP, LOG, IVS, TVM). Individual v4.1 row IDs could not be independently verified, obtain them from the official machine-readable CCM before citing. |
| MITRE ATT&CK (Cloud) | Enterprise Cloud matrix, **v20**; use the IaaS view | Techniques used here: T1530, T1537, T1552.005, T1078.004, T1098.001, T1580. ATT&CK describes adversary behaviour, not compliance, keep the two mappings in separate columns. |
| OWASP Cloud-Native App Security Top 10 | **Interim**, last updated April 2022 | CNAS-1 (insecure config), CNAS-3 (authn/authz), CNAS-5 (secrets), CNAS-6 (network). Do not present as a finalised standard. |
| OWASP Top 10 CI/CD Security Risks | Project page, no numbered release | CICD-SEC-1…10, e.g. -6 credential hygiene, -7 insecure system configuration. |

**Mapping hygiene rule:** one finding, one primary control, in one named standard
version, plus optional secondary mappings. A finding mapped to seven standards
looks thorough and is unusable.

## 9. Environment and format constraints

**LocalStack**, the obvious local testbed, with limits that matter:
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
model is not a shortcut; it is the only way to get a *reproducible* result without
paid, live accounts. Say this explicitly; it converts a limitation into a
justified design decision.

**Terraform plan JSON**, `terraform show -json <planfile>` is a versioned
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
> search", not "no such work exists". The second claim is unprovable and an
> examiner will ask how you know.

## 11. Positioning of this work

| | Detection | Remediation | Safety gating | Measured impact labels |
|---|---|---|---|---|
| Prowler / Checkov / ScoutSuite | yes | no | (|) |
| Cloud Custodian | yes | **yes** | no (match → act) | - |
| AWS Config remediation | yes | yes | rule-type gated | - |
| van Ede et al. 2022 | yes (graph) | no | (|) |
| Gündüz et al. 2026 | via MAPE-K | yes (catalogue) | no | - |
| Toprani & Madisetti 2025 | yes (LLM) | yes (LLM) | no | - |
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
infrastructure as code: A survey. *ICSA-C 2022*, 218 to 225.
https://doi.org/10.1109/ICSA-C54293.2022.00049

Gündüz, N. G., Hofer, F., & Pahl, C. (2026). Infrastructure as code: A rule
catalog for incident self-healing. *CLOSER 2026*, 225 to 234.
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
13*, 69175 to 69181. https://doi.org/10.1109/ACCESS.2025.3560911

van Ede, T., Khasuntsev, N., Steen, B., & Continella, A. (2022). Detecting
anomalous misconfigurations in AWS identity and access management policies.
*CCSW 2022*, 63 to 74. https://doi.org/10.1145/3560810.3564264

Verdet, A., Hamdaqa, M., Da Silva, L., & Khomh, F. (2025). Assessing the adoption
of security policies by developers in terraform across different cloud providers.
*Empirical Software Engineering, 30*(3), Article 74.
https://doi.org/10.1007/s10664-024-10610-0

Challoner, D., et al. Operational efficiency: Eliminating toil. In *Site
Reliability Engineering Workbook* (Google, online).
https://sre.google/workbook/eliminating-toil/
