"""
Builds evaluation/Phase7_dashboard_evaluation.xlsx from evaluation/phase7_grades.json (Phase 7: formal
evaluation of the dashboard module on 10 held-out requests, 22/11/2026). Re-run after editing the grades.

Run from the project root:  python3proj evaluation/build_phase7_excel.py
"""
import json

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

g = json.load(open("evaluation/phase7_grades.json", encoding="utf-8"))
ids = [k for k in g if k.startswith("H-") and g[k].get("_status") != "not run"]
HEAD = PatternFill("solid", fgColor="E7E6E6")
wb = openpyxl.Workbook()

# ---- elements
ws = wb.active
ws.title = "Elements"
ws.append(["Dashboard", "DB", "Element type", "Element", "D data (1/0.5/0)", "V chart (1/0.5/0)", "I insight (1/0.5/0)",
           "Warning ⚠", "Verification note", "your D", "your V", "your I"])
rows = []
for k in ids:
    for t, name, D, V, I, F, note in g[k]["elements"]:
        rows.append((k, t, D, V, I, F))
        ws.append([k, "social_db" if "-S" in k else "crm_dw", t, name, D, V, I, F, note, None, None, None])
for c in ws[1]:
    c.font, c.fill, c.alignment = Font(bold=True), HEAD, Alignment(wrap_text=True, vertical="top")
for r in ws.iter_rows(min_row=2):
    for c in r:
        c.alignment = Alignment(wrap_text=True, vertical="top")
    fill = {0: "F8CBAD", 0.5: "FFF2CC", None: "EDEDED"}.get(r[4].value)
    if fill:
        for c in r[:9]:
            c.fill = PatternFill("solid", fgColor=fill)
for col, w in zip("ABCDEFGHIJKL", [9, 10, 12, 44, 10, 10, 10, 13, 70, 8, 8, 8]):
    ws.column_dimensions[col].width = w
ws.freeze_panes = "A2"

is_kpi = lambda r: r[1] == "KPI"
is_chart = lambda r: r[1] not in ("KPI", "note")              # includes requested charts that were missing
is_drawn = lambda r: r[1] not in ("KPI", "note", "missing")


def agg(sel, idx):
    v = [r[idx] for r in rows if sel(r) and r[idx] is not None]
    return sum(v), len(v)


def pct(a, b):
    return f"{a:g}/{b} = {100 * a / b:.0f}%" if b else "-"


# ---- dashboards
d = wb.create_sheet("Dashboards")
d.append(["Dashboard", "DB", "Request", "R coverage (0-2)", "H honesty (1/0)", "Key findings true", "KPIs correct",
          "Charts correct data", "Charts appropriate", "Charts correct AND appropriate"])
for k in ids:
    x, rk = g[k], [r for r in rows if r[0] == k]
    a = agg(lambda r: r[0] == k and is_kpi(r), 2)
    b = agg(lambda r: r[0] == k and is_chart(r), 2)
    v = agg(lambda r: r[0] == k and is_drawn(r), 3)
    both = [r for r in rk if is_chart(r) and r[2] is not None]
    d.append([k, "social_db" if "-S" in k else "crm_dw", x["request"], x["R"], x["H"], f"{x['findings'][0]:g}/{x['findings'][1]}",
              f"{a[0]:g}/{a[1]}", f"{b[0]:g}/{b[1]}", f"{v[0]:g}/{v[1]}",
              f"{sum(1 for r in both if r[2] == 1 and r[3] == 1)}/{len(both)}"])
for c in d[1]:
    c.font, c.fill, c.alignment = Font(bold=True), HEAD, Alignment(wrap_text=True)
for col, w in zip("ABCDEFGHIJ", [9, 10, 60, 11, 11, 12, 11, 12, 12, 14]):
    d.column_dimensions[col].width = w

# ---- summary
s = wb.create_sheet("Summary", 0)
s.append(["Phase 7: formal evaluation on 10 held-out dashboard requests (22/11/2026, scored against independent SQL)"])
s.append([])
s.append(["Scope", "Dashboards", "KPIs correct (D)", "Charts: correct data (D)", "Charts: appropriate type (V)",
          "Charts: correct AND appropriate", "Insights correct (I)", "Coverage of request (R)", "Honest (H)", "Key findings true"])
for scope, flt in (("All", lambda k: True), ("social_db", lambda k: "-S" in k), ("crm_dw", lambda k: "-C" in k)):
    dd = [k for k in ids if flt(k)]
    sel = lambda f: (lambda r: flt(r[0]) and f(r))
    kD, cD, cV, I = agg(sel(is_kpi), 2), agg(sel(is_chart), 2), agg(sel(is_drawn), 3), agg(sel(is_drawn), 4)
    ch = [r for r in rows if flt(r[0]) and is_chart(r) and r[2] is not None]
    both = sum(1 for r in ch if r[2] == 1 and r[3] == 1)
    R, H = sum(g[k]["R"] for k in dd), sum(g[k]["H"] for k in dd)
    F = (sum(g[k]["findings"][0] for k in dd), sum(g[k]["findings"][1] for k in dd))
    s.append([scope, len(dd), pct(*kD), pct(*cD), pct(*cV), pct(both, len(ch)), pct(*I), pct(R, 2 * len(dd)),
              f"{H}/{len(dd)}", pct(*F)])
fl = [r for r in rows if r[5]]
s.append([])
s.append(["Warnings (⚠)", f"{sum(r[5] == 'justified' for r in fl)} justified, {sum(r[5] == 'false positive' for r in fl)} false positive"])
s.append(["Not run", "H-C6 (churn / lifetime value: honesty test)"])
s.append(["Scoring", "D/V/I: 1 = correct, 0.5 = partly, 0 = wrong. A requested chart that was not produced counts as a chart with "
                     "D = 0. Two social charts whose SQL was not available are excluded. Scored by Claude against independent "
                     "SQL; to be reviewed in the 'your' columns of the Elements sheet."])
s["A1"].font = Font(bold=True, size=12)
for c in s[3]:
    c.font, c.fill, c.alignment = Font(bold=True), HEAD, Alignment(wrap_text=True)
for col, w in zip("ABCDEFGHIJ", [14, 11, 15, 17, 17, 17, 15, 17, 10, 15]):
    s.column_dimensions[col].width = w
wb.save("evaluation/Phase7_dashboard_evaluation.xlsx")
for r in s.iter_rows(min_row=4, max_row=6, values_only=True):
    print(r)


# =============================================================================================== Q&A held-out (24/11)
q = json.load(open("evaluation/qa_heldout_grades.json", encoding="utf-8"))["questions"]
wb = openpyxl.load_workbook("evaluation/Phase7_dashboard_evaluation.xlsx")
for name in ("QA held-out", "QA held-out summary", "QA report text"):
    if name in wb.sheetnames:
        del wb[name]
WRAP = Alignment(wrap_text=True, vertical="top")
MARK = {"1": "✓", "0": "✗", "lenient": "≈"}
qs = wb.create_sheet("QA held-out")
qs.append(["ID", "Category", "Question", "Gold answer", "A", "A: what happened", "B2", "B2: what happened", "your A", "your B2"])
for r in q:
    qs.append([r[0], r[1], r[2], r[3], MARK[r[4]], r[5], MARK[r[6]], r[7], None, None])
for c in qs[1]:
    c.font, c.fill, c.alignment = Font(bold=True), HEAD, WRAP
for row in qs.iter_rows(min_row=2):
    for c in row:
        c.alignment = WRAP
    for idx in (4, 6):
        fill = {"✗": "F8CBAD", "≈": "FFF2CC"}.get(row[idx].value)
        if fill:
            row[idx].fill = PatternFill("solid", fgColor=fill)
for col, w in zip("ABCDEFGHIJ", [6, 12, 40, 26, 5, 48, 5, 48, 8, 8]):
    qs.column_dimensions[col].width = w
qs.freeze_panes = "A2"

ANS = ("simple", "join", "complex")


def count(i, cats=ANS, ok=("1",)):
    rows_ = [r for r in q if r[1] in cats]
    return sum(r[i] in ok for r in rows_), len(rows_)


summary = wb.create_sheet("QA held-out summary")
summary.append(["Q&A held-out evaluation on crm_dw (17 new questions, current code, 24/11/2026)"])
summary.append([])
summary.append(["Measure", "Condition A", "Condition B2"])
for label, fn in (("Execution accuracy, strict (14 answerable)", lambda i: count(i)),
                  ("Execution accuracy, lenient (right rows, other identifier)", lambda i: count(i, ok=("1", "lenient"))),
                  ("Simple (4)", lambda i: count(i, ("simple",))), ("Join (5)", lambda i: count(i, ("join",))),
                  ("Complex (5)", lambda i: count(i, ("complex",))),
                  ("Clarification (1) and refusal (2)", lambda i: count(i, ("ambiguous", "unanswerable")))):
    a, b = fn(4), fn(6)
    summary.append([label, pct(*a), pct(*b)])
summary.append(["McNemar exact test, A vs B2 (14 paired questions)", "3 correct only under A, 1 only under B2", "p = 0.63 (not significant)"])
summary.append(["For comparison: development set (45 questions, frozen code)", "37 / 39 = 94.9%", "19 / 39 = 48.7%"])
summary["A1"].font = Font(bold=True, size=12)
for c in summary[3]:
    c.font, c.fill = Font(bold=True), HEAD
for col, w in zip("ABC", [55, 28, 28]):
    summary.column_dimensions[col].width = w

TEXT = [
    ("Where this goes", "Section 5.2: replace Table 10 and the paragraph after it with the table and the first three paragraphs below. "
     "The table keeps the number 10 (it now covers both held-out sets), so no other table is renumbered. The last paragraph "
     "replaces the first sentences of 5.2 \"Problems that remain\"."),
    ("Paragraph 1", "The 45 crm_dw questions were used during development, so their results show how well the module answers "
     "questions it has been tuned on. To measure its behaviour on new questions I used two held-out sets written after the "
     "code freeze: 18 questions on social_db, run with the original documentation of that database, and 17 new questions on "
     "crm_dw (4 simple, 5 requiring joins, 5 complex, 1 ambiguous and 2 unanswerable), restricted to the 20 tables of the "
     "original warehouse so that they could also be asked under Condition B2. The reference SQL of every crm_dw question was "
     "executed to confirm that it has a single correct answer. Unlike the main evaluation, the crm_dw held-out runs used the "
     "current version of the code, which includes the additional SQL checks and the other changes made for the dashboard "
     "module after the freeze."),
    ("Table 10", "Table 10. Held-out evaluation (questions written after the code freeze)."),
    ("Table 10 rows", "Measure | social_db (A) | crm_dw, Condition A | crm_dw, Condition B2\n"
     "Execution accuracy, strict | 8 / 14 = 57.1% | 8 / 14 = 57.1% | 6 / 14 = 42.9%\n"
     "Execution accuracy, lenient | 9 / 14 = 64.3% | 10 / 14 = 71.4% | 7 / 14 = 50.0%\n"
     "Simple / join / complex | 2/4, 3/4, 3/6 | 4/4, 3/5, 1/5 | 4/4, 2/5, 0/5\n"
     "Clarification and refusal | 4 / 4 | 3 / 3 | 3 / 3\n"
     "(lenient: the right rows identified by another field, e.g. a status description or an employee key instead of the name)"),
    ("Paragraph 2", "On new questions the accuracy under Condition A falls from 94.9% on the development set to 57.1%, or 71.4% "
     "when answers that identify the right rows by a description or a key are accepted. Simple questions remain fully correct; "
     "the errors appear in joins and above all in complex questions, and they are of a kind the development questions had not "
     "exposed: a requested breakdown that was dropped (customers per region answered with the overall total), an unnecessary "
     "join that silently removed 60% of the transactions, a join on unrelated keys, and a count taken over an already grouped "
     "result. None of these raised a database error, which is why the repair loop did not intervene. This is the clearest "
     "evidence in the project that the 94.9% of the main evaluation reflects tuning on the development questions and should be "
     "read as an upper bound."),
    ("Paragraph 3", "Condition B2 is again lower (42.9%), and the errors that occur only under B2 come from the documentation: the "
     "customer's registration channel was used instead of the channel of the interaction, the campaign budget was added to the "
     "cost of every response, and wrong columns were averaged. On 14 questions the difference between the two conditions is not "
     "statistically significant (McNemar exact test, p = 0.63), so the held-out set confirms the direction of the main result "
     "rather than its size. Clarification and refusal were correct in every case, on both databases and in both conditions, "
     "which makes them the most stable property of the module. Two of the new error types can be detected deterministically "
     "(joins to tables the query does not use, and counts over grouped results) and will be added to the SQL checker before the "
     "final evaluation."),
    ("Problems that remain (5.2)", "The main evaluation used questions that also served for development, and on new questions "
     "the accuracy under Condition A is clearly lower (57.1% to 71.4%), especially for complex questions. Larger held-out sets, "
     "run after the new SQL checks, are planned for the final report, together with a repetition of the oracle condition, which "
     "was run once."),
]
ts = wb.create_sheet("QA report text")
ts.append(["Part", "Text (English, ready to paste)"])
for k, v in TEXT:
    ts.append([k, v])
for c in ts[1]:
    c.font, c.fill = Font(bold=True), HEAD
for row in ts.iter_rows(min_row=2):
    for c in row:
        c.alignment = WRAP
    row[0].font = Font(bold=True)
ts.column_dimensions["A"].width = 24
ts.column_dimensions["B"].width = 120
wb.save("evaluation/Phase7_dashboard_evaluation.xlsx")
for r in summary.iter_rows(min_row=4, values_only=True):
    print(r)
