# BIRD mini-dev (MySQL) — public benchmark for the Q&A module

Prepared 25/11/2026. Data: benchmarks/bird_download/extracted/minidev (downloaded from the BIRD project).

## 1. Load the database (once, MySQL root — the application user cannot create databases)
A NEW database `BIRD` is created. The dump only drops/creates its own 75 tables. Never load it into crm_dw.

    mysql -u root -p -e "CREATE DATABASE BIRD CHARACTER SET utf8mb4;"
    mysql -u root -p BIRD < benchmarks/bird_download/extracted/minidev/MINIDEV_mysql/BIRD_dev.sql
    mysql -u root -p -e "GRANT SELECT ON BIRD.* TO 'dbagent'@'localhost'; FLUSH PRIVILEGES;"

(The dump is 1 GB; loading takes several minutes. If the user exists with another host, use it instead of 'localhost'.)

## 2. Run
    PYTHONPATH=. python3proj benchmarks/run_bird.py --limit 5        # quick check first
    PYTHONPATH=. python3proj benchmarks/run_bird.py                  # 153 questions, no evidence
    PYTHONPATH=. python3proj benchmarks/run_bird.py --evidence       # with BIRD's external-knowledge evidence

## What is measured
Execution accuracy (set of result rows = set of gold rows, as in BIRD) on a stratified sample of 153 of the 500
mini-dev questions (43 simple, 77 moderate, 33 challenging, all 11 databases, seed 20261125). The semantic layer of
each database is built from BIRD's human column descriptions (benchmarks/bird_build.py docs), so the run measures the
question-answering module, not Project 1. Golden examples are switched off. Results above 1,000 rows are capped by
the executor (rare in BIRD).
