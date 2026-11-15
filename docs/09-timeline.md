# Timeline

Assumes a UK-style final-year calendar: **start October 2026, submission late
April 2027, viva May, June 2027**. Shift the dates if your calendar differs; the
sequencing is what matters.

Legend: **[D]** deliverable, **[G]** gate (do not pass without it).

---

## Phase 0, Foundation (already complete)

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

## Phase 1, Confirm and harden (weeks 1 to 4, Oct, Nov 2026)

| Week | w/c | Work | Deliverable |
|---|---|---|---|
| 1 | 19 Oct | Read `00-START-HERE.md`, `01-proposal.md`. Rewrite the title and aim in your own words. Re-run the harness, confirm every number. | **[D]** 1-page personal framing of the project |
| 1 to 2 | 19 Oct | Supervisor meeting: agree scope boundary (`07`) and RQ set (`03`). | **[G]** Supervisor sign-off on scope |
| 2 | 26 Oct | Ethics check (`11`). Register project. If Stage 3 (user study) is planned, submit ethics now, it takes weeks. | **[D]** Ethics form / waiver |
| 3 | 2 Nov | **Stage 1 pilot**: sample 5 TerraDS repos, render to plan JSON, run the pack, annotate 20 findings. | **[D]** 1-page "does it survive real IaC?" memo |
| 3 to 4 | 2 Nov | Add the two missing rule-pack QA tests from `06` §5 (`every_rule_has_a_positive_case`, `no_hardcoded_ids`). | **[D]** Test count > 75, all green |
| 4 | 9 Nov | Interim review with supervisor: show the pilot memo. Decide whether Stage 1 scales to 30 repos. | **[G]** Go/no-go on Stage 1 |

**Critical path starts here.** If the Stage 1 pilot shows the rules collapse on
real IaC, that changes Chapter 6, better to know in week 3 than in March.

---

## Phase 2, External validity (weeks 5 to 12, Nov 2026, Jan 2027)

| Week | w/c | Work | Deliverable |
|---|---|---|---|
| 5 to 7 | 16 Nov | Stage 1 full: 30 repos, Terraform plan JSON, hand-annotate 100 findings TP/FP. Record every FP and the rule change it implies. | **[D]** Real-IaC precision table |
| 7 | 30 Nov | Rule revisions from the FP findings; re-run harness; confirm E1, E3 still hold. | **[D]** Updated RESULTS.md + rule changelog |
| 8 to 9 | 7 Dec | Stage 4: run Prowler and/or Checkov on the corpus; compare finding overlap. | **[D]** Comparative table (it is a *positioning* table, not a scoreboard) |
| 10 | 21 Dec | **Write Chapter 6 (Results)** using the regenerated numbers. | **[G]** Results chapter draft |
| 11 to 12 | 4 Jan | **Write Chapter 4 (Design)**. Re-read your own code; document the sandbox fix and the path bug. | **[D]** Design chapter draft |

If Stage 2 (live fault injection) is happening, it fits in weeks 9 to 10 and is the
first thing to cut if you slip.

---

## Phase 3, Write (weeks 13 to 22, Jan, Mar 2027)

| Week | w/c | Work | Deliverable |
|---|---|---|---|
| 13 to 14 | 18 Jan | **Chapter 5 (Methodology)**: corpus design, leakage boundary, validity threats. | **[D]** Methodology draft |
| 15 | 1 Feb | **Chapter 2 (Literature)**, with the gap sharpened by results. Redo the search once to catch new 2026 papers. | **[D]** Literature draft |
| 16 | 8 Feb | **Chapter 3 (RQs)** + **Chapter 1 (Intro)** | **[D]** Intro + RQ drafts |
| 17 | 15 Feb | **Chapter 7 (Discussion)**, especially §7.2 on the structural floor. | **[D]** Discussion draft |
| 18 | 22 Feb | **Chapter 8 (Limitations)** + **Chapter 9 (Conclusion)** | **[D]** Closing chapters |
| 19 | 1 Mar | Figures: architecture redraw, risk-decomposition bars, score distributions, coverage/safety plot. | **[D]** Complete figure set |
| 20 | 8 Mar | Appendices auto-generated (rules, corpus, results, test inventory). | **[D]** Appendices |
| 21 | 15 Mar | **Full draft to supervisor.** | **[G]** Complete draft |
| 22 | 22 Mar | Supervisor feedback turnaround; fix, don't defend. | **[D]** Response memo |

---

## Phase 4, Polish and defend (weeks 23 to 28, Apr, Jun 2027)

| Week | w/c | Work | Deliverable |
|---|---|---|---|
| 23 | 29 Mar | Red-team your own thesis: write out an answer to every question you can think of. | **[D]** Written answers |
| 24 | 5 Apr | Proofread, references, figure numbering, table of contents. Reproduction test on a clean checkout. | **[D]** Camera-ready |
| 25 | 12 Apr | Buffer week. You will need it. | - |
| 26 | 19 Apr | **Submit.** | **[G]** Submission |
| 27 to 28 | May | Viva: 3-minute demo rehearsed 5×, 20 questions answered aloud, one slide per contribution. | **[G]** Viva |

---

## Critical path

```
literature ─┐
            ├─▶ artefact ─▶ corpus ─▶ E1, E3 ─┐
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
| Rules collapse on real IaC (many FPs) | Medium | High | Stage 1 pilot in week 3; a negative result is still a result, report the FPs and the rule revisions |
| Supervisor wants multi-cloud / live AWS | Medium | High | Scope gate in week 1 to 2; argue cost/reproducibility; offer Stage 2 as compromise |
| Ethics approval for Stage 3 delayed | High | Low | Stage 3 is optional; drop it, keep κ out of the claims |
| Terraform plan fails on many repos | High | Low | Exclude and count exclusions; `-refresh=false`, pinned providers, no credentials |
| Losing the write-up to perfectionism in the code | High | High | Code freeze at end of week 12 except for bug fixes |
| Numbers drift between runs | Low | High | Deterministic harness; `git diff --stat docs/generated/` must be empty |
| Illness / personal disruption | - | High | Buffer week 25 exists for this; protect it |

---

## Weekly rhythm (the habit that gets you through)

- **Monday:** one paragraph in the log, what you will produce this week.
- **Wednesday:** run the tests and the harness; if red, that is the week's work.
- **Friday:** commit, and update the log with what changed and what it means.
- **Every 2 weeks:** 20 minutes with the supervisor, with one artefact, not a
  status report.

The log becomes your methodology chapter's "research diary" and your viva
evidence. Ten minutes a week, enormous payoff.
