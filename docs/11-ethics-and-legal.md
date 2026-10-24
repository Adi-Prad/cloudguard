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
