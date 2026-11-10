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
