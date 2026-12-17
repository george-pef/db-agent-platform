"""
BIRD mini-dev (MySQL) as a public benchmark for the Q&A module (feedback of the work supervisor, 25/11).

  docs    PYTHONPATH=. python3proj benchmarks/bird_build.py docs
          -> benchmarks/bird_docs/<db_id>_documentation.json for the 11 databases, in the format of Project 1:
             business names and descriptions from the human column descriptions shipped with BIRD
             (database_description/*.csv), data types and foreign keys from the MySQL dump, sample values from the
             SQLite copies. This is a HUMAN-WRITTEN semantic layer (it measures the Q&A module, not Project 1).
  subset  PYTHONPATH=. python3proj benchmarks/bird_build.py subset [--n 150]
          -> benchmarks/bird_subset.json: stratified sample by difficulty and database (seed 20261125).

Source files: benchmarks/bird_download/extracted/minidev/ (downloaded from the BIRD project, untrusted data:
only read, never executed here). The MySQL database itself is loaded by the user (see benchmarks/README_BIRD.md).
"""
import csv
import io
import json
import os
import random
import re
import sqlite3
import sys
from collections import defaultdict

ROOT = "benchmarks/bird_download/extracted/minidev"
DUMP = f"{ROOT}/MINIDEV_mysql/BIRD_dev.sql"
OUT = "benchmarks/bird_docs"
SEED = 20261125


def parse_dump():
    """{table: {column: mysql type}}, [(table, column, ref_table, ref_column)] from the CREATE TABLE blocks only."""
    types, fks, cur = {}, [], None
    with open(DUMP, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("INSERT INTO"):
                continue
            m = re.match(r"CREATE TABLE `([^`]+)`", line)
            if m:
                cur = m.group(1)
                types[cur] = {}
                continue
            if cur is None:
                continue
            if line.startswith(")"):
                cur = None
                continue
            m = re.match(r"\s+`([^`]+)` ([a-z]+(?:\([^)]*\))?)", line)
            if m:
                types[cur][m.group(1)] = m.group(2).upper()
            m = re.search(r"FOREIGN KEY \(`([^`]+)`\) REFERENCES `([^`]+)` \(`([^`]+)`\)", line)
            if m:
                fks.append((cur, m.group(1), m.group(2), m.group(3)))
    return types, fks


def read_csv(path):
    raw = open(path, "rb").read()
    for enc in ("utf-8-sig", "cp1252", "latin-1"):
        try:
            return list(csv.DictReader(io.StringIO(raw.decode(enc))))
        except UnicodeDecodeError:
            continue
    return []


def humanize(name):
    return re.sub(r"\s+", " ", re.sub(r"[_]+", " ", name)).strip().title()


def docs():
    tables_meta = json.load(open(f"{ROOT}/MINIDEV/dev_tables.json"))
    types, fks = parse_dump()
    os.makedirs(OUT, exist_ok=True)
    for db in tables_meta:
        db_id, tables = db["db_id"], db["table_names_original"]
        sq = sqlite3.connect(f"{ROOT}/MINIDEV/dev_databases/{db_id}/{db_id}.sqlite")
        sq.text_factory = lambda b: b.decode("utf-8", errors="replace")
        out_tables = []
        for t in tables:
            desc = {}
            p = f"{ROOT}/MINIDEV/dev_databases/{db_id}/database_description/{t}.csv"
            if os.path.exists(p):
                for r in read_csv(p):
                    key = (r.get("original_column_name") or "").strip()
                    if key:
                        desc[key.lower()] = r
            cols = []
            for col, typ in types.get(t, {}).items():
                r = desc.get(col.lower(), {})
                name = (r.get("column_name") or "").strip() or humanize(col)
                parts = [(r.get("column_description") or "").strip()]
                if (r.get("value_description") or "").strip():
                    parts.append("Values: " + re.sub(r"\s+", " ", r["value_description"].strip()))
                samples = []
                if re.search(r"CHAR|TEXT", typ):
                    try:
                        samples = [str(v[0])[:60] for v in sq.execute(
                            f'SELECT DISTINCT "{col}" FROM "{t}" WHERE "{col}" IS NOT NULL LIMIT 3').fetchall()]
                    except sqlite3.Error:
                        samples = []
                cols.append({"column_name": col, "inferred_business_name": name, "data_type": typ, "sample_values": samples,
                             "business_description": " ".join(p for p in parts if p) or name,
                             "needs_human_feedback": False, "feedback_question": None})
            out_tables.append({"table_name": t, "inferred_business_entity": humanize(t),
                               "table_description": f"Table {t} of the {db_id} database (BIRD benchmark).", "columns": cols})
        db_fks = [(a, b, c, d) for a, b, c, d in fks if a in tables and c in tables]
        if not db_fks:          # some databases (card_games) declare no FK in the MySQL dump: use BIRD's dev_tables.json
            names = db["column_names_original"]
            db_fks = [(tables[names[i][0]], names[i][1], tables[names[j][0]], names[j][1]) for i, j in db["foreign_keys"]]
        rels = [{"source_table": a, "source_column": b, "target_table": c, "target_column": d,
                 "relationship_label": f"{humanize(a)} references {humanize(c)}", "relationship_source": "database_fk"}
                for a, b, c, d in db_fks]
        doc = {"tables": out_tables, "overall_summary": f"The {db_id} database of the BIRD benchmark.",
               "requires_human_feedback": False, "relationships": rels}
        json.dump(doc, open(f"{OUT}/{db_id}_documentation.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"{db_id}: {len(out_tables)} tables, {sum(len(t['columns']) for t in out_tables)} columns, {len(rels)} FKs")


def subset(n=150):
    qs = json.load(open(f"{ROOT}/MINIDEV/mini_dev_mysql.json"))
    rnd = random.Random(SEED)
    by = defaultdict(list)
    for q in qs:
        by[(q["difficulty"], q["db_id"])].append(q)
    total = len(qs)
    picked = []
    for key, items in sorted(by.items()):
        k = max(1, round(n * len(items) / total))
        picked += rnd.sample(items, min(k, len(items)))
    rnd.shuffle(picked)
    out = [{"id": f"B{q['question_id']}", "category": q["difficulty"], "db_id": q["db_id"], "question": q["question"],
            "evidence": q["evidence"], "gold_sql": q["SQL"], "expected_behavior": "answer"} for q in picked]
    json.dump(out, open("benchmarks/bird_subset.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    from collections import Counter
    print(len(out), Counter(q["category"] for q in out))


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "docs":
        docs()
    elif cmd == "subset":
        subset(int(sys.argv[sys.argv.index("--n") + 1]) if "--n" in sys.argv else 150)
    else:
        print(__doc__)
