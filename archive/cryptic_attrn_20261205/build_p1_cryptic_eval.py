"""
Condition C (cryptic, ERP-style names): Project 1 scoring of the same 179 attributes graded for B2 (and A), with
the same labels (1 correct, 0.5 partly, 0 wrong, None = abstained: flagged for the steward without a meaning).
Grades are mine (03/12), to be checked by Georgios in the column 'your_label'.

Also writes the Q&A grades of Condition C (evaluation/qa_cryptic_grades.json, dev 45 + held-out 17).

  PYTHONPATH=. python3proj evaluation/build_p1_cryptic_eval.py  ->  docs/evaluation_conditionC.xlsx
"""
import json
import re

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

DOC = "generated_docs/crm_dw_cryptic_documentation.json"
MAP = "evaluation/crm_dw_cryptic.mapping.json"
REF = "docs/evaluation_P1_conditionA.xlsx"          # same 179 attributes, A description and the B2 label
OUT = "docs/evaluation_conditionC.xlsx"
QA = "evaluation/qa_cryptic_grades.json"

# index (row order of REF) -> label; every attribute not listed is 1
GRADES = {
    0: None, 5: None, 57: None, 59: None,
    1: 0.5,     # day of week: 1 = Sunday (data: 1 = Monday)
    7: 0.5,     # month name: right description, generic name 'Attribute 3'
    32: 0,      # channel is_active: 'Attribute 1, currently set to 1'
    42: 0.5,    # is_active_status: 'may indicate whether the status is active'
    50: 0.5,    # product_id named 'Product Code' (duplicate of the real code)
    69: 0, 79: 0, 80: 0, 83: 0,  # generic 'Attribute N' without a meaning and not flagged
    95: 0,      # tax_id documented as National ID
    105: 0.5,   # kyc_status: 'Verification Status' (the KYC term is lost)
    109: 0,     # marketing_consent: 'Attribute 5'
    113: 0,     # scd_is_current documented as SCD Version
    124: 0, 125: 0, 126: 0,      # is_joint_account, scd dates: 'Attribute N'
    131: 0.5,   # campaign_type: 'Channel Type'
    157: 0.5,   # is_primary: 'primary account for the customer' (it is the primary holder of the account)
}
NOTES = {k: v for k, v in [
    (1, "1 = Sunday; data 1 = Monday"), (7, "generic name, right description"), (42, "guessed, generic name"),
    (50, "named Product Code (duplicate)"), (95, "tax id called National ID"), (105, "KYC term lost"),
    (113, "swap with scd_version"), (131, "called Channel Type"), (157, "primary account vs primary holder")]}


def kind(t):
    t = (t or "").upper()
    if t.startswith("TINYINT(1)"):
        return "Boolean flag (TINYINT(1))"
    if t.startswith(("DATE", "TIMESTAMP")):
        return "Date/Time"
    if t.startswith("DECIMAL"):
        return "Amount (DECIMAL)"
    if t.startswith(("INT", "SMALLINT", "BIGINT", "TINYINT")):
        return "Integer (INT/SMALLINT)"
    return "Text (VARCHAR/CHAR)"


def main():
    doc = json.load(open(DOC))
    mp = json.load(open(MAP))
    cols = {(t["table_name"].upper(), c["column_name"].upper()): c for t in doc["tables"] for c in t["columns"]}
    ref = list(openpyxl.load_workbook(REF)["Evaluation P1 - Condition A"].iter_rows(values_only=True))[1:]
    rows = []
    for i, r in enumerate(ref):
        ct, cc = mp[f"{r[0]}.{r[1]}"].upper().split(".")
        c = cols[(ct, cc)]
        rows.append(dict(table=r[0], column=r[1], cryptic=f"{ct}.{cc}", generic=bool(re.fullmatch(r"ATTR\d+", cc)),
                         type=c["data_type"], name=c["inferred_business_name"], desc=c["business_description"],
                         fb=c["needs_human_feedback"], label=GRADES.get(i, 1), A=r[8], B2=r[11], note=NOTES.get(i, "")))

    def score(sel, key="label"):
        n = len(sel)
        ans = [r[key] for r in sel if r[key] is not None]
        return n, len(ans), (sum(ans) / len(ans) if ans else 0), (sum(ans) / n if n else 0), \
            (sum(1 for a in ans if a == 1) / len(ans) if ans else 0)

    n, na, acc, overall, exact = score(rows)
    fb_all = sum(1 for c in cols.values() if c["needs_human_feedback"])
    rels = doc["relationships"]
    summary = [
        ("Measure", "Condition C (cryptic)"),
        ("Coverage (attributes documented)", f"{na}/{n} = {na / n:.1%}"),
        ("Accuracy on documented", f"{acc:.1%} (exact {exact:.1%})"),
        ("Overall (abstention = 0)", f"{overall:.1%}"),
    ]
    for lab, sel in (("Dimension tables", [r for r in rows if r["table"].startswith("dim_")]),
                     ("Fact tables", [r for r in rows if r["table"].startswith("fact_")]),
                     ("Abbreviated names (e.g. TRX_AMT)", [r for r in rows if not r["generic"]]),
                     ("Generic names (ATTRn)", [r for r in rows if r["generic"]])):
        k = score(sel)
        summary.append((f"{lab} (n={k[0]}), overall", f"{k[3]:.1%}"))
    summary += [("Relationships", f"{len(rels)}/45 database FKs"),
                ("Fields sent for feedback (of 244)", f"{fb_all}/{len(cols)}")]
    types = [("Column type", "n", "C overall", "C abstentions")]
    for k in ("Text (VARCHAR/CHAR)", "Integer (INT/SMALLINT)", "Date/Time", "Amount (DECIMAL)", "Boolean flag (TINYINT(1))"):
        sel = [r for r in rows if kind(r["type"]) == k]
        types.append((k, len(sel), f"{score(sel)[3]:.1%}", sum(1 for r in sel if r["label"] is None)))

    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = "Evaluation P1 - Condition C"
    head = ["table", "column", "cryptic_column", "ATTRn", "agent_type", "agent_name", "agent_description",
            "needs_feedback", "proposed_label (Claude)", "your_label", "notes", "A label", "B2 label (yours)"]
    ws.append(head)
    for r in rows:
        ws.append([r["table"], r["column"], r["cryptic"], "yes" if r["generic"] else "", r["type"], r["name"], r["desc"],
                   "yes" if r["fb"] else "", "abstained" if r["label"] is None else r["label"], None, r["note"], r["A"], r["B2"]])
    for c in ws[1]:
        c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="E7E6E6")
    for col, w in zip("ABCDEFGHIJKLM", (24, 24, 18, 7, 14, 28, 60, 9, 12, 10, 30, 8, 10)):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        row[6].alignment = Alignment(wrap_text=True, vertical="top")
        row[9].fill = PatternFill("solid", fgColor="FFF2CC")
    s = wb.create_sheet("Score P1 - C")
    for r in summary + [()] + types:
        s.append(list(r))
    for c in s[1] + s[len(summary) + 2]:
        c.font = Font(bold=True)
    s.column_dimensions["A"].width = 40; s.column_dimensions["B"].width = 26; s.column_dimensions["C"].width = 14
    qa_sheets(wb)
    wb.save(OUT)
    for r in summary + types:
        print(r)


def qa_sheets(wb):
    g = json.load(open(QA))
    summ = wb.create_sheet("Score Q&A - C")
    summ.append(["Set", "Level", "n", "correct (strict)", "lenient"])
    for key, title in (("dev", "Q&A C - dev 45"), ("heldout", "Q&A C - held-out 17")):
        part = g[key]
        rows = list(openpyxl.load_workbook(part["file"]).active.iter_rows(values_only=True))
        ws = wb.create_sheet(title)
        ws.append(["No", "Level", "Question", "Expected", "Status", "Answer", "Correct", "Source of error", "Notes", "your_label"])
        tally = {}
        for r in rows[1:]:
            no = str(r[0]) if key == "dev" else f"H{r[0]}"
            wrong = part["wrong"].get(no)
            lenient = no in part.get("lenient", [])
            ok = 0 if wrong else 1
            ws.append([no, r[1], r[2], r[3], r[4], r[5] or r[6], "lenient" if lenient else ok,
                       wrong[0] if wrong and not lenient else "", (wrong[1] if wrong else part.get("notes", {}).get(no, "")), None])
            t = tally.setdefault(r[1], [0, 0, 0]); t[0] += 1; t[1] += ok; t[2] += ok or lenient
        for c in ws[1]:
            c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="E7E6E6")
        for col, w in zip("ABCDEFGHIJ", (6, 12, 50, 12, 10, 60, 9, 9, 60, 10)):
            ws.column_dimensions[col].width = w
        for lvl, (n, ok, len_) in tally.items():
            summ.append([key, lvl, n, f"{ok}/{n}", f"{len_}/{n}"])
        answer = [v for k, v in tally.items() if k in ("Simple", "Intermediate", "Complex")]
        n = sum(v[0] for v in answer); ok = sum(v[1] for v in answer); len_ = sum(v[2] for v in answer)
        summ.append([key, "EX (answerable)", n, f"{ok}/{n} = {ok / n:.1%}", f"{len_}/{n} = {len_ / n:.1%}"])
        print(key, tally, f"EX {ok}/{n} = {ok / n:.1%}", f"lenient {len_}/{n}")
    for c in summ[1]:
        c.font = Font(bold=True)
    summ.column_dimensions["B"].width = 18; summ.column_dimensions["D"].width = 18; summ.column_dimensions["E"].width = 18


if __name__ == "__main__":
    main()
