"""
Builds "Data Intelligence Platform — Business & Architecture Overview v2.docx" from the
user-edited v1 (left untouched): every existing paragraph, table and image is kept as is,
and Part II (why this architecture + the agents of each module + references) is appended
in the same formatting (Times New Roman runs, Heading 1/2, List Paragraph numbering,
Table Grid with a grey header row).

Run from the project root:  python3proj docs/build_overview_v2.py
"""
import copy
from pathlib import Path

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm

SRC = Path("docs/Data Intelligence Platform — Business & Architecture Overview.docx")
OUT = Path("docs/Data Intelligence Platform — Business & Architecture Overview v2.docx")
FONT = "Times New Roman"
BULLET_NUM_ID = "2"          # bullet list definition used in v1
DECIMAL_ABSTRACT = "0"       # numbered list definition used in v1
TEXT_WIDTH_DXA = 9360        # 6.5 in of text width on Letter with 1 in margins

doc = Document(SRC)


def _font(run, bold=False, italic=False):
    run.font.name = FONT
    rpr = run._r.get_or_add_rPr()
    fonts = rpr.find(qn("w:rFonts"))
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(attr), FONT)
    run.bold = bold or None
    run.italic = italic or None


def para(segments, style="Normal"):
    """segments: str, or a list of (text, bold) / (text, bold, italic)."""
    p = doc.add_paragraph(style=style)
    if isinstance(segments, str):
        segments = [(segments, False)]
    for seg in segments:
        text, bold, italic = (seg + (False,))[:3]
        _font(p.add_run(text), bold, italic)
    return p


def heading(text, level):
    p = doc.add_paragraph(style=f"Heading {level}")
    _font(p.add_run(text))
    return p


def _numbering(p, num_id):
    ppr = p._p.get_or_add_pPr()
    num = OxmlElement("w:numPr")
    ilvl = OxmlElement("w:ilvl")
    ilvl.set(qn("w:val"), "0")
    nid = OxmlElement("w:numId")
    nid.set(qn("w:val"), num_id)
    num.append(ilvl)
    num.append(nid)
    ppr.append(num)


def bullet(segments):
    p = para(segments, "List Paragraph")
    _numbering(p, BULLET_NUM_ID)
    return p


def new_numbered_list():
    """A fresh numbering instance of v1's decimal list, restarting at 1."""
    numbering = doc.part.numbering_part.element
    ids = [int(n.get(qn("w:numId"))) for n in numbering.findall(qn("w:num"))]
    num_id = str(max(ids) + 1)
    num = OxmlElement("w:num")
    num.set(qn("w:numId"), num_id)
    absn = OxmlElement("w:abstractNumId")
    absn.set(qn("w:val"), DECIMAL_ABSTRACT)
    num.append(absn)
    over = OxmlElement("w:lvlOverride")
    over.set(qn("w:ilvl"), "0")
    start = OxmlElement("w:startOverride")
    start.set(qn("w:val"), "1")
    over.append(start)
    num.append(over)
    numbering.append(num)
    return num_id


def numbered(items):
    nid = new_numbered_list()
    for seg in items:
        _numbering(para(seg, "List Paragraph"), nid)


def table(headers, rows, widths):
    """widths: relative column widths; header row shaded F2F2F2 like v1's tables."""
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = doc.styles["Table Grid"]
    dxa = [int(TEXT_WIDTH_DXA * w / sum(widths)) for w in widths]
    for r, values in enumerate([headers] + rows):
        for c, value in enumerate(values):
            cell = t.cell(r, c)
            tcpr = cell._tc.get_or_add_tcPr()
            tcw = OxmlElement("w:tcW")
            tcw.set(qn("w:w"), str(dxa[c]))
            tcw.set(qn("w:type"), "dxa")
            tcpr.append(tcw)
            if r == 0:
                shd = OxmlElement("w:shd")
                shd.set(qn("w:val"), "clear")
                shd.set(qn("w:color"), "auto")
                shd.set(qn("w:fill"), "F2F2F2")
                tcpr.append(shd)
            p = cell.paragraphs[0]
            segs = value if isinstance(value, list) else [(value, c == 0 and r > 0)]
            for seg in segs:
                text, bold = seg[0], seg[1]
                _font(p.add_run(text), bold)
    doc.add_paragraph()
    return t


def page_break():
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)


# =============================================================================================
page_break()
heading("Part II — Agent Architecture in Depth", 1)
para("Part I described what the platform does and how its four modules fit together. Part II explains why the "
     "platform is built as a set of specialised, verifiable agents, what alternatives were considered, and what "
     "each agent in each module does.")

# ---------------------------------------------------------------------------------------------
heading("Why this architecture", 2)
para([("Design goal. ", True), ("The platform must work on databases it has never seen, often with anonymised "
      "column names, and it must produce numbers a business can act on. Six design decisions follow from that goal; "
      "each rests on published research or established industry practice.", False)])

para([("Decision 1 — Specialised agents instead of one large prompt. ", True),
      ("A single model call that receives a whole schema and a question degrades as the schema grows: language models "
       "use information buried in long contexts poorly (Liu et al., 2024), and enterprise-scale text-to-SQL remains "
       "hard even for the strongest models (Spider 2.0; Lei et al., 2025). Splitting the task into specialised "
       "agents is the approach behind the best published text-to-SQL systems: DIN-SQL decomposes the problem into "
       "stages (Pourreza & Rafiei, 2023), MAC-SQL uses selector, decomposer and refiner agents (Wang et al., 2025), "
       "and CHASE-SQL combines several candidate generators with a selection agent (Pourreza et al., 2025). Each agent "
       "sees only what it needs, can be tested on its own, and can run on the cheapest model that does its job well.",
       False)])

para([("Decision 2 — A controlled workflow, not fully autonomous agents. ", True),
      ("Autonomous agents that plan their own steps are flexible but hard to predict, audit and debug. When the steps "
       "of a task are known in advance, a predefined workflow of model calls is more reliable and cheaper "
       "(Anthropic, 2024). The platform therefore runs as explicit state graphs (LangGraph): the order of the agents "
       "is fixed in code, every intermediate result can be inspected, a person can be asked a question in the middle "
       "of a run, and a run can resume from a checkpoint. Open-ended reasoning in the ReAct style (Yao et al., 2023) "
       "is used only where it is genuinely needed: to understand what the user is asking for.", False)])

para([("Decision 3 — A generated semantic layer as the foundation. ", True),
      ("Text-to-SQL accuracy depends heavily on knowing what the data means; on the BIRD benchmark, giving models "
       "external knowledge about the data raises execution accuracy substantially (Li et al., 2023). Commercial "
       "semantic layers such as dbt MetricFlow, Cube and Snowflake Cortex Analyst provide this knowledge, but people "
       "must write the business definitions by hand, which takes weeks per database. The platform generates the "
       "semantic layer automatically (Module 1) and lets a data steward correct it. Our own experiment shows how much "
       "depends on it: the same question-answering code scores 95% with readable column names and 51% with "
       "anonymised names and generated documentation, and 74% of that gap traces back to documentation errors.",
       False)])

para([("Decision 4 — Deterministic verification instead of AI self-review. ", True),
      ("Language models do not reliably correct their own reasoning without an external signal (Huang et al., 2024). "
       "The platform therefore relies on signals a program can check: database errors fed back to a repair step "
       "(execution-guided refinement, as in CHASE-SQL), agreement among independently generated queries "
       "(self-consistency; Wang et al., 2023), rule-based detection of join and aggregation traps described in "
       "dimensional modelling (Kimball & Ross, 2013) and in production semantic layers (Snowflake, 2025), and a "
       "grounding check that every number in a sentence exists in the query result. Reflection loops in the style "
       "of Reflexion (Shinn et al., 2023) are used only when such a signal drives them.", False)])

para([("Decision 5 — The AI decides what to show; rules decide how to draw it. ", True),
      ("LLM-based visualisation systems can generate both the analysis and the charts (LIDA, Dibia, 2023; "
       "Data-to-Dashboard, Zhang & Elhamod, 2025). Choosing a chart, however, is a well-studied problem with "
       "established rules: rankings of how accurately people read visual encodings (Cleveland & McGill, 1984), "
       "automatic presentation (Mackinlay et al., 2007) and constraint-based chart recommendation (Draco; Moritz et "
       "al., 2019). NL2Dashboard separates analysis from presentation for the same reason (Wang et al., 2026). The "
       "platform lets the language model plan the questions and write the insights, and uses deterministic rules to "
       "choose each chart, so the same data always receives the same, defensible chart.", False)])

para([("Decision 6 — A local Greek model for language nuance. ", True),
      ("General multilingual models often misread Greek irony and slang. A locally hosted Greek language model "
       "(Krikri; Institute for Language and Speech Processing, Athena Research Center, 2025) detects irony before a "
       "cloud model performs the structured aspect analysis. Running that first step locally also keeps raw posts "
       "on-premise.", False)])

para([("Alternatives considered. ", True),
      ("The table summarises the main alternatives and why the platform does not use them.", False)])
table(["Alternative", "Strength", "Why it was not chosen"], [
    ["One large prompt with the full schema", "Simple to build",
     "Degrades on large or anonymised schemas; no checks; plausible but wrong joins and invented numbers"],
    ["A fine-tuned text-to-SQL model", "Fast and cheap per query",
     "Needs labelled question-SQL pairs for every database; does not transfer to new schemas; must be retrained when a schema changes"],
    ["A commercial BI copilot on a semantic layer", "Mature and integrated",
     "Requires a hand-written semantic model per database; vendor lock-in; little control over how answers are verified"],
    ["A fully autonomous agent framework", "Flexible",
     "Unpredictable execution paths; hard to audit; no guarantee that the checks always run"],
    ["Retrieval over documentation only (RAG)", "Easy to add",
     "Finds relevant text, but does not plan joins or aggregations and does not verify numbers"],
], [3, 2, 5])

# ---------------------------------------------------------------------------------------------
heading("Module 1 agents — Automated database documentation", 2)
para("Seven agents run in a fixed sequence on a state graph. Language models are used where interpretation is "
     "needed; everything that can be computed is computed.")
table(["Agent", "Type", "What it does", "Output"], [
    ["Documentation preprocessor", "Deterministic + embeddings",
     "Reads supporting documents, if any, splits them into passages and indexes them for retrieval", "Searchable context"],
    ["DDL analyzer", "LLM (GPT-4o-mini)",
     "Reads the schema definition: tables, column types, keys and constraints", "Technical baseline"],
    ["Selector", "Deterministic, LLM fallback",
     "Groups related tables into clusters using declared foreign keys; when none are declared, an FK-inference "
     "agent proposes likely relationships", "Table clusters"],
    ["Database profiler", "Deterministic (SQL)",
     "Samples values and measures ranges, distinct counts and date spans for every column", "Data profile"],
    ["Documentation writer", "LLM (GPT-4o-mini), 3 drafts + vote",
     "Writes a business name and description per column, cluster by cluster, from the profile, relationships and "
     "retrieved passages; three independent drafts are reconciled by majority vote", "Draft documentation"],
    ["Verifier", "Deterministic + LLM check",
     "Checks completeness, data types against the schema, foreign-key validity and sample-value consistency; an LLM "
     "flags implausible meanings; failures return to the writer for up to two rounds", "Verified documentation"],
    ["Human feedback gate", "Human in the loop",
     "Pauses so that a data steward can answer the remaining questions; the answers return to the writer",
     "Published documentation"],
], [2.2, 2, 5, 2])
para([("Flow. ", True), ("Preprocessor → DDL analyzer → selector → profiler → writer → verifier, with a loop back "
      "to the writer when the verifier finds issues, then the human feedback gate. The result is one JSON file and "
      "one readable Markdown file per database: the semantic layer.", False)])

# ---------------------------------------------------------------------------------------------
heading("Module 2 agents — Questions to verified answers", 2)
para("An indexing step runs once per version of the documentation; the remaining agents run for every question "
     "on a state graph with three exits: an answer, a refusal or a clarifying question.")
table(["Agent", "Type", "What it does", "Output"], [
    ["Indexer", "Deterministic + embeddings",
     "Embeds the business meaning of every documented column, indexes the values of categorical columns and builds "
     "a join graph from the documented relationships; cached until the documentation changes", "Search indexes"],
    ["Schema linker", "LLM (GPT-4o-mini) + retrieval",
     "Judges whether the question is answerable and unambiguous, retrieves the relevant columns by meaning, matches "
     "literal values and plans the joins", "Focused schema context"],
    ["Clarification gate", "Human in the loop",
     "When the question is ambiguous, asks one clarifying question and resumes with the answer", "Clarified question"],
    ["SQL generator", "LLM (GPT-4o-mini)",
     "Writes three candidate SQL queries under explicit business rules, or marks the question as not answerable",
     "Three SQL candidates"],
    ["SQL lint", "Deterministic",
     "Seven checks before execution: date types, balances that must not be summed, fiscal periods, chasm and fan "
     "traps, documented aggregation rules, monthly trends without years", "Issues for the refiner"],
    ["Refiner and executor", "Deterministic + LLM fixer",
     "Runs each candidate read-only with row and time limits; errors, empty results and lint issues go to a fixer "
     "for up to two attempts", "Executable candidates"],
    ["Candidate selector", "Deterministic",
     "Groups candidates by identical results and keeps the result most of them agree on", "Chosen query and result"],
    ["Answer synthesizer", "LLM (GPT-4o-mini) + grounding check",
     "Writes the answer and verifies that every number in it appears in the result", "Verified answer"],
    ["Unanswerable handler", "Deterministic",
     "Returns a clear refusal when the data cannot answer the question", "Refusal"],
], [2.2, 2, 5, 2])
para([("Flow. ", True), ("Schema linker → (refusal | clarification gate | SQL generator) → lint → refiner and "
      "executor → candidate selector → answer synthesizer. Every question runs in its own thread, so no state leaks "
      "from one question to the next.", False)])

# ---------------------------------------------------------------------------------------------
heading("Module 3 agents — Social intelligence", 2)
para("A three-stage pipeline processes each post; the same entry point accepts synthetic posts today and real "
     "posts later.")
table(["Agent", "Type", "What it does", "Output"], [
    ["Krikri analyzer", "Local LLM (Krikri-8B)",
     "Reads the Greek post and detects irony, sarcasm and slang, with the sentiment the author really means",
     "Irony assessment"],
    ["Aspect analyzer", "LLM (GPT-4o-mini)",
     "Translates the post, extracts each aspect and its opinion words and scores the sentiment per aspect, using the "
     "irony assessment as context", "Structured sentiment"],
    ["Post processor", "Deterministic",
     "Stores the post, its aspect mentions and the daily brand summary in the star schema", "Database rows"],
    ["Synthetic post generator", "LLM (GPT-4o-mini)",
     "Development only: generates realistic Greek posts per brand and topic, including ironic ones", "Posts"],
], [2.2, 2, 5, 2])

# ---------------------------------------------------------------------------------------------
heading("Module 4 agents — Dashboard generation", 2)
para("Language models are used for three things: understanding the request, planning the dashboard and writing "
     "the narrative. Every other step is deterministic, and every chart is answered through Module 2.")
table(["Agent", "Type", "What it does", "Output"], [
    ["Intent planner", "LLM (GPT-4o)",
     "Classifies the request as a question, a chart or a dashboard, and extracts the requested chart type, the "
     "entities of interest and the size", "Intent"],
    ["Context resolver", "LLM (GPT-4o-mini)",
     "Rewrites follow-ups such as \"show me the second chart as a line chart\" into a self-contained request",
     "Self-contained request"],
    ["Semantic model builder", "Deterministic",
     "Derives from the semantic layer which fields are measures, dimensions, dates and keys, how each measure is "
     "aggregated, which dimensions each fact reaches and which fields are empty", "What can be analysed"],
    ["Dashboard planner", "LLM (GPT-4o) + validation",
     "Plans three to four KPIs and three to six charts, each with a purpose, and lists what the data cannot answer; "
     "code then removes unusable fields and duplicates", "Dashboard plan"],
    ["Element runner", "Deterministic orchestration",
     "Sends every KPI and chart through Module 2 in parallel", "Results per element"],
    ["Consistency critic", "Deterministic",
     "Checks that each result answers its question (shares, totals, time axis, dates, empty or flat series, "
     "duplicates, the right field) and retries once with the exact field and join path", "Accepted or flagged result"],
    ["Chart designer", "Deterministic rules",
     "Chooses the chart type from the shape of the data and the purpose, builds the series and formats the values",
     "Chart specification"],
    ["Narrator and grounding critic", "LLM (GPT-4o) + check",
     "Writes a title and insight per element from pre-computed facts; every number is checked and a failing "
     "insight is rewritten once or replaced and flagged", "Verified insight"],
    ["Summary writer", "LLM (GPT-4o) + check",
     "Writes two to three key findings from verified elements only", "Key findings"],
    ["KPI completer", "Deterministic",
     "Fills the KPI strip from verified charts when the plan has too few KPIs", "KPIs"],
], [2.2, 2, 5, 2])
para([("Flow. ", True), ("Intent planner → context resolver → semantic model builder → dashboard planner → element "
      "runner (Module 2 for each element) → consistency critic → chart designer → narrator → summary writer → "
      "interface.", False)])

# ---------------------------------------------------------------------------------------------
heading("References", 2)
REFS = [
    "Anthropic (2024). Building effective agents. Anthropic Engineering.",
    "Cleveland, W. S., & McGill, R. (1984). Graphical perception: Theory, experimentation, and application to the "
    "development of graphical methods. Journal of the American Statistical Association, 79(387), 531–554.",
    "Dibia, V. (2023). LIDA: A tool for automatic generation of grammar-agnostic visualizations and infographics "
    "using large language models. Proceedings of ACL 2023 (System Demonstrations).",
    "Huang, J., Chen, X., Mishra, S., et al. (2024). Large language models cannot self-correct reasoning yet. ICLR 2024.",
    "Institute for Language and Speech Processing, Athena Research Center (2025). Llama-Krikri-8B: an open large "
    "language model for Greek.",
    "Kimball, R., & Ross, M. (2013). The Data Warehouse Toolkit (3rd ed.). Wiley.",
    "Lei, F., Chen, J., Ye, Y., et al. (2025). Spider 2.0: Evaluating language models on real-world enterprise "
    "text-to-SQL workflows. ICLR 2025.",
    "Li, J., Hui, B., Qu, G., et al. (2023). Can LLM already serve as a database interface? A big bench for "
    "large-scale database grounded text-to-SQLs (BIRD). NeurIPS 2023.",
    "Liu, N. F., Lin, K., Hewitt, J., et al. (2024). Lost in the middle: How language models use long contexts. "
    "Transactions of the ACL, 12.",
    "Mackinlay, J., Hanrahan, P., & Stolte, C. (2007). Show Me: Automatic presentation for visual analysis. IEEE "
    "Transactions on Visualization and Computer Graphics, 13(6).",
    "Moritz, D., Wang, C., Nelson, G. L., et al. (2019). Formalizing visualization design knowledge as constraints: "
    "Actionable and extensible models in Draco. IEEE Transactions on Visualization and Computer Graphics, 25(1).",
    "Pourreza, M., & Rafiei, D. (2023). DIN-SQL: Decomposed in-context learning of text-to-SQL with self-correction. "
    "NeurIPS 2023.",
    "Pourreza, M., Li, H., Sun, R., et al. (2025). CHASE-SQL: Multi-path reasoning and preference optimized "
    "candidate selection in text-to-SQL. ICLR 2025.",
    "Shinn, N., Cassano, F., Gopinath, A., et al. (2023). Reflexion: Language agents with verbal reinforcement "
    "learning. NeurIPS 2023.",
    "Snowflake (2025). Cortex Analyst: Preventing join hallucinations and double counting. Snowflake Engineering Blog.",
    "Wang, B., Ren, C., Yang, J., et al. (2025). MAC-SQL: A multi-agent collaborative framework for text-to-SQL. "
    "COLING 2025.",
    "Wang, X., Wei, J., Schuurmans, D., et al. (2023). Self-consistency improves chain of thought reasoning in "
    "language models. ICLR 2023.",
    "Wang, et al. (2026). NL2Dashboard: A lightweight and controllable framework for generating dashboards with "
    "LLMs. arXiv:2601.06126.",
    "Yao, S., Zhao, J., Yu, D., et al. (2023). ReAct: Synergizing reasoning and acting in language models. ICLR 2023.",
    "Zhang, R., & Elhamod, M. (2025). Data-to-Dashboard: Multi-agent LLM framework for insightful visualization in "
    "enterprise analytics. arXiv:2505.23695.",
]
for ref in REFS:
    p = para(ref)
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.75)

doc.save(OUT)
print("Written:", OUT)
