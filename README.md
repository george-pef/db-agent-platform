# Data Intelligence Platform

**Multi-agent LLMs for automated database documentation and natural-language business intelligence**

A platform that takes a relational database it has never seen and makes it usable by people who do not know its
structure. It documents the database automatically, answers questions in plain language with SQL that is checked
before it runs, builds complete dashboards from a one-sentence request, and analyses Greek social-media posts at
the level of aspects (price, quality, scent and so on). Everything is reached through one conversational web
interface and works on any connected MySQL database, without domain-specific code.

Built as a Field Study Project of the MSc in Business Analytics, Athens University of Economics and Business
(AUEB), 2026–2027, with Palowise.ai as industry partner.

---

## Contents

1. [The idea in two sentences](#the-idea-in-two-sentences)
2. [Key results](#key-results)
3. [Architecture](#architecture)
4. [Repository structure](#repository-structure)
5. [Installation](#installation)
6. [Configuration](#configuration)
7. [Usage](#usage)
8. [Evaluation material](#evaluation-material)
9. [Tests](#tests)
10. [Limitations](#limitations)
11. [Academic context](#academic-context)

---

## The idea in two sentences

1. **The documentation is the semantic layer.** Project 1 generates a business description of the database (what
   each column means, how tables relate, how measures may be aggregated), and every other module reads only that
   description. Commercial tools expect people to write this layer by hand; here agents write it and a person
   reviews it.
2. **Language models propose, deterministic code verifies.** Every SQL query is checked by rules before it runs,
   every number in a sentence must exist in the query result, and the system is expected to say "this is not in the
   data" or ask a clarifying question instead of guessing.

## Key results

All figures come from the final evaluation (December 2026); details, caveats and the scoring files are in
`evaluation/` and in the final report.

The same banking warehouse (`crm_dw`, 20 tables, about 10,000 customers and 500,000 transactions) is used at three
levels of naming:

| Condition | Column names | Documentation accuracy (179 attributes) | Q&A, development (39) | Q&A, second held-out set (15) |
|---|---|---|---|---|
| **A**, readable | `customer_id`, `amount` | used as reference | 87.2% | 80.0% (93.3% lenient) |
| **C**, cryptic (ERP-style) | `CUST_ID`, `TRX_AMT` | 99.4% | 79.5% | 80.0% (86.7% lenient) |
| **B2**, anonymised | `column_1`, `column_2` | 64.2% (63.4% ± 2.0 over three runs) | 64.1% | 33.3% |

Q&A figures are execution accuracy with the same, final code. Clarification of ambiguous questions was correct in
every run.

| Other measurements | Result |
|---|---|
| Documentation-quality effect | Questions whose columns are documented correctly: 73% correct under B2; with one wrong column: 0% |
| Semantic aliasing (SQL written in the vocabulary of the documentation) | B2 development set 48.7% → 64–69%, 8 answers fixed, none lost (p = 0.008) |
| Dashboards, correct and appropriate charts | 13% (first version) → 65% (first held-out set) → 97% (second held-out set, partly development) |
| BIRD mini-dev (public benchmark), gpt-4o-mini, 153-question sample | 29.4% without and 52.9% with BIRD's evidence |
| Unseen database (BIRD `financial`) | Columns with meaningful names 97.9% correct; opaque columns `A2`–`A16` 17.9% |
| Privacy mode (personal values never sent to the model) | Cryptic warehouse: 98.9% vs 99.4% with all values; hidden columns 30 / 30 |
| Greek sentiment on 250 real YouTube comments | Accuracy 47% → 63% on the test set after the irony correction (p = 0.0001) |

## Architecture

**Interactive map of all agents:** [Agent Ring](https://george-pef.github.io/db-agent-platform/docs/agent_ring.html)
(click an agent for its role, inputs, outputs, model and the evaluation evidence; source `docs/agent_ring.html`).

**Example dashboards:** [eight requests and every page of the dashboard each one produced](docs/dashboards.md).

```
                         ┌──────────────────────────────────────────┐
  MySQL database ──────► │ Project 1 · Documentation (LangGraph)    │
  (any schema)           │ preprocessor → DDL analyser → selector → │
                         │ profiler → writer (3 drafts + vote) →    │
                         │ verifier → human feedback gate (HITL)    │
                         └───────────────────┬──────────────────────┘
                                             │  semantic layer (JSON + Markdown)
              ┌──────────────────────────────┼──────────────────────────────┐
              ▼                              ▼                              ▼
  ┌───────────────────────┐   ┌───────────────────────────┐   ┌──────────────────────────┐
  │ Project 2 · Q&A       │   │ Project 3 · Dashboards    │   │ Project 4 · Greek ABSA   │
  │ schema linking →      │◄──│ intent → semantic model → │   │ Krikri (local, irony) →  │
  │ 3 SQL candidates →    │   │ planner → Q&A per item →  │   │ GPT-4o-mini (aspects) →  │
  │ SQL checker → repair →│   │ critic → chart rules →    │   │ star schema (social_db)  │
  │ vote → grounded answer│   │ narrator → layout         │   └────────────┬─────────────┘
  └───────────┬───────────┘   └─────────────┬─────────────┘                │ documented like
              └──────────────┬──────────────┘                              │ any other database
                             ▼                                             ▼
                 Conversational web interface (FastAPI + ECharts) ◄────────┘
```

### Project 1: automated documentation (`agents/`, `graph/`, `core/`)

| Agent | Type | What it does |
|---|---|---|
| Documentation preprocessor | deterministic + embeddings | Indexes supporting documents (data dictionaries, notes), if any |
| DDL analyser | LLM (gpt-4o-mini) | Technical baseline: tables, types, keys, constraints |
| Selector | deterministic (LLM fallback) | Groups related tables through foreign keys; infers relationships when none are declared |
| Database profiler | deterministic (SQL) | Samples values, ranges, distinct counts; **privacy mode** hides personal data |
| Documentation writer | LLM, 3 drafts + vote | Business name and description per column; self-consistency vote by name |
| Verifier | deterministic + grounded LLM check | Completeness, keys, consistency with the data; up to two repair rounds |
| Human feedback gate | human in the loop | Data steward answers open questions; answers kept as persistent overrides; best-practice questions; opaque columns always asked |

### Project 2: question answering with verified SQL (`qa/`)

| Agent | Type | What it does |
|---|---|---|
| Indexer | deterministic + embeddings | Semantic catalogue, value index, join graph from the documented relationships |
| Schema linker | LLM + retrieval | Answerable? ambiguous? Relevant columns, literal values, join path |
| Clarification gate / refusal | human in the loop / deterministic | Asks one question, or refuses with the reason |
| SQL generator | LLM, 3 candidates in parallel | Writes SQL in the vocabulary of the documentation (**semantic aliasing**) |
| SQL checker | deterministic, 20 rules | Silent errors: date types, semi-additive measures, chasm and fan traps, unused joins, swapped ratios, missing breakdowns… |
| Refiner / executor | deterministic + LLM fixer | Read-only execution, repair of errors, empty results and checker findings |
| Candidate selector | deterministic | Majority vote on the results, not on the SQL text |
| Answer synthesiser | LLM + grounding check | Every number in the answer must exist in the result |
| Golden examples | deterministic, user in the loop | Verified question/SQL pairs reused as cache, few-shot examples and regression tests |

### Project 3: dashboards (`dashboard/`, `social/pipeline/social_orchestrator.py`)

Intent planner → semantic model (measures, dimensions, dates, from the documentation) → dashboard planner (KPIs and
at least four charts, each with a purpose) → every item answered through Project 2 → consistency critic (does the
result answer the question?) → chart designer (rules, not the model, choose the chart) → narrator and summary
(grounded text) → layout designer (pages of a 12-column grid).

### Project 4: Greek aspect-based sentiment (`social/`)

A local Llama-Krikri-8B model (through Ollama) reads the Greek post and flags irony; GPT-4o-mini confirms the irony
from the text, extracts aspects and scores them; a deterministic step stores posts and aspects in the `social_db`
star schema, which the other projects then analyse like any other database.

## Repository structure

```
agents/              Project 1 agents (DDL analyser, selector, profiler, doc merger, verifier, ...)
graph/               LangGraph workflow and state of Project 1
core/                database connection, vector store, steward overrides, best-practice questions
models/              Pydantic schemas of the documentation
qa/                  Project 2: indexing, agents (schema linker, generator, SQL checker, aliasing, ...), graph,
                     qa_main.py (CLI), run_eval.py (evaluation runner), golden.py (verified examples)
dashboard/           Project 3: semantic model, planner, chart rules, critic, narrator, layout, scorecards
social/              Project 4: Krikri and aspect analysers, post processor, sentiment pipeline, mock generator,
                     and the orchestrator used by the web interface
insights/            earlier insight-briefing module (goal explorer and synthesiser)
ui/index.html        single-page web interface
server.py            FastAPI server (web interface and /api/intelligence)
main.py              interactive run of Project 1 with human feedback
tools/               steward.py (persistent corrections, questions), regression.py (golden-example regression)
schemas/             DDL of the test databases (readable, cryptic, anonymised, social_db, BIRD financial)
generated_docs/      generated documentation (the semantic layers) of every database and condition
evaluation/          question sets with reference SQL, run outputs, grades and the scripts that build the Excel files
benchmarks/          BIRD mini-dev runner, subset, semantic layers built from BIRD's descriptions
tests/               isolated tests (no language model, most without a database)
docs/                architecture guide (Greek), agent ring visualisation, evaluation workbooks
archive/             frozen copies of the code used for each evaluation round
```

## Installation

Requirements: **Python 3.12**, **MySQL 8**, an **OpenAI API key**. Optional: **Ollama** with the Krikri model for
the Greek sentiment module, a LangSmith key for tracing.

```bash
git clone <this repository>
cd db-agent-platform
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # then fill in the keys and the MySQL connection
```

### Databases

The repository contains the DDL of the test databases in `schemas/`, not their data.

- `schemas/schema_1.sql` and `schemas/schema_1_updated.sql` create the banking warehouse `crm_dw`. **They start with
  `DROP DATABASE IF EXISTS crm_dw`**: never run them against a database that holds data you want to keep.
- `schemas/crm_dw_anonymized_2.sql` (Condition B2) and `schemas/crm_dw_cryptic.sql` (Condition C) describe the
  renamed copies of the same tables; `evaluation/build_cryptic_condition.py` builds the cryptic copy from the readable
  tables.
- `evaluation/crm_dw_legal_extension.py` adds the legal debt-recovery tables used to test an unseen business area.
- `schemas/social_db.sql` creates the social-listening database; `social/pipeline/mock_generator.py` fills it with
  synthetic Greek posts through the full sentiment pipeline.
- BIRD mini-dev: see `benchmarks/README_BIRD.md` (download, load into a database named `BIRD`, grant SELECT).

The application user needs only `SELECT` on the analysed databases. Every query the platform generates is checked to
be a read-only `SELECT`.

### Local Greek model (optional)

```bash
ollama pull <Llama-Krikri-8B build>   # then create or tag it locally as "krikri"
ollama serve
```

The sentiment module calls the model named `krikri`; if it is not reachable, the analyser falls back to a neutral
judgement instead of stopping.

## Configuration

All settings are environment variables (`.env`):

| Variable | Used by | Meaning |
|---|---|---|
| `OPENAI_API_KEY` | all modules | OpenAI key |
| `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`, `DB_NAME` | all modules | MySQL connection; `DB_NAME` is the database to analyse |
| `DOCS_DIR` | Project 1 | folder with supporting documents (optional) |
| `P1_PRIVACY=mask` | Project 1 | privacy mode: personal values are never sent to the model |
| `QA_DOC_PATH` | Project 2 | documentation to use (alternative to `--doc`) |
| `QA_ALIAS=0` | Project 2 | switches semantic aliasing off (on by default) |
| `QA_NO_GOLDEN=1` | Project 2 | switches the golden examples off (set by the evaluation runner) |
| `UI_LOG_DIR` | web interface | folder where every dashboard response is stored as JSON |
| `DASHBOARD_WORKERS` | Project 3 | parallel Q&A calls per dashboard |
| `LANGCHAIN_*` | all | LangSmith tracing (optional) |
| `YOUTUBE_API_KEY` | evaluation | collection of real comments for the sentiment evaluation |

## Usage

All commands run from the repository root with `PYTHONPATH=.`.

### 1. Document a database (Project 1)

```bash
# one unattended run; writes generated_docs/<ddl name>_documentation.json and .md
PYTHONPATH=. python evaluation/p1_run.py schemas/crm_dw_cryptic.sql

# same, in privacy mode, without overwriting the existing documentation
P1_PRIVACY=mask PYTHONPATH=. python evaluation/p1_run.py schemas/crm_dw_cryptic.sql --tag private

# interactive run that pauses for the data steward's answers
PYTHONPATH=. python main.py
```

Steward corrections survive every regeneration:

```bash
PYTHONPATH=. python tools/steward.py questions schema_1_updated        # best-practice questions
PYTHONPATH=. python tools/steward.py set crm_dw_cryptic M_CUST ATTR2 --name "Customer Type" \
    --description "Individual or Corporate customer." --reason "ATTR2 holds the customer type"
PYTHONPATH=. python tools/steward.py list crm_dw_cryptic
```

### 2. Ask questions (Project 2)

```bash
PYTHONPATH=. python qa/qa_main.py "How many branches does the bank have?"
PYTHONPATH=. python qa/qa_main.py --doc generated_docs/crm_dw_cryptic_documentation.json "Average satisfaction per channel"
PYTHONPATH=. python qa/qa_main.py                      # interactive mode
```

If a question is ambiguous the system asks in the terminal and continues with your answer.

### 3. Web interface: questions, charts and dashboards

```bash
PYTHONPATH=. python server.py                          # http://localhost:8000
```

Choose the data source, then type a question ("Which region has the most complaints?"), a chart request ("Show me a
pie chart of customers per segment") or a dashboard request ("Dashboard of legal processes by law firm: number of
processes, overdue share, cost and how long they take to complete"). Every chart shows its SQL on request, and every
answer and chart can be marked as correct or wrong, which feeds the golden examples.

### 4. Greek sentiment pipeline (Project 4)

```bash
PYTHONPATH=. python social/pipeline/mock_generator.py   # synthetic posts through the full pipeline (needs Ollama)
```

### 5. Evaluations

```bash
# Project 2 on a question set; writes an Excel file with every answer, its SQL and the reference SQL
PYTHONPATH=. python qa/run_eval.py --doc generated_docs/eval_v2/crm_dw_cryptic_documentation.json --label C
PYTHONPATH=. python qa/run_eval.py --questions evaluation/qa_heldout2_crm_dw.json --label HELDOUT2_A

# public benchmark (after loading BIRD)
PYTHONPATH=. python benchmarks/run_bird.py --evidence
PYTHONPATH=. python benchmarks/run_bird.py --db financial --doc generated_docs/bird_financial_documentation.json --label P1doc

# consistency of the documentation over three runs
PYTHONPATH=. python evaluation/p1_consistency.py run --n 3
PYTHONPATH=. python evaluation/p1_consistency.py analyse

# regression of the golden examples after a change
PYTHONPATH=. python tools/regression.py crm_dw
```

## Evaluation material

| File | Content |
|---|---|
| `evaluation/qa_gold_crm_dw.json` | 45 development questions with reference SQL (simple, joins, complex, ambiguous, unanswerable) |
| `evaluation/qa_heldout_crm_dw.json`, `qa_heldout2_crm_dw.json` | two held-out sets (17 and 18 questions) written after development |
| `evaluation/qa_gold_social_db.json` | questions on the social-listening database |
| `evaluation/QA_evaluation_FINAL.xlsx` | final round: three conditions × three question sets, same code |
| `docs/evaluation_anonymised.xlsx`, `docs/evaluation_conditionC.xlsx` | human scoring of the documentation (179 attributes) and of the Q&A runs; in the public copy the social_db brands appear as Company 1 to 5 |
| `evaluation/P1_consistency.xlsx`, `evaluation/P1_privacy.xlsx` | repeated runs and privacy mode |
| `evaluation/Phase7_dashboard_evaluation.xlsx`, `Heldout2_dashboard_evaluation.xlsx` | dashboard scoring with the rubric (data, chart, insight, coverage, honesty) |
| `docs/evaluation_P1_bird_financial.xlsx`, `benchmarks/bird_results_*.xlsx` | BIRD: documentation of an unseen database and Q&A results |
| `evaluation/*_grades.json` | the grades behind every Excel file, rebuilt by the `build_*.py` scripts |

## Tests

Every correction was made with an isolated test. The tests use fake language models and, apart from a few marked
in their docstring, no database:

```bash
for f in tests/test_*.py; do PYTHONPATH=. python "$f" || echo "FAILED: $f"; done
```

## Limitations

- Every evaluation was scored by a single person; the scoring files are kept so that others can repeat them.
- Most conditions of the final round were run once; repeated runs show a spread of two to four points.
- The instructions of the documentation writer contain examples written while developing on the banking warehouse;
  the BIRD bank is the only test on a database they were not written with.
- Columns whose names say nothing are sent to the steward, but coded values (status A–D, foreign abbreviations) are
  not yet explained.
- The grounding check verifies that a number exists in the data, not that it is attributed to the right entity.
- In privacy mode table and column names and business codes still reach a cloud model; a fully on-premise setup
  would need a local model for every agent.
- The database of a request is selected through a process-wide setting: safe for one user at a time.

## Academic context

Field Study Project, MSc in Business Analytics, Athens University of Economics and Business.

- Student: Georgios Pefanis
- Academic supervisor: Dr. Damianos Chatziantoniou (AUEB)
- Company supervisor: Mr. Panagiotis Tsantilas (Palowise.ai)

The banking warehouse and the social posts are synthetic test data; no client data is included. All rights
reserved; please ask before reusing the code.
