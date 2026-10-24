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
