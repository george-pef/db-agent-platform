# Data Intelligence Platform — Οδηγός Business & Αρχιτεκτονικής

> Για τον Γιώργο (FSP, MSc Business Analytics ΟΠΑ × Palowise.ai). Στόχος: να ξέρεις **τι** κάνει το σύστημα, **γιατί** είναι
> φτιαγμένο έτσι, **πώς** ρέουν τα δεδομένα από την ερώτηση μέχρι το chart, και **τι** να απαντήσεις αν σε ρωτήσουν.
> Κατάσταση κώδικα: 30/10/2026. Όπου γράφω αριθμούς αποτελεσμάτων, λέω και από πού προέρχονται και πόσο αξιόπιστοι είναι.

---

## Περιεχόμενα
1. [Το business πρόβλημα](#1-το-business-πρόβλημα)
2. [Η κεντρική ιδέα (η «θέση» της διπλωματικής)](#2-η-κεντρική-ιδέα)
3. [Η εικόνα του συνόλου](#3-η-εικόνα-του-συνόλου)
4. [Project 1 — Αυτόματο documentation βάσεων](#4-project-1--αυτόματο-documentation)
5. [Project 2 — Ερωτήσεις σε φυσική γλώσσα (Text-to-SQL)](#5-project-2--qa-text-to-sql)
6. [Project 4 — Social intelligence & ABSA](#6-project-4--social-intelligence--absa)
7. [Το σύστημα Dashboard (καρδιά του προϊόντος)](#7-το-σύστημα-dashboard)
8. [Ένα αίτημα από την αρχή ως το τέλος](#8-ένα-αίτημα-από-την-αρχή-ως-το-τέλος)
9. [Το UI](#9-το-ui)
10. [Αξιοπιστία: πώς ελέγχουμε ότι τα νούμερα είναι σωστά](#10-αξιοπιστία)
11. [Αποτελέσματα & evaluation](#11-αποτελέσματα--evaluation)
12. [Σχεδιαστικές αποφάσεις και βιβλιογραφία](#12-σχεδιαστικές-αποφάσεις-και-βιβλιογραφία)
13. [Περιορισμοί & γνωστά θέματα](#13-περιορισμοί--γνωστά-θέματα)
14. [Πώς τρέχει — εντολές, αρχεία, tests](#14-πώς-τρέχει)
15. [Πιθανές ερωτήσεις επιτροπής (με απαντήσεις)](#15-πιθανές-ερωτήσεις-επιτροπής)
16. [Γλωσσάρι](#16-γλωσσάρι)

---

## 1. Το business πρόβλημα

**Το πλαίσιο.** Η Palowise.ai κάνει social media intelligence και brand monitoring: μαζεύει posts για brands, βγάζει sentiment
και δίνει στους πελάτες της αναλύσεις. Όπως κάθε εταιρεία δεδομένων, έχει **βάσεις που δεν τις καταλαβαίνει εύκολα ένας νέος
αναλυτής**: εκατοντάδες στήλες, ονόματα όπως `column_17`, ανωνυμοποιημένα δεδομένα πελατών, ελάχιστο documentation.

**Τα τρία business προβλήματα που λύνει η πλατφόρμα:**

| # | Πρόβλημα | Σήμερα | Με την πλατφόρμα |
|---|---|---|---|
| 1 | «Τι σημαίνει αυτή η βάση;» | Μέρες/εβδομάδες με data engineer | Αυτόματο documentation σε λεπτά (Project 1) |
| 2 | «Θέλω ένα νούμερο, δεν ξέρω SQL» | Ticket στην ομάδα δεδομένων, αναμονή | Ερώτηση σε φυσική γλώσσα, απάντηση με SQL που φαίνεται (Project 2) |
| 3 | «Θέλω εικόνα / dashboard για μια συνάντηση» | Ώρες σε BI εργαλείο | Dashboard από μια πρόταση, με KPIs, charts, ευρήματα (Dashboard) |

**Οι χρήστες.** (α) Business users (account managers, marketing, management) που θέλουν απαντήσεις χωρίς SQL,
(β) αναλυτές που θέλουν γρήγορο πρώτο draft που μπορούν να ελέγξουν (βλέπουν το SQL, κατεβάζουν CSV),
(γ) η ίδια η εταιρεία όταν παραλαμβάνει νέα βάση πελάτη (onboarding).

**Η value proposition σε μία πρόταση.** *«Συνδέεις μια άγνωστη βάση, την καταλαβαίνει μόνη της, και μετά απαντά σε ερωτήσεις
και φτιάχνει dashboards — και κάθε νούμερο που δείχνει έχει ελεγχθεί απέναντι στα πραγματικά δεδομένα.»*

**Γιατί το «ελεγμένο» είναι το business διαφοροποιητικό.** Τα γενικά LLMs (ChatGPT κ.λπ.) γράφουν SQL, αλλά (1) δεν ξέρουν τι
σημαίνει η βάση σου, (2) κάνουν «λογικά» αλλά λάθος joins και μέσους όρους, (3) γράφουν insights με νούμερα που δεν υπάρχουν.
Σε business περιβάλλον **ένα λάθος νούμερο σε dashboard κοστίζει περισσότερο από ένα dashboard που λείπει**. Γι' αυτό το
σύστημα είναι χτισμένο γύρω από ντετερμινιστικούς ελέγχους (βλ. §10) και λέει ειλικρινά «αυτό δεν υπάρχει στα δεδομένα».

---

## 2. Η κεντρική ιδέα

> **Το documentation που παράγει το Project 1 είναι το *semantic layer* όλων των υπολοίπων.**

Semantic layer = η «μετάφραση» της βάσης σε business έννοιες: τι είναι μετρική (π.χ. ποσό συναλλαγής), τι είναι διάσταση
(π.χ. περιοχή), πώς ενώνονται οι πίνακες, πώς πρέπει να συναθροίζεται κάθε μέτρο. Τα εμπορικά εργαλεία (dbt MetricFlow, Cube,
Snowflake Cortex Analyst) απαιτούν να το γράψει **άνθρωπος**. Εδώ το **παράγουν agents αυτόματα** από τη βάση.

Γιατί έχει σημασία — με αποδείξεις από τα δικά μας πειράματα:

1. **Q&A με καλό vs αυτόματο documentation σε ανωνυμοποιημένη βάση:** Condition A (κανονικά ονόματα) 37/39 = 94.9%
   execution accuracy, Condition B2 (`column_N` + αυτόματο doc) 20/39 = 51.3%. Το **74% των λαθών του B2 οφείλεται σε λάθη του
   documentation**, όχι του Q&A (Fisher p = 3.3e-6: όταν όλες οι στήλες της ερώτησης είναι σωστά τεκμηριωμένες, B2 = 76.9%).
2. **Dashboard πριν/μετά διόρθωση documentation (social_db):** ίδιος κώδικας, μόνο διορθωμένο doc → σωστά charts από
   4/19 (21%) σε 11/19 (58%).
3. **Στο B2 λείπει ολόκληρη η διάσταση «Branch»** από το dashboard, επειδή το P1 την άφησε «(unresolved)». Το dashboard βλέπει
   μόνο ό,τι τεκμηρίωσε το P1.

Άρα: **η ποιότητα του P1 καθορίζει άμεσα την ποιότητα των P2/P4** — αυτό είναι το νήμα της διπλωματικής.

---

## 3. Η εικόνα του συνόλου

```
                ┌───────────────────────────── MySQL ──────────────────────────────┐
                │  crm_dw (τράπεζα, 20 πίνακες, 585k συναλλαγές)   social_db (posts) │
                └───────────────┬───────────────────────────────────────┬──────────┘
                                │ DDL + δείγματα + FK                   │ SQL (read-only)
                                ▼                                       │
  ┌────────────────────── PROJECT 1: Documentation ──────────────┐      │
  │ docs_preprocessor → ddl_analyzer → selector → db_profiler →  │      │
  │ fk_inference → doc_merger (self-consistency) → verifier →    │      │
  │ human_feedback_gate                                          │      │
  └───────────────┬──────────────────────────────────────────────┘      │
                  ▼  generated_docs/<schema>_documentation.json         │
      ┌───────────────────────── SEMANTIC LAYER ──────────────────┐     │
      │ business names, περιγραφές, τύποι, δείγματα, relationships │     │
      └──────┬──────────────────────────────┬─────────────────────┘     │
             ▼                              ▼                           │
  ┌──── PROJECT 2: Q&A (LangGraph) ───┐   ┌─── DASHBOARD (dashboard/) ───┐
  │ indexing → schema linking →       │◄──┤ semantic model → planner →   │
  │ refuse / clarify → 3 SQL          │   │ Q&A ανά στοιχείο → chart     │
  │ candidates → lint → execute/fix → │──►│ spec → narrator + critic     │
  │ selection → grounded answer       │   └──────────────┬───────────────┘
  └────────────────┬──────────────────┘                  │
                   ▼                                     ▼
       ┌──────────── ORCHESTRATOR (social/pipeline/social_orchestrator.py) ────────────┐
       │ intent planner: question | chart | dashboard  (+ multi-turn enrichment)       │
       └──────────────────────────────┬────────────────────────────────────────────────┘
                                      ▼
                    FastAPI server.py (/api/intelligence)  →  ui/index.html (ECharts)

  PROJECT 4 (social/): Krikri (τοπικό ελληνικό LLM) + GPT-4o-mini ABSA → γεμίζει το social_db
```

**Τεχνολογίες.** Python 3.12, LangGraph/LangChain (ροή agents), OpenAI (gpt-4o για planning/SQL, gpt-4o-mini για
κείμενα/fixes, text-embedding-3-small για αναζήτηση), Krikri-8B μέσω Ollama (ελληνικά), MySQL + SQLAlchemy, Pydantic v2
(structured outputs), FastAPI, ECharts (charts στο browser).

**Δύο βάσεις — δύο domains — ο ίδιος κώδικας.** Το σημαντικό αρχιτεκτονικό χαρακτηριστικό: **δεν υπάρχει πουθενά
hardcoded «brand», «sentiment», «πελάτης», «συναλλαγή»** στη λογική. Όλη η γνώση domain έρχεται από το documentation. Γι' αυτό
το ίδιο σύστημα δουλεύει σε social_db, crm_dw και στην ανωνυμοποιημένη crm_dw (B2).

---

## 4. Project 1 — Αυτόματο documentation

**Είσοδος:** μια βάση (DDL + δεδομένα), προαιρετικά συνοδευτικά έγγραφα (`DOCS_DIR`).
**Έξοδος:** `generated_docs/<schema>_documentation.json` (+ `.md`), με ανά στήλη: `inferred_business_name`,
`business_description`, `data_type`, `sample_values`, `needs_human_feedback`, και λίστα `relationships` (FK).

**Ροή (LangGraph, `graph/workflow.py`):**

| Βήμα | Agent | Τι κάνει | Γιατί |
|---|---|---|---|
| 1 | `docs_preprocessor` | Διαβάζει έγγραφα, φτιάχνει vector store (RAG) | Αν υπάρχει υλικό, να χρησιμοποιηθεί |
| 2 | `ddl_analyzer` | Διαβάζει το DDL (πίνακες, τύποι, constraints) | Ο τύπος στήλης είναι αξιόπιστη πληροφορία |
| 3 | `selector` | Ομαδοποιεί πίνακες ανά συνδεσιμότητα FK (clusters) | MAC-SQL ιδέα: μικρά, σχετικά κομμάτια στο LLM |
| 4 | `db_profiler` | Δείγματα τιμών, min/max, distinct, date ranges | Οι τιμές αποκαλύπτουν το νόημα ανωνυμοποιημένων στηλών |
| 5 | `fk_inference` | Συμπεραίνει relationships που δεν είναι δηλωμένα | Πολλές βάσεις δεν έχουν δηλωμένα FK |
| 6 | `doc_merger` | LLM γράφει business όνομα/περιγραφή ανά στήλη, σε batches, με **self-consistency k=3** (πλειοψηφία) και glossary ανά cluster | Μειώνει τυχαία λάθη/hallucinations |
| 7 | `verifier` | Ντετερμινιστικοί έλεγχοι (κάθε στήλη υπάρχει, τύποι από DDL, κ.λπ.) | Το LLM δεν ελέγχει τον εαυτό του αξιόπιστα |
| 8 | `human_feedback_gate` | Ό,τι είναι αβέβαιο → ερώτηση σε άνθρωπο (interrupt) | Human-in-the-loop όπου χρειάζεται |

**Αποτελέσματα (Condition B2, ανθρώπινη βαθμολόγηση, 179 attributes):** coverage 95.5%, accuracy στα απαντημένα 67.3%,
overall 64.2%, **FK precision/recall 100% (45/45)**. Καλύτερα στα κείμενα/ακέραιους (~81%), χειρότερα σε ποσά (41%) και
booleans (39%). Τυπικά λάθη: μπέρδεμα γειτονικών στηλών ίδιου τύπου (is_weekend↔is_holiday, opening↔closing balance).

**Το curated documentation του social_db** (`evaluation/curate_social_db_doc.py`): παίζει τον ρόλο του human feedback —
διορθώσαμε 79/79 στήλες με βάση profiling (κλίμακες, τύποι, «δεν συλλέγεται, μη χρησιμοποιείς»). Το πρωτότυπο κρατιέται στο
`generated_docs/archive/`.

---

## 5. Project 2 — Q&A (Text-to-SQL)

**Τι κάνει:** ερώτηση σε φυσική γλώσσα → SQL → εκτέλεση → απάντηση με νούμερα από τα δεδομένα. Ή **άρνηση** («δεν υπάρχει
στη βάση») ή **διευκρινιστική ερώτηση** όταν η ερώτηση είναι διφορούμενη.

### 5.1 Indexing (μία φορά ανά documentation, cache στο `qa_cache/`)
- **Semantic catalog:** embedding για κάθε στήλη από business όνομα + περιγραφή + δείγματα → αναζήτηση «ποιες στήλες
  ταιριάζουν στην ερώτηση», ακόμα και όταν τα ονόματα είναι `column_17`.
- **Value index:** όλες οι τιμές κατηγορικών στηλών (≤100 distinct) → «το 'Κρήτη' είναι τιμή του region».
- **Join graph:** γράφος πινάκων **μόνο από τα relationships του documentation** → διαδρομές join.
- Το cache ακυρώνεται αυτόματα όταν αλλάζει το documentation (hash περιεχομένου).

### 5.2 Ο γράφος (LangGraph, `qa/graph/qa_workflow.py`)
```
schema_linking ─ μη απαντήσιμη ─► unanswerable (ευγενική άρνηση) ─► END
               ─ διφορούμενη ──► clarification_gate (ρωτά τον χρήστη) ─► schema_linking
               ─ καθαρή ───────► sql_generation (3 candidates) ─► refinement ─► selection ─► synthesis ─► END
```
- **Schema linking:** αξιολόγηση ερώτησης (απαντήσιμη; διφορούμενη; πολυπλοκότητα) + σχετικές στήλες + value matches +
  joins. Δύο βελτιώσεις του Οκτωβρίου:
  - `mask_attribute_names`: η λέξη «brand» μέσα στο «per **Brand** Name» δεν γίνεται φίλτρο `topic_category='brand'`
    (ήταν κρυφό bug που χαλούσε αριθμούς από την αρχή).
  - `explicit_columns`: αν η ερώτηση γράφει `table.column`, η στήλη μπαίνει υποχρεωτικά (χρειάζεται για τα retries του critic).
- **SQL generation:** 3 υποψήφια SQL με κανόνες (direct join, ημερομηνίες, μετρικές, flags, «NOT_ANSWERABLE» αν δεν υπάρχει).
- **Refinement:** πρώτα **SQL lint** (§10), μετά εκτέλεση· αν σφάλμα ή 0 γραμμές → LLM fixer με το μήνυμα λάθους (μέχρι 2 φορές).
- **Selection:** self-consistency στα **αποτελέσματα** — κερδίζει το αποτέλεσμα που συμφωνούν οι περισσότεροι υποψήφιοι.
- **Synthesis:** κείμενο απάντησης + **grounding check**: κάθε αριθμός στο κείμενο πρέπει να υπάρχει στα rows.
- `qa/runner.py`: τρέχει κάθε ερώτηση σε **νέο thread** (διόρθωσε bug διαρροής state μεταξύ ερωτήσεων) και χειρίζεται τα interrupts.

---

## 6. Project 4 — Social intelligence & ABSA

- **social_db:** star schema — `fact_post` (1 γραμμή/post, sentiment −1..+1, likes, retweets), `fact_post_aspect` (1 γραμμή/
  aspect mention, η μόνη σύνδεση με topics), `fact_sentiment_daily` (pre-aggregated ανά brand/ημέρα), διαστάσεις brand, topic,
  date, platform, language. 5 brands (Company 1 = own, 4 ανταγωνιστές), 753 posts, Ιούν–Οκτ 2026.
- **⚠ Τα δεδομένα είναι συνθετικά (AI mock, `is_mock=1`)** — σκόπιμα, για να υπάρχει υλικό. Μελλοντικά: πραγματικά δεδομένα από
  πλατφόρμα και anonymization των brands.
- **Pipeline ABSA (hybrid):** `krikri_analyzer` (Krikri-8B τοπικά, ελληνική ειρωνεία/σαρκασμός/slang) → `absa_analyzer`
  (GPT-4o-mini: μετάφραση, aspects, sentiment ανά aspect, σύνθεση με το context του Krikri) → `post_processor` → social_db.
  Γιατί hybrid: τα πολύγλωσσα μοντέλα παρερμηνεύουν ελληνική ειρωνεία («πολύ ωραία τιμή 🙄»).

---

## 7. Το σύστημα Dashboard

Ο κώδικας είναι στο πακέτο `dashboard/` και καλείται από τον orchestrator. Είναι **schema-agnostic**: ο ίδιος κώδικας για
οποιαδήποτε τεκμηριωμένη βάση.

### 7.1 Orchestrator (`social/pipeline/social_orchestrator.py`)
1. Φορτώνει το index της βάσης (`build_or_load_index`).
2. **Intent planner** (gpt-4o, ReAct-style): `question` / `chart` / `dashboard`, + ρητός τύπος chart, οντότητες (π.χ. Company 1), πλήθος charts.
   Αν αποτύχει (π.χ. δίκτυο) → **σφάλμα**, όχι σιωπηλή «question» (bug που βρήκαμε στο baseline).
3. **Multi-turn:** «show me the second chart as a line chart» → το ιστορικό έχει αριθμημένα KPI/charts με τις ερωτήσεις τους,
   ένα LLM ξαναγράφει το μήνυμα αυτοτελώς.
4. Δρομολόγηση: question → Q&A graph · chart → 1 στοιχείο · dashboard → πλήρες pipeline.

### 7.2 Semantic model (`dashboard/semantic_model.py`) — ντετερμινιστικό, χωρίς LLM
Από το documentation φτιάχνει την «περιγραφή του τι μπορεί να αναλυθεί»:
- **Ρόλος κάθε στήλης:** key · time · time_part · measure (sum ή avg) · flag · category · text · technical · constant · unusable.
  (Π.χ. «Replies (not collected)» → unusable· «Satisfaction Score» → measure/avg· «Region» → category.)
- **Fact vs dimension πίνακες**, grain («one row per post»), **pre-aggregated** πίνακες (κρύβονται από τον planner αν υπάρχει
  λεπτομερής πίνακας, για να μη γίνονται «μέσοι όροι μέσων όρων»).
- **Ποιες διαστάσεις είναι προσβάσιμες από κάθε fact** (BFS στα many→one relationships).
- `to_prompt()`: κείμενο σε business όρους (χωρίς ονόματα πινάκων) για τον planner — social 2.4k, crm 7k χαρακτήρες.

### 7.3 Dashboard planner (`dashboard/planner.py`) — LLM + ντετερμινιστικός έλεγχος
gpt-4o παράγει **DashboardPlan**: τίτλος, 3–4 KPIs, 3–6 charts, το καθένα με **σκοπό** (comparison / ranking / trend /
composition / distribution / relationship), και λίστα **not_available** (ό,τι ζητήθηκε αλλά δεν υπάρχει, π.χ. «risk score»).
Βασικοί κανόνες: μόνο μετρικές του semantic model · όχι «which X has the highest» ως chart · ποσοστά όταν οι ομάδες έχουν
διαφορετικό μέγεθος · διασταύρωση όταν ζητούνται 2 διαστάσεις · σύγκριση «A vs B» = split, όχι φίλτρο · όχι «last month» με
σχέση με το σήμερα · ποικιλία σκοπών.
Μετά, `validate_plan()` (κώδικας): αφαιρεί στοιχεία με μη διαθέσιμα πεδία, διπλότυπα, διορθώνει σκοπούς, και κάνει
«per Brand» → «per Brand Name» (η κύρια ιδιότητα της διάστασης).

### 7.4 Εκτέλεση ανά στοιχείο (`dashboard/pipeline.py`)
Κάθε KPI/chart = μία ερώτηση που περνά από **τον ίδιο Q&A graph του Project 2** (4 παράλληλα threads, checkpointer στη μνήμη).
Άρα κληρονομεί άρνηση, lint, refinement, selection. Αν ο Q&A ζητήσει διευκρίνιση, απαντάμε αυτόματα με τον σκοπό του στοιχείου.

### 7.5 Chart spec (`dashboard/chart_spec.py`) — κανόνες, όχι LLM
Ο **τύπος chart αποφασίζεται από τα δεδομένα και τον σκοπό**, όπως στα Show Me / Draco:

| Σχήμα αποτελέσματος | Chart |
|---|---|
| 1 γραμμή × 1 αριθμός | KPI |
| χρόνος (+ κατηγορία) | line (πολλές σειρές, pivot στον server) |
| 2 κατηγορίες (3–20 × 3–20) + αριθμός | heatmap |
| κατηγορία + μέσος όρος/score | **dot plot** (zoomed άξονας — οι μπάρες από το 0 κρύβουν διαφορές) |
| ≤6 κατηγορίες + άθροισμα, σύγκριση | column |
| πολλές κατηγορίες / ranking | οριζόντια μπάρα (top 15) |
| μερίδια που αθροίζουν 100 / ≤6 κομμάτια | doughnut |
| βαθμός 1–10 + πλήθος | histogram (columns) |
| 2 συνεχείς αριθμοί | scatter |

Επίσης: format τιμών (percent / score / integer / money), ένωση year+month σε περίοδο (και ελληνικά ονόματα μηνών), κλειδιά
(`*_key`) ως κατηγορίες, highlight της οντότητας του αιτήματος.

### 7.6 Narrator & critic (`dashboard/narrator.py`)
- **Narrator** (gpt-4o): τίτλος + insight 1–2 προτάσεων ανά στοιχείο, **μόνο** με αριθμούς από τα δεδομένα.
- **Grounding critic:** ο ίδιος ντετερμινιστικός έλεγχος του Q&A· αποτυχία → 1 retry με τα λάθη· ξανά αποτυχία → ουδέτερο
  κείμενο χωρίς αριθμούς + ⚠. Scores γραμμένα ως % απορρίπτονται.
- **Executive summary («Key findings»):** 2–3 bullets από **μόνο επαληθευμένα** στοιχεία, με grounding σε όλα τα rows.

### 7.7 Consistency critic (`check_consistency` στο pipeline) — «απαντά το αποτέλεσμα στην ερώτηση;»
Ντετερμινιστικοί έλεγχοι πάνω στο αποτέλεσμα, που επιστρέφουν **όλα** τα προβλήματα μαζί για **ένα retry**:
ζητήθηκε ποσοστό αλλά τιμές >100 · μερίδια που δεν αθροίζουν 100 · trend χωρίς άξονα χρόνου ή ένα μόνο νούμερο · αδύνατα έτη
(π.χ. 2191) · όλα μηδέν · όλες οι γραμμές επίπεδες · ζητήθηκε «per Region» αλλά δεν εμφανίζεται καμία τιμή region (με οδηγία
`table.column` και διαδρομή join από το documentation). Αν το retry αποτύχει, κρατάμε το πρώτο αποτέλεσμα με ⚠ — ποτέ σιωπηλά.

---

## 8. Ένα αίτημα από την αρχή ως το τέλος

**«Give me a dashboard of customer complaints by region and channel»** (crm_dw)

1. **UI** → `POST /api/intelligence {input, schema:"crm_dw", conversation_history}`.
2. **Intent** = dashboard, 5 charts.
3. **Semantic model**: fact «Customer Interaction» (6.000 γραμμές), measures (satisfaction score avg, duration avg, share
   resolved), attributes Interaction Type ['Complaint', …], dimensions Geography (Region), Channel (Channel Name) …
4. **Planner**: KPIs (σύνολο παραπόνων, μέσο satisfaction, % resolved), charts: παράπονα ανά Region (ranking), ανά Channel,
   **Region × Channel** (διασταύρωση), satisfaction ανά Region, μηνιαίο trend, μερίδιο ανά κανάλι.
5. **Q&A ×8 παράλληλα**: π.χ. «number of interactions with Interaction Type 'Complaint' per Region and Channel Name» →
   schema linking βρίσκει region (μέσω branch/customer → geography) και channel → 3 SQL → lint (π.χ. fan-trap) → εκτέλεση →
   επιλογή.
6. **Chart spec**: Region×Channel → heatmap · satisfaction ανά Region → dot plot · μηνιαίο → line · μερίδιο → doughnut.
7. **Critic**: π.χ. το μερίδιο βγήκε με το *preferred_channel του πελάτη* (BR/WEB…) → «ζητήθηκε Channel Name — group by
   dim_channel.channel_name, join fact_customer_interaction.channel_key = dim_channel.channel_key» → retry → σωστό.
8. **Narrator** + **summary**: insights και key findings, όλα με νούμερα που υπάρχουν στα αποτελέσματα.
9. **UI**: dashboard σε μία οθόνη, tabs, ⚠ όπου κάτι δεν πέρασε έλεγχο.

Χρόνος: ~20–60 δευτερόλεπτα (κυρίως οι κλήσεις LLM).

---

## 9. Το UI (`ui/index.html`)

- **Chat + dashboards** στην ίδια συνομιλία, επιλογή βάσης, ιστορικό sessions (localStorage).
- **Dashboard χωρίς scroll:** γεμίζει το ορατό ύψος· header (τίτλος, βάση, περίοδος δεδομένων, πλήθος, ώρα) · KPI strip ·
  **tabs**: *Overview* (key findings + τα 2 πρώτα charts), επόμενα tabs ανά 2 charts (όνομα από τον σκοπό: Trends, Comparison…),
  *Notes* (τι δεν εμφανίστηκε και γιατί, πώς επαληθεύονται τα νούμερα). Charts σχεδιάζονται όταν ανοίγει το tab.
- **Ανά chart:** ✓ approve / ✕ exclude (human-in-the-loop), μενού ⋯: View SQL (modal), CSV, PNG, αλλαγή τύπου chart.
- **Copy summary**, **Expand** (πλήρης οθόνη για παρουσίαση), **Export PDF** (όλα τα tabs, εκτός των excluded).
- Μορφοποίηση αριθμών (%, χιλιάδες, M), highlight οντότητας, προειδοποιήσεις ⚠ με εξήγηση.

---

## 10. Αξιοπιστία

Η φιλοσοφία: **τα LLM προτείνουν, ο κώδικας ελέγχει** (Huang et al. 2024: τα LLM δεν διορθώνουν τον εαυτό τους χωρίς
εξωτερικό, ελέγξιμο σήμα). Τα επίπεδα ελέγχου:

| Επίπεδο | Τι ελέγχει | Πού |
|---|---|---|
| Documentation verifier | κάθε στήλη τεκμηριωμένη, τύποι από DDL | P1 `verifier` |
| SQL lint (πριν την εκτέλεση) | 7 κανόνες: DATE-TYPE, SEMI-ADDITIVE, FISCAL, **CHASM-TRAP**, **FAN-TRAP**, **DOC-AGGREGATION**, **MONTH-WITHOUT-YEAR** | `qa/agents/sql_lint.py` |
| Execution feedback | σφάλμα SQL / 0 γραμμές → fixer | `refiner.py` |
| Self-consistency | 3 SQL, κερδίζει το αποτέλεσμα με τη μεγαλύτερη συμφωνία | `candidate_selector.py` |
| Grounding | κάθε αριθμός κειμένου υπάρχει στα rows | `answer_synthesizer`, `narrator` |
| Consistency | το αποτέλεσμα απαντά στην ερώτηση (§7.7) | `dashboard/pipeline.py` |
| Human-in-the-loop | approve/exclude, SQL ορατό | UI |

**Τα δύο πιο σημαντικά join λάθη (γιατί τα αναφέρει η βιβλιογραφία):**
- **Chasm trap:** δύο πίνακες «πολλά» ενώνονται μέσω κοινού «ένα» (posts ↔ brand ↔ aspects) → κάθε γραμμή πολλαπλασιάζεται
  (είδαμε «12.744 αρνητικά» ενώ υπήρχαν 950 aspects συνολικά).
- **Fan trap:** μέσος όρος/άθροισμα στήλης του «ένα» αφού έχει γίνει join με «πολλά» (posts με 3 aspects μετράνε 3 φορές).
Ο έλεγχος διαβάζει την πληθικότητα από τα relationships του documentation — άρα δουλεύει και σε `column_N` βάση.
**Σε ~300 SQL του P2 evaluation: 0 ψευδώς θετικά**, και έπιασε 3 SQL που ήταν όντως λάθος.

---

## 11. Αποτελέσματα & evaluation

> Η βαθμολόγηση των dashboards έγινε **από εμένα (Claude) με κρίση, όχι με ρουμπρίκα**, και τα 10 αιτήματα S1–S5/C1–C5
> χρησιμοποιήθηκαν για **ανάπτυξη** → τα ποσοστά δείχνουν τάση, όχι τελικό αποτέλεσμα. Η επίσημη αξιολόγηση (φάση 7) θέλει
> ρουμπρίκα και **νέα** αιτήματα.

**Project 2 (Q&A, 45 ερωτήσεις, 20/10, κώδικας παγωμένος):**
| Συνθήκη | Execution accuracy (39 απαντήσιμες) | Clarify/refuse (6) | Σύνολο |
|---|---|---|---|
| A (κανονικά ονόματα) | 37/39 = 94.9% | 6/6 | 43/45 = 95.6% |
| B2 (`column_N` + αυτόματο doc) | 20/39 = 51.3% | 6/6 | 26/45 = 57.8% |
McNemar A vs B2 p = 7.6e-5. Επιπλέον runs (A_run2/3, B2_run2/3, B2-oracle, SOCIAL_run1) για consistency βαθμολογούνται στη
web συνομιλία.

**Dashboard — εξέλιξη (ίδια 10 αιτήματα, δική μου κρίση):**
| Έκδοση | Σωστά & κατάλληλα charts | Σημείωση |
|---|---|---|
| Baseline (αρχικός κώδικας) | 5/38 (13%) | όροι social σε CRM, ×100 counts, λάθος charts |
| + διορθωμένο documentation (μόνο social) | 4/19 → 11/19 | χωρίς αλλαγή κώδικα |
| v2 (νέα αρχιτεκτονική) | 19/35 (54%) | KPIs 21/23 |
| v2b (+lint, critic) | 26/30 (87%) | KPIs 15/17 |
Αυτή η σειρά είναι ουσιαστικά ένα **ablation**: documentation → lint → αρχιτεκτονική → critics.

**Μετά από feedback σε browser (25–30/10):** διορθώθηκαν: value-linking bug («brand»), επίπεδες/μηδενικές σειρές, μερίδια,
λάθος κανάλι (preferred vs interaction), ποικιλία charts, KPIs, layout χωρίς scroll.

---

## 12. Σχεδιαστικές αποφάσεις και βιβλιογραφία

| Απόφαση | Γιατί | Αναφορά |
|---|---|---|
| Documentation = semantic layer | Τα εμπορικά semantic layers είναι χειροποίητα· εδώ αυτόματα | dbt MetricFlow, Cube, Snowflake Cortex Analyst |
| Clusters πινάκων στο P1 | Μικρό, σχετικό context ανά κλήση LLM | MAC-SQL |
| Self-consistency (P1 και SQL) | Πλειοψηφία μειώνει τυχαία λάθη | Wang et al. 2022 |
| Πολλαπλά SQL + selection | Ποικιλία υποψηφίων + επιλογή | CHASE-SQL |
| Execution-guided fixing | Το σφάλμα της βάσης είναι αντικειμενικό σήμα | CHASE-SQL, Reflexion |
| Ντετερμινιστικοί critics αντί για «LLM, έλεγξε τον εαυτό σου» | Self-correction χωρίς εξωτερικό σήμα δεν βοηθά | Huang et al. 2024 |
| Chasm/fan-trap lint με granularity graph | Συχνότερα «σιωπηλά» λάθη LLM-SQL | Snowflake Cortex Analyst |
| Planner → IR (σχέδιο) → εκτέλεση | Δομημένο ενδιάμεσο αντί για ελεύθερο κείμενο | NL2Dashboard (2601.06126) |
| Πολλαπλές οπτικές (σκοποί) | Πιο πλούσια dashboards | Data-to-Dashboard (2505.23695), LIDA |
| LLM για σημασιολογία, κανόνες για chart | Αξιόπιστη, ελέγξιμη επιλογή γραφήματος | Draco (Moritz 2019), Show Me (Mackinlay 2007), 2509.05721 |
| Dot plot για μέσους όρους | Οι μπάρες από το 0 κρύβουν μικρές διαφορές | Cleveland & McGill 1984 |
| Grounding κάθε αριθμού | «Αριθμοί μόνο από εκτέλεση» | RAGAS (faithfulness) |
| Hybrid Krikri + GPT-4o-mini | Ελληνική ειρωνεία | — |

---

## 13. Περιορισμοί & γνωστά θέματα

1. **Συνθετικά social δεδομένα** (`is_mock=1`)· τα συμπεράσματα για brands δεν είναι πραγματικά.
2. **Ασυνέπεια στο crm_dw:** `is_resolved` και `interaction_outcome='Resolved'` διαφωνούν → «resolved» βγαίνει 21% ή 77%
   ανάλογα με τη στήλη που διαλέγει το LLM (το ίδιο φάνηκε στο P2, Q13). Πρόβλημα δεδομένων, όχι συστήματος — αλλά το σύστημα
   δεν το ανιχνεύει.
3. **Το grounding ελέγχει ότι ένας αριθμός υπάρχει στα δεδομένα, όχι σε ποιον αποδίδεται.** Βρήκαμε «Company 1: 950 mentions»
   (το 950 ήταν το σύνολο όλων των brands) και «Company 3 best in Scent» (ήταν η Company 5). Μετριάστηκε με έτοιμα υπολογισμένα
   μέγιστα/ελάχιστα (COMPUTED FACTS) και κανόνα απόδοσης, αλλά **δεν είναι ντετερμινιστικός έλεγχος**.
   Οι μέσοι όροι σε πολύ μικρά δείγματα εμφανίζονται κανονικά (το tooltip δείχνει τις γραμμές), αλλά δεν σχολιάζονται στα insights.
4. **Μη ντετερμινισμός LLM:** το ίδιο αίτημα μπορεί να δώσει λίγο διαφορετικό dashboard· οι critics πιάνουν πολλά αλλά όχι όλα.
5. **Κανένα ιστορικό SCD** στα δεδομένα (όλες οι εγγραφές current) → οι κανόνες «current version» δεν μετρήθηκαν.
6. **Η ποιότητα εξαρτάται από το documentation** (αυτό είναι και η θέση της διπλωματικής): στο B2 λείπει το Branch.
7. **Αξιολόγηση dashboards** μέχρι στιγμής με δική μου κρίση σε development αιτήματα (κίνδυνος overfitting).
8. **Τεχνικά:** το `DB_NAME` αλλάζει ως global env ανά αίτημα (όχι ασφαλές για πολλούς ταυτόχρονους χρήστες)· δεν υπάρχει
   authentication· read-only χρήστης βάσης προτείνεται (υπάρχει ήδη μπλοκάρισμα εντολών εγγραφής στον executor)· κόστος/χρόνος
   LLM ~20–60 s ανά dashboard.

---

## 14. Πώς τρέχει

```bash
cd ~/db-agent-platform
python3proj server.py                          # http://localhost:8000
python3proj main.py                            # Project 1 (documentation της DB_NAME του .env)
python3proj qa/qa_main.py "ερώτηση"            # Project 2 από terminal
PYTHONPATH=. python3proj qa/run_eval.py --label A_run4      # P2 evaluation → Excel
PYTHONPATH=. python3proj evaluation/p4_baseline.py --label X # 10 dashboard αιτήματα → evaluation/p4_runs/
```
`python3proj` = alias για Python 3.12 (python.org). Απαιτεί `.env` με OpenAI key και στοιχεία MySQL.

**Χάρτης κώδικα:**
| Φάκελος/αρχείο | Ρόλος |
|---|---|
| `main.py`, `agents/`, `graph/` | Project 1 |
| `qa/` | Project 2 (indexing, agents, graph, runner, run_eval) |
| `dashboard/` | semantic_model, planner, pipeline (+ critics), chart_spec, narrator |
| `social/` | orchestrator, intent planner, ABSA (Krikri/GPT) |
| `server.py`, `ui/index.html` | API και UI |
| `generated_docs/` | documentation (semantic layer) |
| `evaluation/` | gold ερωτήσεις, αποτελέσματα, scripts αξιολόγησης |
| `tests/` | απομονωμένα tests (χωρίς LLM/DB) |
| `archive/` | προηγούμενες εκδόσεις (για σύγκριση/διπλωματική) |

**Tests** (`PYTHONPATH=. python3proj tests/<όνομα>.py`): sql_lint_fantrap, sql_lint_aggregation, value_masking,
semantic_model, planner_validation, chart_spec, consistency_critic, narrator_critic, ui_render — όλα περνούν (30/10).

---

## 15. Πιθανές ερωτήσεις επιτροπής

**«Γιατί όχι απλώς ChatGPT με το schema;»** — Γιατί (α) σε ανωνυμοποιημένη βάση το schema δεν λέει τίποτα (B2: 51% vs A: 95%),
(β) τα LLM κάνουν σιωπηλά λάθη (chasm traps, μέσοι όροι μέσων όρων) που δεν φαίνονται, (γ) εφευρίσκουν αριθμούς στα insights.
Το σύστημα προσθέτει semantic layer, ντετερμινιστικούς ελέγχους και ειλικρινή άρνηση.

**«Πώς ξέρετε ότι ένα νούμερο είναι σωστό;»** — Κάθε αριθμός προέρχεται από SQL που φαίνεται· το κείμενο ελέγχεται ότι
περιέχει μόνο αριθμούς από τα αποτελέσματα· τα join και οι συναθροίσεις ελέγχονται πριν την εκτέλεση· το αποτέλεσμα ελέγχεται
ότι απαντά στην ερώτηση. Ό,τι δεν περνά, σημαίνεται ⚠.

**«Τι γίνεται αν το documentation είναι λάθος;»** — Τα λάθη μεταφέρονται (το δείξαμε: 74% των λαθών του B2). Γι' αυτό υπάρχει
human-in-the-loop στο P1 και το curated doc του social_db έδειξε +37 μονάδες στα σωστά charts.

**«Είναι γενικεύσιμο;»** — Ο ίδιος κώδικας δουλεύει σε δύο διαφορετικά domains και σε ανωνυμοποιημένη εκδοχή· καμία λέξη domain
δεν είναι hardcoded. Ο έλεγχος joins διαβάζει πληθικότητα από τα relationships, όχι από ονόματα.

**«Γιατί κανόνες για τα charts και όχι LLM;»** — Ελέγξιμοι, επαναλήψιμοι, βασισμένοι στη βιβλιογραφία οπτικοποίησης (Draco/Show Me)·
το LLM το χρησιμοποιούμε όπου χρειάζεται σημασιολογία (τι να ρωτήσουμε, πώς να το πούμε).

**«Πώς αξιολογήσατε;»** — P1: ανθρώπινη βαθμολόγηση 179 attributes · P2: 45 gold ερωτήσεις, execution accuracy, A vs B2,
McNemar/Fisher · Dashboards: σταδιακό ablation σε 10 αιτήματα· η τελική αξιολόγηση με ρουμπρίκα σε νέα αιτήματα είναι επόμενο βήμα.

**«Ποιο είναι το business όφελος;»** — Χρόνος από ερώτηση σε απάντηση: από ticket/ημέρες σε δευτερόλεπτα· onboarding νέας βάσης
πελάτη χωρίς data engineer· αξιόπιστα νούμερα με διαφάνεια (SQL, CSV) που ένας αναλυτής μπορεί να ελέγξει.

**«Κόστος;»** — ~10–30 κλήσεις LLM ανά dashboard (gpt-4o για planning/SQL, gpt-4o-mini για κείμενα)· τα indexes γίνονται cache.

---

## 16. Γλωσσάρι

| Όρος | Σημασία |
|---|---|
| Semantic layer | Business περιγραφή της βάσης: μετρικές, διαστάσεις, joins, κανόνες συνάθροισης |
| Fact / dimension | Πίνακας γεγονότων (συναλλαγές, posts) / πίνακας περιγραφής (πελάτης, περιοχή) |
| Grain | Τι αντιπροσωπεύει μία γραμμή (π.χ. «ένα post») |
| Additive / semi-additive | Αθροίζεται παντού (ποσό) / όχι σε χρόνο (υπόλοιπο λογαριασμού) |
| Pre-aggregated | Πίνακας που έχει ήδη συναθροιστεί (π.χ. ανά brand/ημέρα) |
| Chasm / fan trap | Λάθη join που πολλαπλασιάζουν γραμμές (§10) |
| Schema linking | Ποιες στήλες/πίνακες αφορούν την ερώτηση |
| Execution accuracy (EX) | Το SQL επιστρέφει το ίδιο αποτέλεσμα με το gold SQL |
| Grounding | Κάθε αριθμός του κειμένου υπάρχει στα δεδομένα |
| Self-consistency | Πολλές απαντήσεις → η πλειοψηφία |
| HITL | Human-in-the-loop: άνθρωπος εγκρίνει/διορθώνει |
| ABSA | Aspect-based sentiment analysis: sentiment ανά πτυχή (τιμή, ποιότητα…) |
| Condition A / B2 | crm_dw με κανονικά ονόματα / με `column_N` + αυτόματο documentation |
| KPI | Βασικός δείκτης (ένα νούμερο) |
