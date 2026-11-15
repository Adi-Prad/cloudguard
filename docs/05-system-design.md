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

`fan_in(r)` (the number of resources that reference `r`) is the single most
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
  `getattr`, so it cannot reach Python internals;
- every call is validated against a fixed whitelist **at rule-load time**, not at
  evaluation time, so a hostile rule fails loudly before it can run.

That last point was not true in the first draft: calls were validated at
evaluation. Two tests (`test_rejects_call_to_unknown_function`,
`test_rejects_indirect_call`) caught it, and the check moved into
`compile_expression`. Keep that story; it is a concrete example of the test suite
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
| **fan_in** | 0 to 0.20 | Saturating at 3 dependents; direct evidence that something reads this resource |
| **criticality** | 0 / 0.10 / 0.20 | `env=prod` → 1.0, `staging` → 0.5, `data_classification ∈ {pii, confidential, secret}` → 1.0 |
| **change_class** | 0 / 0.12 / 0.20 | `config` 0.0, `permission` 0.6, `destructive` 1.0, a weight, not a class |
| **breadth** | 0 to 0.10 | Saturating at 3 actions; more simultaneous changes, more ways to be wrong |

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
| Severity excluded from risk | `risk = f(severity, context)` | Severity answers "how bad is the hole?", risk answers "how dangerous is the fix?", conflating them is the failure mode being studied |
| Advisory rules left advisory | Force a remediation for all 26 | 7/26 are genuinely not safely automatable; pretending otherwise would invalidate the safety claim |

## 9. Complexity

Scanning is `O(R · r_t)` where `r_t` is the number of rules matching a resource
type (≈2 to 6 here); graph rebuild is `O(R + E)`. Risk scoring is `O(1)` per plan
except `is_exposed`, which is `O(ingress rules)`. The AUROC in the harness is
`O(n²)` over 24 plans, irrelevant at this scale. Nothing here needs optimisation;
say so rather than inventing a performance section.

## 10. What is deliberately absent

Live AWS adapter, Terraform-plan ingestion, multi-cloud, a web UI, persistence,
scheduling, approval workflow integration (Slack/ServiceNow), SCP/guardrail
enforcement. Each is listed as future work with a rationale in
`08-thesis-outline.md`. An examiner will ask "why no live AWS?", the answer is in
§8 row 2 and §External validity of `06-evaluation-plan.md`, and it should be a
confident answer, not an apology.
