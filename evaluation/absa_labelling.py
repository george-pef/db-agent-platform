"""
ABSA evaluation (Project 4) for the final report.

  make   PYTHONPATH=. python3proj evaluation/absa_labelling.py make
         -> evaluation/ABSA_labelling.xlsx: 60 posts (12 per brand, seed 20261125) and every aspect the system
            extracted from them. BLIND: the system's sentiment labels are not in the file, so they cannot
            influence the labeller; the topic and the aspect words are shown because they are what is judged.
  score  PYTHONPATH=. python3proj evaluation/absa_labelling.py score
         -> reads the filled file, compares it with the system's labels in social_db and writes
            evaluation/ABSA_evaluation.xlsx (post-level sentiment, aspect extraction precision/recall/F1,
            topic accuracy, aspect sentiment accuracy and macro-F1, results on ironic vs other posts).

Labelling instructions are in the first sheet of the labelling file.
"""
import random
import sys
from collections import Counter

from dotenv import dotenv_values
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from sqlalchemy import create_engine, text

LABEL_FILE = "evaluation/ABSA_labelling.xlsx"
OUT_FILE = "evaluation/ABSA_evaluation.xlsx"
SEED, PER_BRAND = 20261125, 12
SENT = ["positive", "negative", "neutral"]
HEAD = PatternFill("solid", fgColor="E7E6E6")
FILL = PatternFill("solid", fgColor="FFF2CC")


def engine():
    env = dotenv_values(".env")
    return create_engine(f"mysql+pymysql://{env['DB_USER']}:{env['DB_PASSWORD']}"
                         f"@{env.get('DB_HOST', '127.0.0.1')}:{env.get('DB_PORT', '3306')}/social_db")


def make():
    rnd = random.Random(SEED)
    with engine().connect() as c:
        posts = c.execute(text("SELECT p.post_key, b.brand_name, p.post_text FROM fact_post p JOIN dim_brand b USING(brand_key) "
                               "ORDER BY p.post_key")).all()
        by_brand = {}
        for p in posts:
            by_brand.setdefault(p[1], []).append(p)
        sample = [p for b in sorted(by_brand) for p in rnd.sample(by_brand[b], PER_BRAND)]
        rnd.shuffle(sample)
        keys = [p[0] for p in sample]
        aspects = c.execute(text(
            "SELECT a.aspect_key, a.post_key, t.topic_name, a.aspect_term, a.opinion_term FROM fact_post_aspect a "
            f"JOIN dim_topic t USING(topic_key) WHERE a.post_key IN ({','.join(map(str, keys))}) ORDER BY a.post_key, a.aspect_key")).all()
    wb = Workbook()
    ins = wb.active
    ins.title = "Instructions"
    for line in [
        "ABSA labelling: 60 posts, 12 per brand. Fill only the yellow columns; use the drop-down lists.",
        "",
        "Sheet 'Posts' (one row per post):",
        "  True sentiment: what the author REALLY means (positive / negative / neutral). Irony counts: 'great, my hair fell out' is negative.",
        "  Ironic: yes if the post is ironic or sarcastic, else no.",
        "  Missed aspects: how many aspects the author talks about that are NOT listed for this post in sheet 'Aspects' (0 if none).",
        "",
        "Sheet 'Aspects' (one row per aspect the system extracted):",
        "  Aspect correct: yes if the author really talks about this aspect (the words make sense as an aspect of the product/brand).",
        "  Topic correct: yes if the topic (Pricing, Quality, Packaging, Scent, Ingredients, Availability, Customer Service, Brand Image) fits.",
        "  True sentiment: the sentiment the author expresses about THIS aspect (positive / negative / neutral).",
        "  If 'Aspect correct' is no, leave the other two empty.",
        "",
        "The system's own sentiment labels are deliberately not shown. When finished, save and run:",
        "  PYTHONPATH=. python3proj evaluation/absa_labelling.py score",
    ]:
        ins.append([line])
    ins.column_dimensions["A"].width = 140
    ins["A1"].font = Font(bold=True)

    ps = wb.create_sheet("Posts")
    ps.append(["post_key", "Brand", "Post", "True sentiment", "Ironic", "Missed aspects"])
    for k, b, t in sample:
        ps.append([k, b, t, None, None, None])
    a = wb.create_sheet("Aspects")
    a.append(["aspect_key", "post_key", "Topic (system)", "Aspect words (system)", "Opinion words (system)",
              "Aspect correct", "Topic correct", "True sentiment"])
    for row in aspects:
        a.append(list(row) + [None, None, None])
    for sh, widths, yellow in ((ps, [9, 11, 90, 15, 9, 14], "DEF"), (a, [10, 9, 16, 30, 40, 14, 13, 15], "FGH")):
        for col, w in zip("ABCDEFGH", widths):
            sh.column_dimensions[col].width = w
        for cell in sh[1]:
            cell.font, cell.fill = Font(bold=True), HEAD
        for r in range(2, sh.max_row + 1):
            for col in yellow:
                sh[f"{col}{r}"].fill = FILL
            for cell in sh[r]:
                cell.alignment = Alignment(wrap_text=True, vertical="top")
        sh.freeze_panes = "A2"
    dv_sent = DataValidation(type="list", formula1='"positive,negative,neutral"', allow_blank=True)
    dv_yes = DataValidation(type="list", formula1='"yes,no"', allow_blank=True)
    dv_n = DataValidation(type="whole", operator="between", formula1="0", formula2="10", allow_blank=True)
    for dv in (dv_sent, dv_yes, dv_n):
        ps.add_data_validation(dv)
    dv_sent.add(f"D2:D{ps.max_row}"); dv_yes.add(f"E2:E{ps.max_row}"); dv_n.add(f"F2:F{ps.max_row}")
    dv_s2, dv_y2 = (DataValidation(type="list", formula1='"positive,negative,neutral"', allow_blank=True),
                    DataValidation(type="list", formula1='"yes,no"', allow_blank=True))
    a.add_data_validation(dv_s2); a.add_data_validation(dv_y2)
    dv_y2.add(f"F2:G{a.max_row}"); dv_s2.add(f"H2:H{a.max_row}")
    wb.save(LABEL_FILE)
    print(f"{LABEL_FILE}: {len(sample)} posts, {len(aspects)} aspects")


def _f1(gold, pred, labels=SENT):
    out = {}
    for l in labels:
        tp = sum(g == l and p == l for g, p in zip(gold, pred))
        fp = sum(g != l and p == l for g, p in zip(gold, pred))
        fn = sum(g == l and p != l for g, p in zip(gold, pred))
        pr = tp / (tp + fp) if tp + fp else 0.0
        rc = tp / (tp + fn) if tp + fn else 0.0
        out[l] = (pr, rc, 2 * pr * rc / (pr + rc) if pr + rc else 0.0, sum(g == l for g in gold))
    present = [l for l in labels if out[l][3]]
    macro = sum(out[l][2] for l in present) / max(1, len(present))
    acc = sum(g == p for g, p in zip(gold, pred)) / max(1, len(gold))
    return acc, macro, out


def score():
    wb = load_workbook(LABEL_FILE, data_only=True)
    posts = [r for r in wb["Posts"].iter_rows(min_row=2, values_only=True) if r[0] and r[3]]
    aspects = [r for r in wb["Aspects"].iter_rows(min_row=2, values_only=True) if r[0] and r[5]]
    if not posts:
        sys.exit("No labelled posts yet.")
    with engine().connect() as c:
        sys_post = dict(c.execute(text("SELECT post_key, sentiment_overall FROM fact_post")).all())
        sys_asp = dict(c.execute(text("SELECT aspect_key, sentiment FROM fact_post_aspect")).all())
    norm = lambda v: (str(v or "").strip().lower())
    gold_p = [norm(r[3]) for r in posts]
    pred_p = [norm(sys_post.get(r[0])) for r in posts]
    acc_p, f1_p, per_p = _f1(gold_p, pred_p)
    ironic = [norm(r[4]) == "yes" for r in posts]
    acc_iron = (sum(g == p for g, p, i in zip(gold_p, pred_p, ironic) if i) / max(1, sum(ironic)))
    acc_plain = (sum(g == p for g, p, i in zip(gold_p, pred_p, ironic) if not i) / max(1, len(ironic) - sum(ironic)))
    correct = [r for r in aspects if norm(r[5]) == "yes"]
    missed = sum(int(r[5]) for r in posts if isinstance(r[5], (int, float)))
    prec = len(correct) / max(1, len(aspects))
    rec = len(correct) / max(1, len(correct) + missed)
    f1_ext = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
    topic_acc = sum(norm(r[6]) == "yes" for r in correct) / max(1, len(correct))
    sent_rows = [r for r in correct if norm(r[7]) in SENT]
    acc_a, f1_a, per_a = _f1([norm(r[7]) for r in sent_rows], [norm(sys_asp.get(r[0])) for r in sent_rows])
    out = Workbook()
    s = out.active
    s.title = "Summary"
    rows = [
        ["ABSA evaluation (Project 4)", f"{len(posts)} posts, {len(aspects)} extracted aspects labelled"],
        ["Post sentiment: accuracy", f"{100 * acc_p:.1f}%"],
        ["Post sentiment: macro-F1", f"{100 * f1_p:.1f}%"],
        ["Post sentiment accuracy on ironic posts", f"{100 * acc_iron:.1f}% ({sum(ironic)} posts)" if sum(ironic) else "- (no ironic posts)"],
        ["Post sentiment accuracy on the other posts", f"{100 * acc_plain:.1f}% ({len(ironic) - sum(ironic)} posts)"],
        ["Aspect extraction: precision", f"{100 * prec:.1f}% ({len(correct)}/{len(aspects)})"],
        ["Aspect extraction: recall", f"{100 * rec:.1f}% ({missed} aspects missed)"],
        ["Aspect extraction: F1", f"{100 * f1_ext:.1f}%"],
        ["Topic assignment accuracy (correct aspects)", f"{100 * topic_acc:.1f}%"],
        ["Aspect sentiment: accuracy", f"{100 * acc_a:.1f}% ({len(sent_rows)} aspects)"],
        ["Aspect sentiment: macro-F1", f"{100 * f1_a:.1f}%"],
    ]
    for r in rows:
        s.append(r)
    s.append([])
    s.append(["Per class", "Post P / R / F1 (n)", "Aspect P / R / F1 (n)"])
    for l in SENT:
        fmt = lambda t: f"{100 * t[0]:.0f} / {100 * t[1]:.0f} / {100 * t[2]:.0f} ({t[3]})"
        s.append([l, fmt(per_p[l]), fmt(per_a[l])])
    s["A1"].font = Font(bold=True)
    s.column_dimensions["A"].width = 48
    s.column_dimensions["B"].width = 36
    s.column_dimensions["C"].width = 30
    cm = out.create_sheet("Confusion (posts)")
    cm.append(["gold \\ system"] + SENT)
    cnt = Counter(zip(gold_p, pred_p))
    for g in SENT:
        cm.append([g] + [cnt[(g, p)] for p in SENT])
    out.save(OUT_FILE)
    for r in rows:
        print(r)


if __name__ == "__main__":
    {"make": make, "score": score}.get(sys.argv[1] if len(sys.argv) > 1 else "", lambda: print(__doc__))()
