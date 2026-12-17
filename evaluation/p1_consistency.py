"""
Project 1 consistency study (final report): runs the documentation workflow N times on the same anonymised
schema (Condition B2) and measures how stable the generated documentation is.

  run      PYTHONPATH=. python3proj evaluation/p1_consistency.py run --n 3
  analyse  PYTHONPATH=. python3proj evaluation/p1_consistency.py analyse

'run' never loses the documentation used by the evaluations: generated_docs/crm_dw_anonymized_2_documentation.json
(and .md) is copied first and restored at the end; every run is saved as evaluation/p1_runs/run_<k>.json.
The workflow is run without human feedback (the first pause of the human-feedback gate ends the run), which is
the state that was evaluated in the main experiment.

'analyse' compares the runs column by column (179 business attributes = non-key columns, as in the main
evaluation): the business name of a column counts as the same meaning in two runs when the names are identical
after normalisation or semantically similar (embeddings, cosine >= 0.85, the threshold of the self-consistency
vote). It reports the share of attributes with the same meaning in all runs, the share with a majority, the
unresolved columns per run, and the agreement of the relationships. Output: evaluation/P1_consistency.xlsx.
"""
import glob
import json
import os
import re
import shutil
import sys
import time
from itertools import combinations

SCHEMA = "schemas/crm_dw_anonymized_2.sql"
DOC = "generated_docs/crm_dw_anonymized_2_documentation"
RUNS = "evaluation/p1_runs"


def run(n: int):
    from dotenv import load_dotenv
    load_dotenv()
    from core.database import load_docs_from_env
    from graph.workflow import agent_graph
    os.makedirs(RUNS, exist_ok=True)
    backup = {ext: f"{RUNS}/_original_documentation{ext}" for ext in (".json", ".md")}
    for ext, b in backup.items():
        if os.path.exists(DOC + ext) and not os.path.exists(b):
            shutil.copy(DOC + ext, b)
    start = len(glob.glob(f"{RUNS}/run_*.json"))
    try:
        for k in range(start + 1, start + n + 1):
            print(f"\n===== Project 1 consistency run {k} =====")
            t0 = time.time()
            state = {"input_file_path": SCHEMA, "doc_file_paths": load_docs_from_env(), "human_input": "", "feedback_iteration": 0}
            agent_graph.invoke(state, config={"configurable": {"thread_id": f"p1_consistency_{int(t0)}_{k}"}})
            shutil.copy(DOC + ".json", f"{RUNS}/run_{k}.json")
            print(f"  saved {RUNS}/run_{k}.json ({time.time() - t0:.0f} s)")
    finally:
        for ext, b in backup.items():           # the evaluated documentation is always restored
            if os.path.exists(b):
                shutil.copy(b, DOC + ext)
        print("Original documentation restored.")


def _norm(s):
    return re.sub(r"[^a-z0-9]+", " ", (s or "").lower()).strip()


def analyse():
    from dotenv import load_dotenv
    load_dotenv()
    import numpy as np
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from core.embeddings import get_embeddings_batch
    files = sorted(glob.glob(f"{RUNS}/run_*.json"), key=lambda f: int(re.search(r"run_(\d+)", f).group(1)))
    if len(files) < 2:
        sys.exit("Need at least two runs in evaluation/p1_runs/.")
    docs = [json.load(open(f, encoding="utf-8")) for f in files]
    keys = {(r["source_table"], r["source_column"]) for d in docs for r in d.get("relationships", [])}
    names = []                                   # per run: {(table, column): business name}
    for d in docs:
        names.append({(t["table_name"], c["column_name"]): c.get("inferred_business_name") or ""
                      for t in d["tables"] for c in t["columns"]})
    cols = sorted(set.intersection(*[set(n) for n in names]) - keys
                  - {(t, c) for (t, c) in set.intersection(*[set(n) for n in names]) if c == "column_1"})
    texts = sorted({names[i][k] for i in range(len(docs)) for k in cols})
    emb = dict(zip(texts, get_embeddings_batch(texts)))
    same = lambda a, b: _norm(a) == _norm(b) or float(np.dot(emb[a], emb[b]) /
                                                        (np.linalg.norm(emb[a]) * np.linalg.norm(emb[b]) + 1e-9)) >= 0.85
    unresolved = lambda v: "unresolved" in (v or "").lower()
    rows, all_same, majority = [], 0, 0
    for k in cols:
        vals = [names[i][k] for i in range(len(docs))]
        pairs = [same(a, b) and not unresolved(a) and not unresolved(b) for a, b in combinations(vals, 2)]
        agree_all = all(pairs)
        # majority: some value agrees with more than half of the runs
        best = max(sum(same(v, w) and not unresolved(v) for w in vals) for v in vals)
        maj = best > len(vals) / 2
        all_same += agree_all
        majority += maj
        rows.append([k[0], k[1]] + vals + ["yes" if agree_all else "no", "yes" if maj else "no"])
    rel = [{(r["source_table"], r["source_column"], r["target_table"]) for r in d.get("relationships", [])} for d in docs]
    rel_same = len(set.intersection(*rel)) / max(1, len(set.union(*rel)))
    wb = Workbook()
    s = wb.active
    s.title = "Summary"
    s.append(["Project 1 consistency (Condition B2)", f"{len(docs)} runs"])
    s.append(["Attributes compared (non-key columns)", len(cols)])
    s.append(["Same meaning in all runs", f"{all_same}/{len(cols)} = {100 * all_same / len(cols):.1f}%"])
    s.append(["Same meaning in a majority of runs", f"{majority}/{len(cols)} = {100 * majority / len(cols):.1f}%"])
    for i, (f, n) in enumerate(zip(files, names), 1):
        s.append([f"Unresolved columns, run {i}", sum(unresolved(n[k]) for k in cols)])
    s.append(["Relationships identical across runs (Jaccard)", f"{100 * rel_same:.1f}%"])
    s["A1"].font = Font(bold=True)
    c = wb.create_sheet("Per column")
    c.append(["table", "column"] + [f"run {i}" for i in range(1, len(docs) + 1)] + ["same in all", "majority"])
    for r in rows:
        c.append(r)
        if r[-2] == "no":
            for cell in c[c.max_row]:
                cell.fill = PatternFill("solid", fgColor="FFF2CC")
    for cell in c[1]:
        cell.font = Font(bold=True)
    wb.save("evaluation/P1_consistency.xlsx")
    for r in s.iter_rows(values_only=True):
        print(r)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "run":
        run(int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 3)
    elif len(sys.argv) > 1 and sys.argv[1] == "analyse":
        analyse()
    else:
        print(__doc__)
