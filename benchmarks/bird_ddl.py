"""
DDL of one BIRD database, cut from the MySQL dump (CREATE TABLE statements of its tables only, as in the dump:
backticks, keys and foreign keys kept), so that Project 1 can document a database it has never seen.

  PYTHONPATH=. python3proj benchmarks/bird_ddl.py financial   ->  schemas/bird_financial.sql
"""
import json
import re
import sys

DUMP = "benchmarks/bird_download/extracted/minidev/MINIDEV_mysql/BIRD_dev.sql"
TABLES = "benchmarks/bird_download/extracted/minidev/MINIDEV/dev_tables.json"


def main(db):
    names = next(t["table_names_original"] for t in json.load(open(TABLES)) if t["db_id"] == db)
    blocks, cur = {}, None
    with open(DUMP, encoding="utf-8", errors="replace") as f:
        for line in f:
            m = re.match(r"CREATE TABLE `([^`]+)` \(", line)
            if m and m.group(1) in names:
                cur = m.group(1)
                blocks[cur] = [line.rstrip("\n")]
                continue
            if cur:
                blocks[cur].append(line.rstrip("\n"))
                if line.startswith(")"):
                    cur = None
    missing = [n for n in names if n not in blocks]
    if missing:
        sys.exit(f"tables not found in the dump: {missing}")
    out = f"schemas/bird_{db}.sql"
    body = "\n\n".join("\n".join(blocks[n]) for n in names)
    open(out, "w", encoding="utf-8").write(f"-- BIRD mini-dev database '{db}' (database BIRD), cut from the MySQL dump.\n\n{body}\n")
    print(f"{out}: {len(names)} tables")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "financial")
