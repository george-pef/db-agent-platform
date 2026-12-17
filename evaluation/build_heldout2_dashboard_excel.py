"""
Builds evaluation/Heldout2_dashboard_evaluation.xlsx (grades) and evaluation/Heldout2_dashboard_screenshots.docx
(screenshots of every tab, for the annex) from evaluation/heldout2_dashboard_grades.json — step 6b, held-out 2
dashboards (8 requests), scored with the Phase 7 rubric against independent SQL. Re-run after editing the grades.

Run from the project root:  python3proj evaluation/build_heldout2_dashboard_excel.py
"""
import glob
import json
import os

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

g = json.load(open("evaluation/heldout2_dashboard_grades.json", encoding="utf-8"))
ids = [k for k in g if not k.startswith("_")]
HEAD = PatternFill("solid", fgColor="E7E6E6")
WRAP = Alignment(wrap_text=True, vertical="top")
PHASE7 = ["Phase 7 (22/11, 10 requests, code of 22/11)", 10, "94%", "81%", "93%", "65%", "95%", "85%", "9/10", "93%"]

rows = []
for k in ids:
    for t, name, D, V, I, F, note in g[k]["elements"]:
        rows.append((k, t, D, V, I, F, name, note))
is_kpi = lambda r: r[1] == "KPI"
is_chart = lambda r: r[1] not in ("KPI", "note")


def agg(sel, idx):
    v = [r[idx] for r in rows if sel(r) and r[idx] is not None]
    return sum(v), len(v)


def pct(a, b):
    return f"{a:g}/{b:g} = {100 * a / b:.0f}%" if b else "-"


wb = openpyxl.Workbook()
s = wb.active
s.title = "Summary"
s.append(["Held-out 2 dashboards: 8 requests written after the code freeze, scored against independent SQL (09/12/2026)"])
s.append([])
s.append(["Scope", "Dashboards", "KPIs correct (D)", "Charts: correct data (D)", "Charts: appropriate type (V)",
          "Charts: correct AND appropriate", "Chart insights correct (I)", "Coverage of request (R)", "Honest (H)", "Key findings true"])
for scope, flt in (("All", lambda k: True), ("social_db", lambda k: g[k]["db"] == "social_db"),
                   ("crm_dw", lambda k: g[k]["db"] == "crm_dw")):
    dd = [k for k in ids if flt(k)]
    sel = lambda f: (lambda r: flt(r[0]) and f(r))
    kD, cD, cV, I = agg(sel(is_kpi), 2), agg(sel(is_chart), 2), agg(sel(is_chart), 3), agg(sel(is_chart), 4)
    ch = [r for r in rows if flt(r[0]) and is_chart(r) and r[2] is not None]
    both = sum(1 for r in ch if r[2] == 1 and r[3] == 1)
    rr = [g[k]["R"] for k in dd if g[k]["R"] is not None]
    F = (sum(g[k]["findings"][0] for k in dd), sum(g[k]["findings"][1] for k in dd))
    s.append([scope, len(dd), pct(*kD), pct(*cD), pct(*cV), pct(both, len(ch)), pct(*I), pct(sum(rr), 2 * len(rr)),
              f"{sum(g[k]['H'] for k in dd)}/{len(dd)}", pct(*F)])
s.append(PHASE7)
s.append([])
s.append(["Charts per dashboard", "frozen code (06/12, not graded): 22 charts in 8 dashboards; after the fixes: "
          f"{sum(1 for r in rows if is_chart(r))} charts (every dashboard 4-5)"])
s.append(["Main errors", "G-C4 current outstanding balance 360.14M instead of 251.80M (latest date per account with duplicate "
          "dates; also a key finding) · G-S2 'negative posts of Company 2' counted Company 2 and all competitors together · "
          "two over-read insights (G-S1 'consistently highest', G-S3 'negative sentiment drives engagement')"])
s.append(["Method", "Latest run of each request (code of 07-09/12, after fixes found while running these same requests, so "
          "the set is partly development: G-C2, G-C3, G-C4, H-C6 were run again after fixes). D/V/I: 1 correct, 0.5 partly, "
          "0 wrong. H-C6 (churn and lifetime value) has no coverage score: the measures do not exist and the test is whether "
          "the dashboard says so. Scored by Claude against independent SQL; to be reviewed in the 'your' columns."])
s["A1"].font = Font(bold=True, size=12)
for c in s[3]:
    c.font, c.fill, c.alignment = Font(bold=True), HEAD, Alignment(wrap_text=True)
for r in s.iter_rows(min_row=4):
    for c in r:
        c.alignment = WRAP
for col, w in zip("ABCDEFGHIJ", [24, 11, 15, 17, 17, 17, 15, 17, 10, 15]):
    s.column_dimensions[col].width = w

d = wb.create_sheet("Dashboards")
d.append(["Dashboard", "DB", "Request", "R coverage (0-2)", "H honesty (1/0)", "Key findings true", "KPIs correct",
          "Charts correct data", "Charts appropriate", "Charts correct AND appropriate", "Run (JSON)"])
for k in ids:
    x = g[k]
    a, b, v = (agg(lambda r: r[0] == k and is_kpi(r), 2), agg(lambda r: r[0] == k and is_chart(r), 2),
               agg(lambda r: r[0] == k and is_chart(r), 3))
    both = [r for r in rows if r[0] == k and is_chart(r) and r[2] is not None]
    d.append([k, x["db"], x["request"], "n/a" if x["R"] is None else x["R"], x["H"],
              f"{x['findings'][0]:g}/{x['findings'][1]}", f"{a[0]:g}/{a[1]}", f"{b[0]:g}/{b[1]}", f"{v[0]:g}/{v[1]}",
              f"{sum(1 for r in both if r[2] == 1 and r[3] == 1)}/{len(both)}", x["log"]])
for c in d[1]:
    c.font, c.fill, c.alignment = Font(bold=True), HEAD, Alignment(wrap_text=True)
for r in d.iter_rows(min_row=2):
    for c in r:
        c.alignment = WRAP
for col, w in zip("ABCDEFGHIJK", [9, 10, 60, 11, 11, 12, 11, 12, 12, 14, 22]):
    d.column_dimensions[col].width = w

e = wb.create_sheet("Elements")
e.append(["Dashboard", "DB", "Element type", "Element", "D data (1/0.5/0)", "V chart (1/0.5/0)", "I insight (1/0.5/0)",
          "Warning ⚠", "Verification note", "your D", "your V", "your I"])
for k, t, D, V, I, F, name, note in rows:
    e.append([k, g[k]["db"], t, name, D, V, I, F, note, None, None, None])
for c in e[1]:
    c.font, c.fill, c.alignment = Font(bold=True), HEAD, Alignment(wrap_text=True, vertical="top")
for r in e.iter_rows(min_row=2):
    for c in r:
        c.alignment = WRAP
    worst = min([x for x in (r[4].value, r[6].value) if x is not None], default=None)
    fill = {0: "F8CBAD", 0.5: "FFF2CC"}.get(worst)
    if fill:
        for c in r[:9]:
            c.fill = PatternFill("solid", fgColor=fill)
for col, w in zip("ABCDEFGHIJKL", [9, 10, 12, 44, 10, 10, 10, 10, 75, 8, 8, 8]):
    e.column_dimensions[col].width = w
e.freeze_panes = "A2"
wb.save("evaluation/Heldout2_dashboard_evaluation.xlsx")
for r in s.iter_rows(min_row=4, max_row=7, values_only=True):
    print(r)

# ---- screenshots for the annex
from docx import Document
from docx.shared import Cm, Pt

doc = Document()
st = doc.styles["Normal"]
st.font.name, st.font.size = "Times New Roman", Pt(11)
doc.add_heading("Held-out 2 dashboards — screenshots", level=1)
doc.add_paragraph("Eight dashboard requests written after the code freeze (social_db: G-S1 to G-S3; crm_dw: G-C1 to G-C4 "
                  "and H-C6). Every tab of every dashboard, as produced by the latest run of each request.")
for k in ids:
    doc.add_heading(f"{k} — {g[k]['request']}", level=2)
    for f in sorted(glob.glob(f"evaluation/p4_runs/heldout2_v2_screens/{k}_*.png")):
        doc.add_picture(f, width=Cm(16))
        cap = doc.add_paragraph(f"{k}, tab {os.path.basename(f).split('_')[-1].split('.')[0]}")
        cap.runs[0].italic = True
doc.save("evaluation/Heldout2_dashboard_screenshots.docx")
print("saved evaluation/Heldout2_dashboard_evaluation.xlsx and evaluation/Heldout2_dashboard_screenshots.docx")
