import re
from dataclasses import dataclass, field
from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from qa.indexing.semantic_catalog import SemanticCatalog
from qa.indexing.value_index import ValueIndex, ValueMatch
from qa.indexing.join_graph import JoinGraph, JoinStep
from qa.indexing.doc_loader import ColumnDoc


# ---------- Stage 1: Question understanding (LLM structured output) ----------

class QuestionUnderstanding(BaseModel):
    """Structured assessment of a user's natural-language question."""
    is_answerable: bool = Field(
        description="True if the question can plausibly be answered from a database "
                    "containing the described tables/columns. False if it asks for "
                    "something outside the data (opinions, external facts, future predictions)."
    )
    unanswerable_reason: str = Field(
        default="",
        description="If not answerable, a short user-facing explanation why. Empty otherwise."
    )
    complexity: str = Field(
        description="One of: 'simple' (single-table lookup/filter), 'aggregation' "
                    "(GROUP BY / counts / averages), 'multi_hop' (requires joining "
                    "several tables). Drives how much SQL-generation effort to spend."
    )
    is_ambiguous: bool = Field(
        description="True if the question has a genuinely ambiguous term that changes "
                    "the query meaning (e.g. 'revenue' when multiple money columns exist, "
                    "or an unspecified time period that matters). False if clear enough to proceed."
    )
    clarifying_question: str = Field(
        default="",
        description="If ambiguous, a single clarifying question to ask the user. Empty otherwise."
    )


# ---------- Stage 2: Schema linking output ----------

@dataclass
class LinkedSchema:
    """
    The focused, clean context produced by schema linking — the output of
    Stages 1-2 that feeds SQL generation (Stage 3). Contains only the
    relevant tables/columns, matched literal values, and the joins needed
    to connect them.
    """
    understanding: QuestionUnderstanding
    relevant_columns: List[ColumnDoc] = field(default_factory=list)
    value_matches: List[ValueMatch] = field(default_factory=list)
    join_steps: List[JoinStep] = field(default_factory=list)
    relevant_tables: List[str] = field(default_factory=list)
    all_relationships: List = field(default_factory=list)
    table_stats: dict = field(default_factory=dict)  # ← νέο
    # {(table, column): [distinct values]} for categorical columns of the
    # relevant tables, + their business names — see ValueIndex.values_by_column
    categorical_values: dict = field(default_factory=dict)
    categorical_names: dict = field(default_factory=dict)
    # semantic aliasing (06/12, qa/agents/aliasing.py): when set (path of the documentation), the context names tables
    # and columns by their business aliases and the generator writes its SQL in those names
    alias_doc: str = ""

    def aliases(self):
        if not self.alias_doc:
            return None
        from qa.agents.aliasing import get_alias_map
        return get_alias_map(self.alias_doc)

    MAX_VALUES_SHOWN = 40

    def to_prompt_context(self) -> str:
        """
        Renders the linked schema into a compact text block for the SQL
        generator. This is the 'focused context' Opus describes: a handful
        of tables with their real business meanings, matched values, and
        explicit join paths — instead of dumping the entire raw schema.
        """
        lines = []
        A = self.aliases()
        T = A.table if A else (lambda t: t)
        C = A.column if A else (lambda t, c: c)

        lines.append("=== RELEVANT TABLES & COLUMNS ===")
        by_table = {}
        for col in self.relevant_columns:
            by_table.setdefault(col.table_name, []).append(col)
        for table, cols in by_table.items():
            lines.append(f"\nTable: {T(table)}")
            for c in cols:
                desc = f" — {c.business_description}" if c.business_description else ""
                if A:
                    lines.append(f"  - {C(c.table_name, c.column_name)} ({c.data_type}){desc}")
                else:
                    lines.append(f"  - {c.column_name} ({c.data_type}) [{c.business_name}]{desc}")

        if self.value_matches:
            lines.append("\n=== MATCHED LITERAL VALUES (use these exact values in WHERE clauses) ===")
            for m in self.value_matches:
                lines.append(f"  - '{m.matched_value}' is a value of {T(m.table_name)}.{C(m.table_name, m.column_name)}")

        if self.categorical_values:
            lines.append("\n=== CATEGORICAL VALUES (the ONLY values that exist in these columns) ===")
            lines.append("If the question filters on a category, map the user's wording — in any "
                         "language, plural, synonym or abbreviation — to one of these exact values "
                         "(e.g. 'withdrawals' -> a code like 'WD' or a Greek name like 'Ανάληψη "
                         "Μετρητών'; 'Crete' -> 'Κρήτη'). Pick the column whose values actually "
                         "contain the concept (e.g. a region, not a city). Never filter on a value "
                         "that is not listed.")
            for (t, c), vals in sorted(self.categorical_values.items()):
                shown = vals[:self.MAX_VALUES_SHOWN]
                more = f" … (+{len(vals) - len(shown)} more)" if len(vals) > len(shown) else ""
                bname = self.categorical_names.get((t, c), "")
                label = f" [{bname}]" if bname else ""
                lines.append(f"  - {T(t)}.{C(t, c)}{label}: " + ", ".join(f"'{v}'" for v in shown) + more)

        if self.join_steps:
            lines.append("\n=== JOIN PATHS (use these to connect tables) ===")
            for s in self.join_steps:
                lines.append(
                    f"  - JOIN {T(s.target_table)} ON "
                    f"{T(s.source_table)}.{C(s.source_table, s.source_column)} = "
                    f"{T(s.target_table)}.{C(s.target_table, s.target_column)}"
                )

        # Add FK hints for all selected tables — schema-agnostic
        # This ensures the LLM knows about dimension table connections
        # even when the dimension table wasn't selected as "relevant"
        if hasattr(self, 'all_relationships') and self.all_relationships:
            selected_tables = set(by_table.keys())
            fk_hints = []
            for rel in self.all_relationships:
                if rel.source_table in selected_tables:
                    fk_hints.append(
                        f"  - {T(rel.source_table)}.{C(rel.source_table, rel.source_column)} "
                        f"references {T(rel.target_table)}.{C(rel.target_table, rel.target_column)}"
                    )
            if fk_hints:
                lines.append("\n=== FOREIGN KEY REFERENCES ===")
                lines.append("These are all FK connections for the selected tables.")
                lines.append("You MAY JOIN these dimension tables to get human-readable names:")
                lines.extend(fk_hints)

                # Table row counts — helps SQL generator prefer tables with more data
                if self.table_stats:
                    lines.append("\n=== TABLE ROW COUNTS (prefer tables with more rows) ===")
                    selected = {c.table_name for c in self.relevant_columns}
                    for table, count in sorted(self.table_stats.items(), key=lambda x: -x[1]):
                        if table in selected or any(
                            r.source_table == table or r.target_table == table
                            for r in self.all_relationships
                        ):
                            status = "✓ has data" if count > 10 else "⚠ few rows" if count > 0 else "✗ empty"
                            lines.append(f"  {T(table)}: {count} rows  [{status}]")

        return "\n".join(lines)


def _schema_summary(catalog: SemanticCatalog, max_cols_per_table: int = 40) -> str:
    """
    Compact 'table: business names of its columns' listing for the assessment
    step. With table names alone the assessor cannot know whether a concept
    exists (on 18/10 it judged 'ATMs per branch' answerable, and refused
    in-domain vague questions instead of asking for clarification).
    """
    by_table = {}
    for e in catalog.entries:
        by_table.setdefault(e.column.table_name, []).append(
            e.column.business_name or e.column.column_name)
    lines = []
    for t in sorted(by_table):
        names = by_table[t][:max_cols_per_table]
        lines.append(f"- {t}: " + ", ".join(names))
    return "\n".join(lines)


ASSESSMENT_SYSTEM_PROMPT = """You assess natural-language questions posed against a business
        database, BEFORE any SQL is written. You are given the question and the database's
        tables with the business names of their columns. Judge:

        1. is_answerable — False ONLY if:
           (a) it asks for opinions, external/world facts (e.g. a stock price) or predictions, or
           (b) the specific concept/metric it asks about is represented by NO column. Do not
               stretch an unrelated column to fit: a categorical risk profile is not a numeric
               credit score; employees are not ATMs.
           A question that is in-domain but VAGUE (no metric, entity or period specified — e.g.
           "What is the balance?", "How did we do last quarter?", "Show me the best customers")
           IS answerable: mark it is_ambiguous=True instead of refusing.
        2. complexity: 'simple' (one table, filter/lookup), 'aggregation' (counts, sums,
           averages, GROUP BY), or 'multi_hop' (needs joins across several tables).
        3. is_ambiguous — True only when guessing would give a materially different answer:
           - the question is vague as described above, or
           - TWO OR MORE different columns in the listing could each be what the user means
             (e.g. several balance columns: opening / closing / average).
           If only ONE column matches the term (e.g. a single revenue column), it is NOT
           ambiguous — proceed. Most well-formed questions are clear.
        4. clarifying_question — if ambiguous, ONE short question that offers the concrete
           options found in the columns (e.g. "Best by total balance, revenue generated, or
           number of products?").
        5. unanswerable_reason — if not answerable, say which concept is missing."""


def found_values_note(found: str) -> str:
    """The values of the question that exist in the data, for the answerability judgement (wording of 29/11)."""
    return f"\n\nValues of the question found in the data: {found}" if found else ""


LOOKUP_MAX_ROWS = 50


def question_values_note(question: str, catalog, value_index, row_counts: dict = None, matches=None) -> str:
    """
    Values of the question found in the data, as a note for the answerability judgement. Values of small lookup
    tables (fewer than LOOKUP_MAX_ROWS rows, e.g. the six channels) are left out (05/12): there a value is a category
    label, and showing 'ATM is a value of the channel code' made 'How many ATMs does each branch have?' look
    answerable. Values in larger tables (an interaction type on 6,000 interactions, a customer type on 10,000
    customers) stay, which is what the 29/11 change needed. Without row counts every value is shown.
    """
    if matches is None:
        matches = value_index.link_values(mask_attribute_names(question, catalog))
    if row_counts:
        matches = [m for m in matches if row_counts.get(m.table_name, LOOKUP_MAX_ROWS) >= LOOKUP_MAX_ROWS]
    found = "; ".join(sorted({f"'{m.matched_value}' is a value of {m.table_name}.{m.column_name}" for m in matches}))
    return found_values_note(found)


def _assess_question(question: str, available_tables: List[str],
                     schema_summary: str = "") -> QuestionUnderstanding:
    """Stage 1: LLM assessment of answerability, complexity, and ambiguity."""
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(QuestionUnderstanding)

    prompt = ChatPromptTemplate.from_messages([
        ("system", ASSESSMENT_SYSTEM_PROMPT),
        ("human", "Database tables and their columns:\n{schema}\n\nQuestion: {question}")
    ])

    chain = prompt | structured_llm
    schema = schema_summary or ("Available tables: " + ", ".join(available_tables))
    return chain.invoke({"schema": schema, "question": question})


def mask_attribute_names(question: str, catalog: SemanticCatalog) -> str:
    """
    Hides multi-word field names ("Brand Name", "Topic Category") from VALUE linking.
    Otherwise the word 'brand' inside "per Brand Name" matched the category value
    topic_category = 'brand' and the generator added WHERE topic_category = 'brand'
    (P4 runs 22-25/10: retweets counted only for Brand-Image posts, shares = 100%).
    The question itself is unchanged for every other stage.
    """
    names = sorted({(e.column.business_name or "").strip() for e in catalog.entries
                    if len((e.column.business_name or "").split()) >= 2}, key=len, reverse=True)
    masked = question
    for n in names:
        masked = re.sub(rf"(?<!\w){re.escape(n)}(?!\w)", " ", masked, flags=re.I)
    return masked


def explicit_columns(question: str, catalog: SemanticCatalog) -> List[ColumnDoc]:
    """Documented columns written as `table.column` in the question (exact names only)."""
    by_key = {(e.column.table_name.lower(), e.column.column_name.lower()): e.column for e in catalog.entries}
    out = []
    for t, c in re.findall(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\b", question or ""):
        col = by_key.get((t.lower(), c.lower()))
        if col is not None and col not in out:
            out.append(col)
    return out


_FK_STOP = {"key", "id", "code", "the", "of", "a", "an", "and", "number"}


def _words(text: str) -> set:
    out = set()
    for w in re.findall(r"[a-z]+", (text or "").lower()):
        out.add(w)
        if len(w) > 3 and w.endswith("ies"):
            out.add(w[:-3] + "y")
        elif len(w) > 3 and w.endswith("s"):
            out.add(w[:-1])
    return out


def fk_neighbor_columns(question: str, columns: List[ColumnDoc], catalog: SemanticCatalog, relationships) -> List[ColumnDoc]:
    """
    Attributes of the table a retrieved foreign key refers to, when the question names them (29/11, schema with law
    firms: "branches per city" retrieved dim_branch.geography_key and dim_law_firm.city, but not dim_geography.city,
    so the generator joined branches to law firms). One hop, many -> one, documented relationships only; keys and
    identifiers are never added.
    """
    if not relationships:
        return []
    q = _words(question)
    retrieved = {(c.table_name, c.column_name) for c in columns}
    targets = {r.target_table for r in relationships if (r.source_table, r.source_column) in retrieved}
    out = []
    for e in catalog.entries:
        col = e.column
        if col.table_name not in targets or (col.table_name, col.column_name) in retrieved:
            continue
        if re.search(r"(_key|_id)$", col.column_name, re.I) or re.search(r"\b(key|id|identifier)\b", col.business_name or "", re.I):
            continue
        name = _words(col.business_name) - _FK_STOP
        own = name - _words(col.table_name.replace("_", " "))      # 'Product Code' -> nothing beyond 'product'
        if own and name <= q:
            out.append(col)
    return out


def link_schema(
    question: str,
    catalog: SemanticCatalog,
    value_index: ValueIndex,
    join_graph: JoinGraph,
    top_k_columns: int = 15,
    table_stats: dict = None,  # ← νέο
    relationships=None,
    row_counts: dict = None,
    alias_doc: str = "",
) -> LinkedSchema:
    """
    Runs Stages 1-2 end to end:

      Stage 1 — assess the question (answerability / complexity / ambiguity).
      Stage 2 — schema linking:
        a) semantic retrieval of relevant columns from the catalog
        b) value linking of literals in the question
        c) join-path finding to connect the selected tables

    Returns a LinkedSchema. If the question is unanswerable, linking is
    skipped (no point retrieving schema for a question we can't answer).
    """
    available_tables = list({e.column.table_name for e in catalog.entries})
    # Values of the question that exist in the data are shown to the answerability judgement (29/11): "complaints"
    # was declared "not represented by any column" although 'Complaint' is a value of the interaction type.
    value_matches = value_index.link_values(mask_attribute_names(question, catalog))
    summary = _schema_summary(catalog) + question_values_note(question, catalog, value_index, row_counts, value_matches)
    understanding = _assess_question(question, available_tables, summary)

    if not understanding.is_answerable:
        print(f"  [schema_linker] Question deemed not answerable: {understanding.unanswerable_reason}")
        return LinkedSchema(understanding=understanding)

    # Stage 2a: semantic retrieval
    relevant_columns = catalog.search(question, top_k=top_k_columns)

    # Columns the question names explicitly as table.column (e.g. a critic's retry note
    # "Group by dim_channel.channel_name") are always included: semantic retrieval may
    # not rank them, and the generator can only use columns it is shown.
    existing = {(c.table_name, c.column_name) for c in relevant_columns}
    for col in explicit_columns(question, catalog):
        if (col.table_name, col.column_name) not in existing:
            relevant_columns.append(col)
            existing.add((col.table_name, col.column_name))

    for col in fk_neighbor_columns(question, relevant_columns, catalog, relationships):
        relevant_columns.append(col)
        existing.add((col.table_name, col.column_name))

    # Also fold in any columns referenced by value matches, even if semantic
    # search ranked them lower — if a literal matched a column, that column
    # is definitely relevant.
    matched_cols = {(m.table_name, m.column_name) for m in value_matches}

    existing = {(c.table_name, c.column_name) for c in relevant_columns}
    for m in value_matches:
        if (m.table_name, m.column_name) not in existing:
            # Look the column up in the catalog's full column list
            for entry in catalog.entries:
                if (entry.column.table_name == m.table_name
                        and entry.column.column_name == m.column_name):
                    relevant_columns.append(entry.column)
                    existing.add((m.table_name, m.column_name))
                    break

    # Stage 2c: determine which tables are involved, find joins to connect them
    relevant_tables = list({c.table_name for c in relevant_columns})
    join_steps = join_graph.connect_tables(relevant_tables) if len(relevant_tables) > 1 else []
    # Pass all relationships so to_prompt_context can show FK hints
    # Extract FK relationships from join_graph adjacency — schema-agnostic
    all_rels = []
    for source_table, neighbors in join_graph.adjacency.items():
        for neighbor_table, step in neighbors:
            all_rels.append(step)

    # connect_tables may pull in bridge tables not originally selected — make
    # sure their names are reflected in relevant_tables for the SQL generator.
    for step in join_steps:
        for t in (step.source_table, step.target_table):
            if t not in relevant_tables:
                relevant_tables.append(t)

    # Stage 2d: categorical value catalog for the involved tables.
    categorical_values = {}
    categorical_names = {}
    if hasattr(value_index, "values_by_column"):
        categorical_values = value_index.values_by_column(relevant_tables)
        for entry in catalog.entries:
            key = (entry.column.table_name, entry.column.column_name)
            if key in categorical_values:
                categorical_names[key] = entry.column.business_name

    print(f"  [schema_linker] complexity={understanding.complexity}, "
          f"tables={relevant_tables}, "
          f"value_matches={len(value_matches)}, join_steps={len(join_steps)}")

    return LinkedSchema(
        understanding=understanding,
        relevant_columns=relevant_columns,
        value_matches=value_matches,
        join_steps=join_steps,
        relevant_tables=list(relevant_tables),
        all_relationships=all_rels,
        table_stats=table_stats or {},  # ← νέο
        categorical_values=categorical_values,
        categorical_names=categorical_names,
        alias_doc=alias_doc or "",
    )