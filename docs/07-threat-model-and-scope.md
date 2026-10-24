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
