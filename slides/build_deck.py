"""Build the Week-1 progress deck for the CloudGuard project.

Run with the bundled interpreter that has python-pptx installed:

    .venv/bin/python slides/build_deck.py

Output: CloudGuard-Week1-Progress.pptx in the project root.
"""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

# ---------------------------------------------------------------- palette ----
DARK = RGBColor(0x0B, 0x12, 0x20)
INK = RGBColor(0x11, 0x18, 0x27)
MUTED = RGBColor(0x6B, 0x72, 0x80)
TEAL = RGBColor(0x0D, 0x94, 0x88)
TEAL_SOFT = RGBColor(0xCC, 0xFB, 0xF1)
AMBER = RGBColor(0xB4, 0x53, 0x09)
RED = RGBColor(0xB9, 0x1C, 0x1C)
GREEN = RGBColor(0x15, 0x80, 0x3D)
CARD = RGBColor(0xF1, 0xF5, 0xF9)
LINE = RGBColor(0xE2, 0xE8, 0xF0)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
PAPER = RGBColor(0xFB, 0xFC, 0xFD)

FONT = "Calibri"
TOTAL = 16

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

MARGIN = 0.95
CONTENT_W = 13.333 - 2 * MARGIN


# --------------------------------------------------------------- helpers ----
def new_slide(bg=PAPER):
    slide = prs.slides.add_slide(BLANK)
    fill = slide.background.fill
    fill.solid()
    fill.fore_color.rgb = bg
    return slide


def text(slide, left, top, width, height, body, size=18, bold=False,
         color=INK, align=PP_ALIGN.LEFT, italic=False, spacing=1.0):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    lines = body.split("\n")
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        run = p.add_run()
        run.text = line
        run.font.size = Pt(size)
        run.font.bold = bold
        run.font.italic = italic
        run.font.name = FONT
        run.font.color.rgb = color
    return box


def bullets(slide, left, top, width, height, items, size=16, gap=10,
            color=INK, marker="\u2022", marker_color=TEAL, spacing=1.15):
    """items: list of str, or (bold_lead, rest) tuples."""
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.line_spacing = spacing
        p.space_after = Pt(gap)
        m = p.add_run()
        m.text = marker + "  "
        m.font.size = Pt(size)
        m.font.bold = True
        m.font.name = FONT
        m.font.color.rgb = marker_color
        if isinstance(item, tuple):
            lead, rest = item
            r1 = p.add_run()
            r1.text = lead
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.name = FONT
            r1.font.color.rgb = color
            r2 = p.add_run()
            r2.text = rest
            r2.font.size = Pt(size)
            r2.font.name = FONT
            r2.font.color.rgb = color
        else:
            r = p.add_run()
            r.text = item
            r.font.size = Pt(size)
            r.font.name = FONT
            r.font.color.rgb = color
    return box


def content_slide(kicker, title, page, title_size=30):
    slide = new_slide()
    text(slide, MARGIN, 0.52, CONTENT_W, 0.3, kicker.upper(), size=12,
         bold=True, color=TEAL)
    text(slide, MARGIN, 0.86, CONTENT_W, 0.9, title, size=title_size, bold=True, color=DARK)
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(MARGIN), Inches(1.78),
                                 Inches(1.1), Inches(0.045))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    bar.shadow.inherit = False
    # footer
    text(slide, MARGIN, 6.93, 8.0, 0.3, "CloudGuard  \u00b7  Week 1 progress review",
         size=10, color=MUTED)
    text(slide, 13.333 - MARGIN - 1.4, 6.93, 1.4, 0.3, f"{page} / {TOTAL}",
         size=10, color=MUTED, align=PP_ALIGN.RIGHT)
    return slide


def notes(slide, body):
    slide.notes_slide.notes_text_frame.text = body


def table(slide, left, top, rows, col_widths, row_h=0.42, size=13, highlight=None):
    """highlight: set of row indices to tint (0 = header)."""
    highlight = highlight or set()
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(left), Inches(top),
                                   Inches(sum(col_widths)), Inches(row_h * len(rows)))
    tbl = shape.table
    tbl.first_row = False
    tbl.horz_banding = False
    for i, w in enumerate(col_widths):
        tbl.columns[i].width = Inches(w)
    for ri, row in enumerate(rows):
        tbl.rows[ri].height = Inches(row_h)
        for ci, value in enumerate(row):
            cell = tbl.cell(ri, ci)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.1)
            cell.margin_right = Inches(0.06)
            cell.margin_top = Inches(0.02)
            cell.margin_bottom = Inches(0.02)
            cell.fill.solid()
            if ri == 0:
                cell.fill.fore_color.rgb = DARK
            elif ri in highlight:
                cell.fill.fore_color.rgb = TEAL_SOFT
            else:
                cell.fill.fore_color.rgb = WHITE if ri % 2 else CARD
            tf = cell.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if ci == 0 else PP_ALIGN.CENTER
            run = p.add_run()
            run.text = str(value)
            run.font.size = Pt(size)
            run.font.name = FONT
            run.font.bold = (ri == 0)
            run.font.color.rgb = WHITE if ri == 0 else INK
    return tbl


def card(slide, left, top, width, height, heading, body, accent=TEAL, size=14):
    rect = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top),
                                  Inches(width), Inches(height))
    rect.adjustments[0] = 0.06
    rect.fill.solid()
    rect.fill.fore_color.rgb = WHITE
    rect.line.color.rgb = LINE
    rect.line.width = Pt(1)
    rect.shadow.inherit = False
    strip = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top),
                                   Inches(0.06), Inches(height))
    strip.fill.solid()
    strip.fill.fore_color.rgb = accent
    strip.line.fill.background()
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top),
                                 Inches(0.06), Inches(height))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    bar.shadow.inherit = False
    text(slide, left + 0.28, top + 0.26, width - 0.52, 0.5, heading, size=15,
         bold=True, color=DARK)
    text(slide, left + 0.28, top + 0.78, width - 0.52, height - 1.0, body, size=size,
         color=MUTED, spacing=1.18)
    return rect


# ============================================================== slide 1 ======
s = new_slide(DARK)
text(s, MARGIN, 1.25, CONTENT_W, 0.35,
     "FINAL YEAR PROJECT  \u00b7  PROGRESS REVIEW  \u00b7  WEEK 1",
     size=12.5, bold=True, color=RGBColor(0x5E, 0xEA, 0xD4))
text(s, MARGIN, 1.95, 10.9, 1.9,
     "Cloud Misconfiguration Detection\nand Automated Remediation",
     size=44, bold=True, color=WHITE, spacing=1.02)
rule = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(MARGIN), Inches(4.12),
                          Inches(1.6), Inches(0.05))
rule.fill.solid()
rule.fill.fore_color.rgb = TEAL
rule.line.fill.background()
rule.shadow.inherit = False
text(s, MARGIN, 4.45, 9.6, 0.9,
     "Detection is largely solved. Deciding when a fix is safe to apply\nwithout a human is not \u2014 and almost nobody has measured it.",
     size=17, color=RGBColor(0xCB, 0xD5, 0xE1), spacing=1.3)
text(s, MARGIN, 6.35, 6.2, 0.9,
     "[Your name]   \u00b7   [Student ID]\nSupervisor: [Supervisor name]   \u00b7   October 2026",
     size=12, color=RGBColor(0x94, 0xA3, 0xB8), spacing=1.4)
notes(s, "Open with the question, not the technology. 'If a scanner tells you a storage bucket "
         "is public, should the system fix it on its own? Everyone has an opinion. I could not "
         "find anyone who had measured the cost of getting it wrong. That is my project.'")

# ============================================================== slide 2 ======
s = content_slide("Agenda", "What I will cover in 12 minutes", 2)
left_items = [
    ("The problem ", "\u2014 one setting, two different failures"),
    ("What is already solved ", "\u2014 detection"),
    ("The gap ", "\u2014 nobody measures the cost of a bad fix"),
    ("Research questions ", "\u2014 five, each with a falsification test"),
    ("What I have built ", "\u2014 a working, measured prototype"),
]
right_items = [
    ("Results so far ", "\u2014 three experiments, real numbers"),
    ("Week 1 status ", "\u2014 deliverables and what needs sign-off"),
    ("Next four weeks ", "\u2014 ethics, real-IaC pilot, go/no-go"),
    ("Risks ", "\u2014 and the two decisions I need from you"),
]
bullets(s, MARGIN, 2.15, 5.6, 4.2, left_items, size=16, gap=14)
bullets(s, MARGIN + 5.85, 2.15, 5.6, 4.2, right_items, size=16, gap=14)
text(s, MARGIN, 6.2, CONTENT_W, 0.4,
     "Nothing here is aspirational \u2014 every number on the results slides is regenerated "
     "by one command and covered by tests.", size=13, italic=True, color=MUTED)
notes(s, "Keep this to fifteen seconds. The audience cares about the gap and the numbers, "
         "in that order.")

# ============================================================== slide 3 ======
s = content_slide("The problem", "One setting, two failures", 3)
card(s, MARGIN, 2.15, 5.6, 2.35,
     "The setting",
     "A storage bucket is created with a public-read permission. Nothing crashes. "
     "No alarm fires. A customer export is now readable by anyone on the internet.",
     accent=AMBER)
card(s, MARGIN + 5.95, 2.15, 5.6, 2.35,
     "The automated fix",
     "A tool correctly sets it private. The marketing site that served its images "
     "from that bucket goes down. The tool did exactly what the rule said.",
     accent=RED)
band = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(MARGIN), Inches(4.85),
                          Inches(11.4), Inches(1.15))
band.adjustments[0] = 0.1
band.fill.solid()
band.fill.fore_color.rgb = DARK
band.line.fill.background()
band.shadow.inherit = False
text(s, MARGIN + 0.45, 5.12, 10.5, 0.7,
     "A false positive costs a detector credibility.   A false positive costs an auto-fixer an outage.",
     size=17, bold=True, color=WHITE)
text(s, MARGIN, 6.25, CONTENT_W, 0.5,
     "A leading cause of cloud breaches is not malware or a clever exploit \u2014 just a setting "
     "nobody read.", size=13, italic=True, color=MUTED)
notes(s, "This is the whole thesis in one slide. Both boxes are correct behaviour. The gap "
         "between them is the research problem. Pause after the bottom band \u2014 it is the line "
         "the examiner will remember.")

# ============================================================== slide 4 ======
s = content_slide("What is already solved", "Detection is a crowded field", 4)
bullets(s, MARGIN, 2.1, 6.0, 4.3, [
    ("Commercial CSPM ", "\u2014 Wiz, Orca and the cloud vendors' own posture services"),
    ("Open-source scanners ", "\u2014 Prowler, ScoutSuite, Checkov, Trivy, Cloud Custodian"),
    ("Infrastructure-as-Code analysis ", "\u2014 the check happens before anything is built"),
    ("Standards to map against ", "\u2014 CIS Benchmarks, NIST 800-53, CSA CCM"),
    ("Academic work ", "\u2014 Chiari et al. (2022) survey the IaC static-analysis space"),
], size=15.5, gap=15)
box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(MARGIN + 6.3), Inches(2.1),
                         Inches(5.15), Inches(2.95))
box.adjustments[0] = 0.06
box.fill.solid()
box.fill.fore_color.rgb = CARD
box.line.color.rgb = LINE
box.shadow.inherit = False
text(s, MARGIN + 6.65, 2.42, 4.5, 0.4, "So what is left to do?", size=15, bold=True, color=DARK)
text(s, MARGIN + 6.65, 2.92, 4.5, 2.4,
     "Building another detector would be engineering, not research. The interesting question "
     "is not \u201ccan we see the problem?\u201d but \u201cwhat happens when we fix it?\u201d",
     size=13.5, color=MUTED, spacing=1.3)
text(s, MARGIN, 6.35, CONTENT_W, 0.4,
     "A detector that over-triggers is annoying. A fixer that over-triggers takes production down.",
     size=13, italic=True, color=MUTED)
notes(s, "Be generous here. The point is not that these tools are bad, it is that the detection "
         "half of my title is already well served. That is what makes the second half the "
         "research contribution.")

# ============================================================== slide 5 ======
s = content_slide("The gap", "It generates fixes, but never measures the damage", 5, 27)
bullets(s, MARGIN, 1.95, 11.4, 4.4, [
    ("Generative work exists. ", "Rule catalogues (G\u00fcnd\u00fcz, 2026) and LLM-based patching "
     "workflows (Toprani & Madisetti, 2025) describe how to produce a fix."),
    ("Measurement does not. ", "Across the verified literature I could not find a single "
     "evaluation of how often an automated remediation causes an outage, whether it can be "
     "rolled back, or how autonomy should be gated."),
    ("The consequence. ", "Every CSPM vendor ships an \u201cauto-remediate\u201d button. The "
     "evidence base for that button is essentially a vendor blog post."),
], size=16, gap=20)
band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(MARGIN), Inches(4.95), Inches(0.05), Inches(1.1))
band.fill.solid()
band.fill.fore_color.rgb = TEAL
band.line.fill.background()
band.shadow.inherit = False
text(s, MARGIN + 0.35, 4.98, 10.9, 1.05,
     "So the contribution is not a better detector. It is a way to decide, before touching "
     "anything, whether the fix is safe to apply unattended \u2014 and a method to prove that claim.",
     size=17, bold=True, color=DARK, spacing=1.22)
notes(s, "If asked for evidence: the literature review has 20+ verified citations with DOIs, and "
         "I deliberately did not quote a figure I could not open and read. Say that \u2014 "
         "examiners respect it more than a confidently wrong statistic.")

# ============================================================== slide 6 ======
s = content_slide("Research questions", "Five questions, each with a way to be proven wrong", 6, 27)
rows = [
    ["RQ", "Question", "Falsified if"],
    ["RQ1", "Does context-aware detection cut false positives without losing recall?", "precision flat or recall drops"],
    ["RQ2", "Can a pre-change risk score predict post-change impact?", "AUROC \u2264 0.5"],
    ["RQ3", "Does autonomy gating reduce unsafe unattended fixes, and at what coverage cost?", "gated arm is no safer than naive"],
    ["RQ4", "Does a policy invariant match a label-tuned threshold?", "floor costs coverage with no safety gain"],
    ["RQ5", "Are applied fixes verifiable and reversible?", "any fix left in place or unrecoverable"],
]
table(s, MARGIN, 2.05, rows, [0.95, 6.55, 3.95], row_h=0.62, size=13)
text(s, MARGIN, 6.1, CONTENT_W, 0.5,
     "Stating the falsification condition up front is deliberate: it stops me fitting the "
     "conclusion to whatever the experiment produced.", size=13, italic=True, color=MUTED)
notes(s, "Do not read all five. Say: 'RQ1 is detection, RQ3 and RQ4 are the safety claim, RQ5 is "
         "the engineering guarantee.' Point at the third column and say that is where the "
         "rigour is.")

# ============================================================== slide 7 ======
s = content_slide("What I have built", "A working prototype, not a proposal", 7, 28)
stages = [
    ("1  Detect", "26 rules across\n10 AWS services"),
    ("2  Score risk", "0\u20131 from pre-change\nobservable signals"),
    ("3  Gate", "auto / approve /\nmanual"),
    ("4  Fix \u00b7 Verify \u00b7 Undo", "atomic, re-scan\nto confirm"),
]
x = MARGIN
for i, (head, body) in enumerate(stages):
    w = 2.45
    h = 1.55
    box = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(2.25),
                             Inches(w), Inches(h))
    box.adjustments[0] = 0.08
    box.fill.solid()
    box.fill.fore_color.rgb = WHITE
    box.line.color.rgb = TEAL
    box.line.width = Pt(1.25)
    box.shadow.inherit = False
    text(s, x + 0.18, 2.45, w - 0.36, 0.35, head, size=14.5, bold=True, color=TEAL)
    text(s, x + 0.18, 2.88, w - 0.36, 0.8, body, size=12, color=MUTED, spacing=1.15)
    if i < 3:
        arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x + w + 0.09),
                                   Inches(2.92), Inches(0.38), Inches(0.24))
        arrow.fill.solid()
        arrow.fill.fore_color.rgb = RGBColor(0x94, 0xA3, 0xB8)
        arrow.line.fill.background()
        arrow.shadow.inherit = False
    x += w + 0.56
bullets(s, MARGIN, 4.2, 11.2, 2.3, [
    ("Rules are data, not code. ", "A sandboxed expression language evaluates them \u2014 "
     "no eval, no imports, unknown calls rejected at load time."),
    ("Every finding is standards-mapped. ", "NIST 800-53 Rev.5, CSA CCM v4.1 and MITRE "
     "ATT&CK for Cloud, so each one is auditable."),
    ("36 files, 72 tests, one dependency. ", "PyYAML. No AWS account, no credentials, "
     "fully reproducible."),
], size=14, gap=10)
notes(s, "If they want a demo, the one-line version: scan a scenario, show the risk breakdown, "
         "show the gate refusing to auto-apply a production permission change. Thirty seconds.")

# ============================================================== slide 8 ======
s = content_slide("Design decisions", "Three choices that make the claim defensible", 8, 28)
card(s, MARGIN, 2.0, 3.6, 3.45, "1. Severity is not risk",
     "Severity comes from the rule. Risk comes from the situation: exposure, how many things "
     "depend on it, whether it is production, and whether the change removes access or only "
     "restricts it. Conflating the two is the bug being studied.", accent=TEAL, size=11.5)
card(s, MARGIN + 3.9, 2.0, 3.6, 3.45, "2. Labels stay out",
     "Scenarios declare which changes would break something. The loader strips that field "
     "before the graph is built, and a test asserts it. A perfect safety score only means "
     "something if the system never saw the answer key.", accent=AMBER, size=11.5)
card(s, MARGIN + 7.8, 2.0, 3.6, 3.45, "3. Fail closed",
     "Rules are attacker-writable configuration. They run in a restricted AST evaluator that "
     "rejects unknown names at load time, not at evaluation time \u2014 a distinction that was "
     "a real bug before I fixed it.", accent=RED, size=11.5)
text(s, MARGIN, 5.85, CONTENT_W, 0.9,
     "Decision 2 is the methodological contribution. Without it, \u201czero unsafe fixes\u201d would "
     "be a tautology \u2014 the system would simply have been told which changes were dangerous.",
     size=14, italic=True, color=MUTED, spacing=1.25)
notes(s, "Spend the most time here. Examiners attack method, not features. The exam-marking "
         "analogy works well: a perfect score is meaningless if the student had the answer key.")

# ============================================================== slide 9 ======
s = content_slide("Results \u00b7 RQ1", "Context removes every false alarm without losing a single real finding", 9, 26)
rows = [
    ["Detection arm", "True +", "False +", "Missed", "Precision", "Recall"],
    ["Attribute-only baseline", "33", "5", "0", "0.868", "1.000"],
    ["Context-aware", "33", "0", "0", "1.000", "1.000"],
]
table(s, MARGIN, 2.1, rows, [4.3, 1.35, 1.35, 1.35, 1.75, 1.4], row_h=0.52, size=14,
      highlight={2})
bullets(s, MARGIN, 4.05, 11.3, 2.2, [
    ("Same 26 rules, same corpus. ", "Only the rule conditions differ, so the comparison is "
     "auditable line by line rather than \u201ctwo different tools\u201d."),
    ("All five baseline errors are explainable. ", "Three ignore a compensating control (the "
     "bucket is public, but Block Public Access already neutralises it); two are duplicates "
     "of a higher-severity finding."),
], size=14.5, gap=12)
notes(s, "The honest caveat: I built both the corpus and the rules, so this demonstrates the "
         "mechanism, it does not estimate field precision. Say that before you are asked.")

# ============================================================== slide 10 =====
s = content_slide("Results \u00b7 RQ3 and RQ4", "Gating cuts unsafe fixes from 10 to zero", 10, 29)
rows = [
    ["Remediation arm", "Fixed unattended", "Coverage", "Unsafe", "Verified"],
    ["A0  fix everything, no gate", "24 / 24", "100%", "10", "24/24"],
    ["A1  risk-gated", "16 / 24", "66.7%", "2", "16/16"],
    ["A2  + never auto-revoke a prod permission", "14 / 24", "58.3%", "0", "14/14"],
]
table(s, MARGIN, 2.0, rows, [5.4, 2.15, 1.45, 1.2, 1.35], row_h=0.5, size=13.5,
      highlight={3})
bullets(s, MARGIN, 4.42, 11.3, 2.2, [
    ("Coverage falling is not failure. ", "A2 does not find fewer problems \u2014 it hands ten of "
     "them to a human instead of acting alone."),
    ("Every applied change was re-scanned. ", "24/24, 16/16 and 14/14 confirmed fixed, with "
     "zero newly introduced findings. Rollback is unit-tested."),
    ("The headline: ", "a hand-written rule \u2014 never unattended-revoke a production "
     "permission \u2014 lands on exactly the same operating point as a threshold tuned on the "
     "hidden labels, without using any labels."),
], size=13.5, gap=8)
notes(s, "This is the slide to slow down on. Real deployments have no labelled outages to tune "
         "against, so an invariant is the only thing you can actually ship. That is the "
         "transferable result.")

# ============================================================== slide 11 =====
s = content_slide("Progress against plan", "Week 1: foundation complete, scope to be signed off", 11, 28)
text(s, MARGIN, 1.98, 5.3, 0.35, "COMPLETE (PHASE 0)", size=11.5, bold=True, color=GREEN)
bullets(s, MARGIN, 2.4, 5.35, 3.6, [
    "Literature search with verified citations and DOIs",
    "Research questions with falsification criteria",
    "Detection, risk model, gating, verification, rollback",
    "26-rule pack mapped to NIST / CIS / ATT&CK",
    "6-scenario labelled corpus with the leakage boundary",
    "Three experiments measured and reproducible",
    "72 passing tests; output byte-identical across runs",
], size=13, gap=9, marker="\u25aa", marker_color=GREEN)
text(s, MARGIN + 6.1, 1.98, 5.3, 0.35, "WEEK 1 ACTIONS", size=11.5, bold=True, color=AMBER)
bullets(s, MARGIN + 6.1, 2.4, 5.3, 3.6, [
    "Re-ran the harness and confirmed every number",
    "Rewritten title and aim in my own words (done)",
    "Scope boundary drafted for sign-off",
    "Current blocker: agreeing the RQ set and scope",
], size=13, gap=9, marker="\u25aa", marker_color=AMBER)
band = s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(MARGIN + 6.1), Inches(5.02),
                          Inches(5.3), Inches(1.55))
band.adjustments[0] = 0.1
band.fill.solid()
band.fill.fore_color.rgb = RGBColor(0xFE, 0xF3, 0xC7)
band.line.color.rgb = RGBColor(0xF5, 0xD0, 0x6B)
band.shadow.inherit = False
text(s, MARGIN + 6.4, 5.22, 4.75, 1.2,
     "Two decisions needed from you:\n1. Sign off the scope boundary (single-cloud, no live account)\n"
     "2. Confirm the ethics route for the corpus work",
     size=12, color=RGBColor(0x78, 0x4B, 0x0F), spacing=1.32)
notes(s, "Be explicit that the artefact is done and the remaining work is validation and writing. "
         "Supervisors worry about students rebuilding code for eight months. Pre-empt that.")

# ============================================================== slide 12 =====
s = content_slide("Next four weeks", "The riskiest test comes in week 3, on purpose", 12, 29)
rows = [
    ["Week", "Work", "Deliverable"],
    ["2", "Ethics check and project registration", "Ethics form or waiver"],
    ["3", "Pilot: 5 real Terraform repos, annotate 20 findings", "\u201cDoes it survive real IaC?\u201d memo"],
    ["3-4", "Add the two missing rule-pack QA tests", "Test count above 75, all green"],
    ["4", "Interim review with supervisor", "Go / no-go on scaling to 30 repos"],
]
table(s, MARGIN, 1.95, rows, [1.15, 6.0, 4.25], row_h=0.54, size=13.5)
band = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(MARGIN), Inches(5.0), Inches(0.05), Inches(1.2))
band.fill.solid()
band.fill.fore_color.rgb = AMBER
band.line.fill.background()
band.shadow.inherit = False
text(s, MARGIN + 0.35, 5.02, 10.9, 1.2,
     "Why week 3 and not week 10: if the rules collapse on real Terraform, that changes the "
     "Results chapter. Better to discover it now, while there is time to fix the rules \u2014 "
     "and a negative result is still a result.",
     size=15.5, bold=False, color=DARK, spacing=1.25)
notes(s, "Show that you have sequenced the highest-risk experiment earliest. That is project "
         "management evidence, which is assessed separately from the technical work.")

# ============================================================== slide 13 =====
s = content_slide("What this does not prove", "Stating the limits before you find them", 13, 30)
bullets(s, MARGIN, 2.0, 11.4, 4.3, [
    ("The corpus is synthetic. ", "Six scenarios built to exercise specific mechanisms. It "
     "demonstrates that the mechanism works; it is not an estimate of field performance."),
    ("Impact labels are declared, not observed. ", "A \u201cwould break\u201d label is a "
     "reasoned failure mode in a fixture, not a production outage I witnessed."),
    ("AUROC 1.0 is a feasibility result. ", "Ten positives is too few for a confidence "
     "interval worth quoting. Perfect separation is partly a consequence of designing the "
     "corpus around the score\u2019s factors."),
    ("No live AWS account, and no user study. ", "I cannot yet claim operators would accept "
     "a 58% automation rate."),
], size=16, gap=20, marker="\u2014", marker_color=MUTED)
notes(s, "This slide buys credibility. Read it before anyone asks. Every one of these has a "
         "matching mitigation in the evaluation plan \u2014 say where.")

# ============================================================== slide 14 =====
s = content_slide("Risks", "What could go wrong, and what I am doing about it", 14, 30)
rows = [
    ["Risk", "Impact", "Mitigation"],
    ["Rules produce many false positives on real IaC", "High", "Pilot in week 3; report the FPs as a finding"],
    ["Scope creep toward multi-cloud or live AWS", "High", "Written scope gate; live testing offered as a named extension"],
    ["Losing time rebuilding code that already works", "High", "Code freeze at end of week 12, bug fixes only"],
    ["Numbers drifting between runs", "Medium", "Deterministic harness; a changed results file fails review"],
]
table(s, MARGIN, 2.05, rows, [5.35, 1.15, 4.9], row_h=0.62, size=13)
text(s, MARGIN, 5.95, CONTENT_W, 0.5,
     "The two I need help with are scope and the ethics route \u2014 both are decisions, not tasks.",
     size=13.5, italic=True, color=MUTED)
notes(s, "Frame risks as managed, not hidden. The scope risk is the real one: an examiner or "
         "supervisor who wants live AWS would double the project and remove the reproducibility "
         "that makes the results defensible.")

# ============================================================== slide 15 =====
s = content_slide("Summary", "Three things to take away", 15, 32)
items = [
    ("01", "Detection is solved; remediation safety is not.",
     "That gap is the research contribution, and it is evidenced by a literature search rather "
     "than an assumption."),
    ("02", "Measured, not asserted.",
     "Zero false alarms against five, and zero unsafe unattended fixes against ten \u2014 from a "
     "prototype with 72 tests and a reproducible harness."),
    ("03", "A policy invariant beats a tuned threshold.",
     "Which matters because production never gives you labelled outages to tune against."),
]
y = 2.0
for num, head, body in items:
    text(s, MARGIN, y - 0.06, 0.9, 0.5, num, size=22, bold=True, color=TEAL)
    text(s, MARGIN + 1.0, y - 0.08, 10.3, 0.45, head, size=18, bold=True, color=DARK)
    text(s, MARGIN + 1.0, y + 0.45, 10.3, 0.75, body, size=13.5, color=MUTED, spacing=1.25)
    y += 1.55
notes(s, "Three sentences. If they remember nothing else, they should remember that detection "
         "was the easy half.")

# ============================================================== slide 16 =====
s = new_slide(DARK)
text(s, MARGIN, 2.5, 10.5, 1.4, "Questions, and a 3-minute demo\nif you would like one",
     size=38, bold=True, color=WHITE, spacing=1.1)
bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(MARGIN), Inches(4.15),
                         Inches(1.6), Inches(0.05))
bar.fill.solid()
bar.fill.fore_color.rgb = TEAL
bar.line.fill.background()
bar.shadow.inherit = False
text(s, MARGIN, 4.5, 9.5, 1.2,
     "Everything shown is in the repository: the prototype, the 26-rule pack, the labelled "
     "corpus, the evaluation harness and the write-up scaffolding.",
     size=15, color=RGBColor(0xCB, 0xD5, 0xE1), spacing=1.35)
notes(s, "Have the demo pre-run in a terminal. The strongest thirty seconds is the dry run "
         "showing a production permission change being escalated instead of applied.")

out = Path(__file__).resolve().parent.parent / "CloudGuard-Week1-Progress.pptx"
prs.save(out)
print(f"wrote {out.name}: {len(prs.slides)} slides, {out.stat().st_size:,} bytes")
