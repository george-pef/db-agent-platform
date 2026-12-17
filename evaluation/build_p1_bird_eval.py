"""
Project 1 on a database it has never seen (06/12): BIRD mini-dev 'financial' (Czech bank, columns A2..A16, Czech
codes). The documentation of Project 1 (generated_docs/bird_financial_documentation.json) is scored against the
human column descriptions shipped with BIRD (database_description/*.csv), with the labels of the crm_dw evaluation
(1 correct, 0.5 partly, 0 wrong). Keys are reported apart; A9 is excluded (BIRD itself: "not useful", no meaning).
Grades are mine; Georgios checks them in 'your_label'.

  PYTHONPATH=. python3proj evaluation/build_p1_bird_eval.py  ->  docs/evaluation_P1_bird_financial.xlsx
"""
import csv
import glob
import json
import os
import re

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

DOC = "generated_docs/bird_financial_documentation.json"
DESC = "benchmarks/bird_download/extracted/minidev/MINIDEV/dev_databases/financial/database_description"
OUT = "docs/evaluation_P1_bird_financial.xlsx"

# non-key attributes; every one not listed is 1
GRADES = {
    "account.frequency": (0.5, "frequency right, but of payments; it is how often statements are issued"),
    "district.A4": (0, "'District Code' — it is the number of inhabitants"),
    "district.A5": (0, "'Population' — no. of municipalities with < 499 inhabitants"),
    "district.A6": (0, "'Area Size' — no. of municipalities with 500-1999 inhabitants"),
    "district.A7": (0, "'Number of Schools' — no. of municipalities with 2000-9999 inhabitants"),
    "district.A8": (0, "'District Rank' — no. of municipalities with > 10000 inhabitants"),
    "district.A10": (0, "'Average Income' — ratio of urban inhabitants"),
    "district.A11": (0, "'District Area' — average salary"),
    "district.A12": (0, "'Median House Price' — unemployment rate 1995"),
    "district.A13": (0, "'Crime Rate' — unemployment rate 1996"),
    "district.A14": (0.5, "'Number of Businesses' — entrepreneurs per 1000 inhabitants (concept close, measure not)"),
    "district.A15": (0, "'Average Age of Residents' — no. of committed crimes 1995"),
    "district.A16": (0, "'Employment Rate' — no. of committed crimes 1996"),
}
EXCLUDED = {"district.A9": "BIRD: 'not useful', no description"}
CODED = {  # columns whose values are codes that BIRD explains; did the documentation explain them?
    "account.frequency": "POPLATEK MESICNE / TYDNE / PO OBRATU", "loan.status": "A / B / C / D",
    "order.k_symbol": "POJISTNE / SIPO / LEASING / UVER", "trans.type": "PRIJEM / VYDAJ / VYBER",
    "trans.operation": "VYBER KARTOU / VKLAD / PREVOD Z UCTU / ...", "trans.k_symbol": "POJISTNE / SLUZBY / UROK / ...",
}


def main():
    doc = json.load(open(DOC, encoding="utf-8"))
    human = {}
    for f in glob.glob(os.path.join(DESC, "*.csv")):
        t = os.path.basename(f)[:-4]
        for r in csv.DictReader(open(f, encoding="utf-8-sig", errors="replace")):
            human[f"{t}.{r['original_column_name'].strip()}"] = r
    keys = {f"{r['source_table']}.{r['source_column']}" for r in doc["relationships"]}
    rows = []
    for t in doc["tables"]:
        for c in t["columns"]:
            k = f"{t['table_name']}.{c['column_name']}"
            is_key = k in keys or re.search(r"_id$", c["column_name"]) is not None
            h = human.get(k, {})
            label, note = (None, EXCLUDED[k]) if k in EXCLUDED else GRADES.get(k, (1, ""))
            rows.append(dict(key=k, is_key=is_key, name=c["inferred_business_name"], desc=c["business_description"],
                             fb=c["needs_human_feedback"], samples=", ".join(map(str, c["sample_values"][:3])),
                             human=f"{(h.get('column_name') or '').strip()} — {(h.get('column_description') or '').strip()}".strip(" —"),
                             values=(h.get("value_description") or "").strip().replace("\n", " ")[:300],
                             label=label, note=note))
    attrs = [r for r in rows if not r["is_key"] and r["label"] is not None]
    cryptic = [r for r in attrs if re.fullmatch(r"district\.A\d+", r["key"])]
    named = [r for r in attrs if r not in cryptic]
    sc = lambda rs: sum(r["label"] for r in rs) / len(rs)
    summary = [
        ("Measure", "BIRD financial (unseen by Project 1)"),
        ("Tables / columns", f"{len(doc['tables'])} / {len(rows)}"),
        ("Foreign keys", f"{len(doc['relationships'])}/8 declared"),
        ("Keys (ids) documented correctly", f"{sum(1 for r in rows if r['is_key'])}/{sum(1 for r in rows if r['is_key'])}"),
        ("Attributes scored (A9 excluded)", len(attrs)),
        ("Overall", f"{sc(attrs):.1%}"),
        ("  columns with a name (account.date, loan.amount, trans.type …)", f"{sc(named):.1%} (n={len(named)})"),
        ("  opaque columns district.A2–A16 (right only where the values tell: A2 names, A3 regions)", f"{sc(cryptic):.1%} (n={len(cryptic)})"),
        ("Fields sent to the steward", f"{sum(r['fb'] for r in rows)}/{len(rows)}"),
        ("Coded values explained (BIRD explains them)", f"0/{len(CODED)}"),
    ]
    wb = openpyxl.Workbook()
    ws = wb.active; ws.title = "P1 - BIRD financial"
    ws.append(["column", "key", "agent_name", "agent_description", "needs_feedback", "samples", "BIRD description",
               "BIRD value description", "proposed_label (Claude)", "your_label", "notes"])
    for r in rows:
        ws.append([r["key"], "key" if r["is_key"] else "", r["name"], r["desc"], "yes" if r["fb"] else "", r["samples"],
                   r["human"], r["values"], "excluded" if r["label"] is None else ("" if r["is_key"] else r["label"]),
                   None, r["note"]])
    for c in ws[1]:
        c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="E7E6E6")
    for col, w in zip("ABCDEFGHIJK", (22, 6, 24, 50, 9, 28, 40, 45, 12, 10, 50)):
        ws.column_dimensions[col].width = w
    for row in ws.iter_rows(min_row=2):
        for i in (3, 6, 7, 10):
            row[i].alignment = Alignment(wrap_text=True, vertical="top")
        row[9].fill = PatternFill("solid", fgColor="FFF2CC")
    s = wb.create_sheet("Score", 0)
    for r in summary:
        s.append(list(r))
    s.column_dimensions["A"].width = 62; s.column_dimensions["B"].width = 34
    s["A1"].font = s["B1"].font = Font(bold=True)
    wb.save(OUT)
    for r in summary:
        print(r)


if __name__ == "__main__":
    main()
