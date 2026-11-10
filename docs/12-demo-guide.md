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
