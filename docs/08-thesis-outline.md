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
