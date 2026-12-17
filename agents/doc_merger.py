import json
import os
import re
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.types import interrupt
from graph.state import AgentState
from models.schemas import DocumentationOutput, TableDocumentation, ForeignKeyRelationship, ColumnAnalysis
from agents.self_consistency import apply_self_consistency
from core.vector_store import retrieve_relevant_chunks, format_chunks_for_prompt

OUTPUT_DIR = "generated_docs"
MAX_FEEDBACK_ITERATIONS = 3
MAX_VERIFIER_ITERATIONS = 2
SELF_CONSISTENCY_K = 3  # 3 gives a real majority (2/3) while staying fast
RAG_TOP_K = 5
MAX_TABLES_PER_BATCH = 4  # split large clusters into sub-batches of at most this many tables


def _build_prompt(has_verifier_feedback: bool) -> ChatPromptTemplate:
    """
    Builds the prompt template. The verifier-feedback block is included
    ONLY when there actually are verifier issues to address (i.e. on a
    retry pass). Including an empty 'Verifier Issues: None' line on the
    first pass was found to make the model overly cautious, incorrectly
    flagging deterministic columns (timestamps, FKs) as needing feedback.
    """
    system_rules = """You are an Enterprise Data Steward. Merge the Technical Analysis
        with live Database Samples, Foreign Key Relationships, Retrieved Documentation
        Context, and any previous Human Feedback to deduce the business semantics of
        anonymized columns.

        CRITICAL RULES:
        - If a column has NO sample values AND its name is ambiguous (e.g. 'col_1', 'field_x'),
          you MUST set needs_human_feedback=True and write a clear question in feedback_question.
        - A column whose meaning is fully determined by its NAME and TYPE together does NOT
          need feedback, even when it has no sample values. This includes:
            * Timestamps/dates whose name states their purpose: '*_date', 'date_of_*',
              '*_open_date', '*_close_date', '*_effective_date', '*_end_date', 'hire_date',
              'onboarding_date', 'date_of_birth', 'created_at', 'updated_at', etc.
            * SCD (Slowly Changing Dimension) bookkeeping columns: 'scd_effective_date',
              'scd_end_date', 'scd_is_current', 'scd_version' — these are standard data
              warehouse metadata with well-known meanings.
            * Primary/foreign keys: 'id', '*_id', '*_key' on INT/BIGINT columns.
            * Standard numeric business fields whose name is self-explanatory:
              'credit_limit', 'overdraft_limit', 'interest_rate', 'balance', etc.
          Only set needs_human_feedback=True for columns that are GENUINELY ambiguous —
          where the name does not clearly convey the business meaning (e.g. opaque names
          like 'col_5', 'field_x', 'flag_3', or a generic 'amount'/'value'/'code' whose
          specific role is unclear without sample data or documentation).

        SCD COLUMN IDENTIFICATION RULES:
        - Any column named 'scd_effective_date' means: the date from which this version of
          the record became active. Map it to 'scd_effective_date'.
        - Any column named 'scd_end_date' means: the date on which this version of the
          record expired (NULL = still current). Map it to 'scd_end_date'.
        - Any column named 'scd_is_current' means: boolean flag — 1/True = this is the
          current active version of the record. Map it to 'scd_is_current'.
        - Any column named 'scd_version' means: integer version counter, incremented each
          time the record changes (Type 2 SCD). Map it to 'scd_version'.
        - NEVER map scd_* columns to unrelated business concepts such as 'created_at',
          'updated_at', 'is_manager', 'is_deceased', 'role_level', or 'is_locked'.

        FACT TABLE IDENTIFICATION RULES:
        - A table is a FACT TABLE when ALL or nearly all of its non-key columns are either:
          (a) foreign keys pointing to dimension tables (shown as '[FK → dim_X.X_key]'), or
          (b) numeric measures (shown as '[Numeric Range: Min=X, Max=Y]').
        - When you see this pattern, name the entity after the BUSINESS PROCESS the fact
          table records (e.g. 'Transaction', 'Account Balance Snapshot', 'Loan Payment',
          'Campaign Response', 'Customer Interaction', 'Customer Account Relationship').
        - Use the FK targets to infer the business process: FKs to dim_date + dim_account +
          dim_customer + amount measures → 'Transaction fact table'.
        - NEVER name a fact table 'Entity N' or leave entity_name blank.

        PROFILE STATISTICS RULES (use them — they disambiguate similar columns):
        - '[Integer Stats: Min=a, Max=b, Distinct=n]' — the RANGE identifies calendar and
          counter attributes: 1-7 = day of week, 1-31 = day of month, 1-53 = week of year,
          1-12 = month number, 1-4 = quarter, 1-366 = day of year, 4-digit values = year.
          Two columns with identical samples but different ranges are DIFFERENT attributes.
        - '[Date Range: Min=x, Max=y, Distinct=n, Nulls=k/N]':
            * Max = 9999-12-31 (sentinel) → SCD Type 2 end/expiry date (scd_end_date).
            * A date column next to such a sentinel column, with a TINYINT(1) flag and an
              INT counter after them → scd_effective_date, scd_is_current, scd_version.
            * Mostly NULL → optional event date (e.g. close/termination date).
        - '[Numeric Range: Min=X, Max=Y]' on DECIMAL: compare ranges across sibling columns
          (e.g. min_* <= average_* <= max_*) before assigning names; do NOT assign names
          purely by column position.

        PREVIOUSLY RESOLVED TABLES (same schema — use as FK resolution guide):
        The 'Schema Glossary' input below lists tables from the SAME DATABASE that have
        already been documented in earlier batches of this run. When you see a foreign key
        hint like '[FK → table_1.column_1]', look up 'table_1' in the glossary to understand
        what it represents, and use that context to infer the current table's business purpose.
        Example: if the glossary says table_1="Date Dimension" and table_12="Customer Information"
        and table_13="Account Information", then a table with FKs to all three plus decimal
        measures is almost certainly a fact table recording financial transactions or balances.

        - The Retrieved Documentation Context below contains ONLY the supplementary document
          passages judged relevant to the tables/columns in this batch. Use it to resolve
          ambiguous columns wherever it applies.
        - If Human Feedback is provided below, use it to permanently resolve those columns
          and set their needs_human_feedback=False. The Human Feedback may reference columns
          in tables OUTSIDE the current batch — apply it wherever relevant.
        - CRITICAL: You MUST document EVERY SINGLE column present in the Live Database Profiles
          input. Never drop, skip, or omit any column. If the input has 30 columns, your output
          must have all 30 columns. Incomplete output is a critical failure.

        RELATIONSHIP EXTRACTION RULES (for the 'relationships' field):
        - For every entry in Foreign Key Relationships (technical FK constraints from the
          live database), create a ForeignKeyRelationship with relationship_source="database_fk".
        - SEPARATELY, scan the Human Feedback and Retrieved Documentation Context for any
          statement that two columns refer to the SAME real-world entity without a formal FK.
          For each such statement, create an ADDITIONAL ForeignKeyRelationship with
          relationship_source="human_feedback".
        - Always phrase relationship_label consistently as '<Source Entity> <verb phrase>
          <Target Entity>' using inferred business names.
        - CRITICAL for relationship_label: when a FK points to a target table, look up that
          target table in the Schema Glossary to get its real business entity name, then use
          THAT name in the label. Example: if FK is 'table_16.column_6 → table_10.column_1'
          and the glossary says table_10 = "Branch Dimension", the label MUST be something like
          "Account Balance Snapshot references Branch" — NOT a made-up label that ignores the
          glossary. If the target table is NOT in the glossary yet, use a placeholder like
          "references [table_10]" rather than inventing a wrong business name.

        - IMPORTANT: Always return columns in the EXACT SAME ORDER as they appear in the
          Live Database Profiles input. Do not reorder them.
        - Only document the tables present in the Live Database Profiles input below."""

    from agents.db_profiler import privacy_enabled
    if privacy_enabled():   # only in privacy mode, so the prompt of ordinary runs is unchanged
        system_rules += """

        PRIVACY MODE: the platform hid personal data before this prompt. A column profiled
        as '[Personal data hidden by the platform; ...]' holds REAL values (names, e-mails,
        phones, identifiers, addresses). You see only their shape (A or a = a letter, 9 = a
        digit; format prefixes such as country or record codes are kept as they are), their
        counts, their most frequent formats and the type of personal data detected on the
        premises. Name the column after what it holds, using the detected type, the kept
        prefix, the formats, the uniqueness and the neighbouring columns. The hiding is done by
        the platform, not by the database: never name or describe a column as masked, hidden or
        anonymised, and do not copy the hidden-data note into the sample values."""

    if has_verifier_feedback:
        system_rules += """

        VERIFIER ISSUES: The list below contains CONCRETE, CONFIRMED problems found in a
        previous version of this exact output (e.g. a data-type/sample contradiction, a
        fabricated foreign key, or a dropped column). Address EVERY listed issue directly.
        These are the ONLY changes you need to make — do NOT re-flag columns that were
        already correctly resolved; leave correct work untouched."""

        human_msg = """
        Technical DDL Baseline: {tech_analysis}
        Live Database Profiles: {live_data}
        Foreign Key Relationships: {foreign_keys}
        Schema Glossary (already-resolved tables from this run): {schema_glossary}
        Retrieved Documentation Context: {retrieved_docs}
        Latest Human Feedback: {human_feedback}
        Verifier Issues To Fix: {verifier_feedback}
        """
    else:
        human_msg = """
        Technical DDL Baseline: {tech_analysis}
        Live Database Profiles: {live_data}
        Foreign Key Relationships: {foreign_keys}
        Schema Glossary (already-resolved tables from this run): {schema_glossary}
        Retrieved Documentation Context: {retrieved_docs}
        Latest Human Feedback: {human_feedback}
        """

    return ChatPromptTemplate.from_messages([("system", system_rules), ("human", human_msg)])


def _sort_columns_in_output(
    result: DocumentationOutput,
    profiled_data: dict | None = None
) -> DocumentationOutput:
    """
    Orders each table's columns to match the original profiled_data order
    (i.e. the order the db_profiler recorded them, which matches the DDL).
    This prevents positional drift where the LLM emits columns out of order
    and a purely lexicographic / natural sort re-maps names to the wrong
    positions (e.g. table_13's entire schema shifting by one column).

    If profiled_data is not provided (legacy path), falls back to natural /
    numeric sort so 'column_2' < 'column_10'.
    """
    import re as _re

    def _natural_key(col_name: str):
        parts = _re.split(r'(\d+)', col_name)
        return [int(p) if p.isdigit() else p.lower() for p in parts]

    for table in result.tables:
        if profiled_data and table.table_name in profiled_data:
            # Build a position index from the profiled_data key order
            col_order = {
                col_name: idx
                for idx, col_name in enumerate(profiled_data[table.table_name].keys())
            }
            # Columns the LLM invented that aren't in profiled_data get pushed to the end
            table.columns.sort(
                key=lambda c: col_order.get(c.column_name, len(col_order))
            )
        else:
            table.columns.sort(key=lambda c: _natural_key(c.column_name))
    return result


def _split_cluster_into_batches(cluster_tables: list, max_size: int) -> list:
    """
    Splits a large cluster into smaller sub-batches of at most `max_size`
    tables each. In a star schema, FK-connectivity can pull almost every
    table into one giant connected component, which defeats the purpose of
    clustering (keeping each LLM prompt small). This caps the number of
    tables sent to the LLM in any single call, preventing the model from
    running out of output budget and silently dropping tables/columns.
    """
    batches = []
    for i in range(0, len(cluster_tables), max_size):
        batches.append(cluster_tables[i:i + max_size])
    return batches


def _extract_tables_from_verifier_issues(verifier_issues: list) -> set:
    """
    Parses the verifier issue strings to find which tables are actually
    mentioned, so that on a retry we only re-process the affected tables
    instead of re-running the entire schema (a big time/token saving when
    only 1-2 tables out of 20 have issues).

    Issue strings follow patterns like:
      "Table 'dim_customer', Column 'mobile': ..."
      "Column 'iban' in table 'dim_account' was found ..."
      "Relationship claims a database foreign key from 'table_2.col_7' to 'table_1.col_1' ..."
    """
    tables = set()
    for issue in verifier_issues:
        # Pattern A: "Table 'X', Column ..." or "... in table 'X' ..."
        for m in re.finditer(r"[Tt]able '([^']+)'", issue):
            tables.add(m.group(1))
        # Pattern B: relationship issues "from 'table.col' to 'table.col'"
        for m in re.finditer(r"from '([^.']+)\.[^']+' to '([^.']+)\.", issue):
            tables.add(m.group(1))
            tables.add(m.group(2))
    return tables


def _col_business_name(col) -> str:
    """ColumnAnalysis stores the name in `inferred_business_name`."""
    return (getattr(col, "inferred_business_name", None)
            or getattr(col, "business_name", None)
            or col.column_name)


def _parse_ddl_column_types(ddl: str | None) -> dict:
    """{table: {column: 'TYPE(...)'}} parsed from CREATE TABLE statements."""
    import re as _re
    types: dict = {}
    if not ddl:
        return types
    for m in _re.finditer(r"CREATE TABLE\s+`?(\w+)`?\s*\((.*?)\)\s*ENGINE",
                          ddl, flags=_re.S | _re.I):
        tbl, body = m.group(1), m.group(2)
        for line in body.splitlines():
            cm = _re.match(r"\s*`?(\w+)`?\s+([A-Za-z]+(?:\([^)]*\))?)", line)
            if cm and cm.group(1).upper() not in (
                    "CONSTRAINT", "PRIMARY", "KEY", "INDEX", "UNIQUE", "FOREIGN"):
                types.setdefault(tbl, {})[cm.group(1)] = cm.group(2).upper()
    return types


def _ensure_database_fks(
    result: DocumentationOutput,
    foreign_keys: dict,
) -> tuple[DocumentationOutput, list[str]]:
    """
    Database foreign keys are facts, not something the LLM has to reproduce. The LLM copies them into
    'relationships' together with all the columns of a batch, and on fact tables with many keys it sometimes
    leaves some out (the self-consistency vote then keeps only those most drafts repeated). Every declared
    FK between two documented tables that is missing is added here, labelled with the entity names the
    agents already gave the two tables. The Q&A join graph is built from this list, so a missing FK means
    a missing join.

    Returns (result, list of added 'table.column -> table.column' strings).
    """
    entity = {t.table_name.lower(): (t.inferred_business_entity or t.table_name) for t in result.tables}
    have = {(r.source_table.lower(), r.source_column.lower(), r.target_table.lower(), r.target_column.lower())
            for r in result.relationships}
    added: list[str] = []
    for rels in (foreign_keys or {}).values():
        for rel in rels:
            st, sc, tt, tc = (rel.get(k) for k in ("source_table", "source_column", "target_table", "target_column"))
            if not (st and sc and tt and tc) or st.lower() not in entity or tt.lower() not in entity:
                continue
            key = (st.lower(), sc.lower(), tt.lower(), tc.lower())
            if key in have:
                continue
            result.relationships.append(ForeignKeyRelationship(
                source_table=st, source_column=sc, target_table=tt, target_column=tc,
                relationship_label=f"{entity[st.lower()]} references {entity[tt.lower()]}",
                relationship_source="database_fk"))
            have.add(key)
            added.append(f"{st}.{sc} -> {tt}.{tc}")
    return result, added


def _ensure_profile_samples(
    result: DocumentationOutput,
    profiled_data: dict,
) -> tuple[DocumentationOutput, list[str]]:
    """
    Sample values and profile statistics ('[Integer Stats: Min=0, Max=1 ...]', '[FK -> ...]') are facts measured
    by the profiler; the LLM only copies them, and on wide fact tables it sometimes leaves them empty (05/12:
    73 of 244 columns in one run, 3 in the previous one). Every column left without samples gets the profiler's
    values here. Samples the LLM did write are kept.

    Returns (result, list of 'table.column' strings that were filled).
    """
    filled: list[str] = []
    for table in result.tables:
        prof = profiled_data.get(table.table_name)
        if not isinstance(prof, dict):
            continue
        for col in table.columns:
            values = prof.get(col.column_name)
            if not col.sample_values and isinstance(values, list) and values:
                col.sample_values = [str(v) for v in values]
                filled.append(f"{table.table_name}.{col.column_name}")
    return result, filled


_GENERIC_NAME = {"col", "column", "field", "fld", "attr", "attribute", "udf", "user", "defined", "value", "val",
                 "var", "data", "tmp", "misc", "custom", "extra", "flex", "item", "info", "num", "no", "nr", "id"}
UNCONFIRMED = "(Unconfirmed: the column name carries no meaning and the values do not explain it; the agents' " \
              "reading awaits the data steward.)"


def _is_opaque_name(name: str) -> bool:
    """No word in the name that could carry meaning: A15, column_7, ATTR3, UDF_01 (DY_WK or CUST_NO are not opaque)."""
    tokens = [t for t in re.split(r"[^A-Za-z]+", name or "") if t]
    return not [t for t in tokens if len(t) >= 2 and t.lower() not in _GENERIC_NAME]


def _flag_opaque_columns(result: DocumentationOutput) -> tuple[DocumentationOutput, list[str]]:
    """
    Opaque columns always go to the data steward (06/12). On the unseen BIRD bank the agents named the numeric
    columns A4..A16 confidently and wrongly ('Postal Code' for the number of inhabitants) and asked about none of
    them; the same happened with the generic ATTRn fields of the first cryptic schema. A column is sent when its name
    has no meaningful word, its values are not self-explaining text (district names in A2 explain themselves,
    numbers and dates do not) and it is not a key. The agents' reading is kept but marked as unconfirmed, so the
    question pipeline does not treat it as settled; a steward answer (override) clears both.
    """
    keys = {(r.source_table.lower(), r.source_column.lower()) for r in result.relationships} | \
           {(r.target_table.lower(), r.target_column.lower()) for r in result.relationships}
    flagged: list[str] = []
    for t in result.tables:
        for c in t.columns:
            samples = [str(v) for v in (c.sample_values or [])]
            if (t.table_name.lower(), c.column_name.lower()) in keys or any(
                    v.startswith(("[FK", "[System/Surrogate")) for v in samples):
                continue
            if not _is_opaque_name(c.column_name):
                continue
            if any(re.search(r"[A-Za-zΑ-Ωα-ωά-ώ]{2,}", v) for v in samples if not v.startswith("[")):
                continue
            c.needs_human_feedback = True
            if not c.feedback_question:
                c.feedback_question = (f"The name of column '{c.column_name}' in table '{t.table_name}' says nothing about "
                                       f"its meaning and its values are numbers or dates ({', '.join(samples[:3]) or 'no samples'}). "
                                       f"The agents read it as '{c.inferred_business_name}'. What does it represent?")
            if UNCONFIRMED not in (c.business_description or ""):
                c.business_description = f"{c.business_description or ''} {UNCONFIRMED}".strip()
            flagged.append(f"{t.table_name}.{c.column_name}")
    if flagged:
        result.requires_human_feedback = True
    return result, flagged


def _ensure_all_columns(
    result: DocumentationOutput,
    profiled_data: dict,
    ddl_content: str | None = None,
) -> tuple[DocumentationOutput, list[str]]:
    """
    Completeness guard. The documentation MUST contain every column of every
    table. The LLM sometimes silently drops columns (e.g. table_20 lost
    column_12/column_13) or whole tables. Anything missing is added as a
    placeholder with needs_human_feedback=True, so it is surfaced to the user
    as a question instead of disappearing. Columns the LLM invented that do
    not exist in the database are removed.

    Returns (result, list_of_added 'table.column' strings).
    """
    ddl_types = _parse_ddl_column_types(ddl_content)
    by_name = {t.table_name: t for t in result.tables}
    added: list[str] = []

    for table_name, cols in profiled_data.items():
        real_cols = list(cols.keys())
        table = by_name.get(table_name)
        if table is None:
            table = TableDocumentation(
                table_name=table_name,
                inferred_business_entity="Unknown",
                table_description="Not documented by the agents — needs human feedback.",
                columns=[],
            )
            result.tables.append(table)
            by_name[table_name] = table

        # drop hallucinated columns + duplicates (keep first)
        seen, kept = set(), []
        for c in table.columns:
            if c.column_name in cols and c.column_name not in seen:
                kept.append(c)
                seen.add(c.column_name)
        table.columns = kept

        for col_name in real_cols:
            if col_name in seen:
                continue
            samples = [s for s in (cols.get(col_name) or []) if not str(s).startswith("[")]
            sample_txt = f" Sample values: {', '.join(map(str, samples[:3]))}." if samples else ""
            table.columns.append(ColumnAnalysis(
                column_name=col_name,
                inferred_business_name="(unresolved)",
                data_type=ddl_types.get(table_name, {}).get(col_name, "UNKNOWN"),
                sample_values=[str(s) for s in samples[:3]],
                business_description="The agents did not document this column.",
                needs_human_feedback=True,
                feedback_question=(
                    f"What does column '{col_name}' in table '{table_name}' "
                    f"represent?{sample_txt}"
                ),
            ))
            added.append(f"{table_name}.{col_name}")

        # Data types are FACTS from the DDL, never LLM output: overwrite them.
        # (The LLM dropped lengths, and turned DECIMAL(7,4) into VARCHAR, DATE into
        # TINYINT, etc. — 25/244 columns wrong in the B2 run.)
        tbl_types = ddl_types.get(table_name, {})
        for c in table.columns:
            if c.column_name in tbl_types:
                c.data_type = tbl_types[c.column_name]

        # restore DDL/profiler order
        order = {c: i for i, c in enumerate(real_cols)}
        table.columns.sort(key=lambda c: order.get(c.column_name, len(order)))

    if added:
        result.requires_human_feedback = True
    return result, added


def _build_cluster_glossary(completed_tables: list) -> str:
    """
    Builds a mini-glossary from tables that have already been documented in
    this run. Passed into each subsequent batch so the LLM can resolve FK
    references like '[FK → table_1.column_1]' into their real meaning
    (e.g. 'table_1 = Date Dimension; column_1 = date_key').

    This is the key enabler for fact table identification: without it the
    LLM sees only '[FK → table_1.column_1]' and cannot know that table_1
    is the date dimension — and thus cannot identify the fact table's
    business process.

    Each entry explicitly lists the table's PRIMARY KEY column (column_1
    in most anonymised schemas) alongside its business name so the LLM can
    directly match '[FK → table_X.column_1]' to the correct target entity.
    This prevents wrong relationship_labels like "Sales references Sales Rep"
    when the intent was "Account Balance references Branch".

    Only includes tables that have a non-generic entity_name (i.e. not
    'Entity N' or 'Unknown') to avoid polluting the glossary with noise.
    """
    if not completed_tables:
        return "None yet — this is the first batch."

    lines = []
    for t in completed_tables:
        # NOTE: the Pydantic model field is `inferred_business_entity`
        # (TableDocumentation) — reading `entity_name` silently returned None
        # and the glossary degraded to 'table_10 → "table_10"', so the LLM never
        # saw real entity names when labelling FK relationships.
        entity = (getattr(t, "inferred_business_entity", None)
                  or getattr(t, "entity_name", None)
                  or getattr(t, "table_name", "?"))
        # Skip generic/unresolved entries — they add noise, not signal
        if not entity or entity.lower() in ("unknown",) or entity.lower().startswith("entity "):
            continue

        # Always include the first column (typically the PK / FK-target) so that
        # when another table has '[FK → this_table.column_1]', the LLM can look
        # up the target column's business name and build an accurate label.
        cols = t.columns or []
        col_hints = []
        if cols:
            first_col = cols[0]
            bname0 = _col_business_name(first_col)
            col_hints.append(f"{first_col.column_name}={bname0} [PK/target]")

        # Add up to 5 more non-first columns for broader context
        for col in cols[1:6]:
            bname = _col_business_name(col)
            col_hints.append(f"{col.column_name}={bname}")

        col_summary = ", ".join(col_hints) if col_hints else "—"
        lines.append(f"  - {t.table_name} → \"{entity}\" | cols: {col_summary}")

    if not lines:
        return "No resolved tables yet."
    return "\n".join(lines)


def _build_retrieval_query(cluster_tables: list, cluster_profiled_data: dict) -> str:
    """Builds a search query for the vector store out of this batch's table/column names."""
    parts = []
    for table in cluster_tables:
        parts.append(table)
        columns = cluster_profiled_data.get(table, {})
        parts.extend(columns.keys())
    return " ".join(parts)


def _inject_fk_hints_into_profile(
    profiled_data: dict,
    foreign_keys: dict
) -> dict:
    """
    For every column that is a declared FK (known from live DB metadata),
    replace its profile entry — which the db_profiler marks as
    '[System/Surrogate Key - Samples Omitted]' — with a deterministic hint:

        '[FK → target_table.target_column]'

    This stops the LLM from hallucinating a business name for FK columns
    (e.g. calling geography_key "Employee Count") because it now sees the
    concrete relationship instead of an empty/opaque placeholder.

    The original profiled_data dict is NOT mutated; a shallow-copy is returned.
    """
    # Build a quick lookup: (source_table, source_column) → target description
    fk_lookup: dict = {}
    for _src_table, rels in foreign_keys.items():
        for rel in rels:
            src_t = rel.get("source_table")
            src_c = rel.get("source_column")
            tgt_t = rel.get("target_table")
            tgt_c = rel.get("target_column")
            if src_t and src_c and tgt_t and tgt_c:
                fk_lookup[(src_t, src_c)] = f"[FK → {tgt_t}.{tgt_c}]"

    if not fk_lookup:
        return profiled_data  # nothing to inject

    enriched: dict = {}
    for table, columns in profiled_data.items():
        if not isinstance(columns, dict):
            enriched[table] = columns
            continue
        new_cols = {}
        for col_name, samples in columns.items():
            hint = fk_lookup.get((table, col_name))
            if hint:
                new_cols[col_name] = [hint]
            else:
                new_cols[col_name] = samples
        enriched[table] = new_cols

    return enriched


def _run_single_sample(
    technical_analysis: str,
    profiled_data: dict,
    foreign_keys: dict,
    schema_glossary: str,
    retrieved_docs_text: str,
    human_input: str,
    verifier_feedback: str,
    temperature: float
) -> DocumentationOutput:
    """Runs ONE independent LLM call producing a DocumentationOutput for one batch."""
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=temperature)
    structured_llm = llm.with_structured_output(DocumentationOutput)

    has_verifier_feedback = bool(verifier_feedback)
    chain = _build_prompt(has_verifier_feedback) | structured_llm

    invoke_args = {
        "tech_analysis": technical_analysis,
        "live_data": str(profiled_data),
        "foreign_keys": str(foreign_keys) if foreign_keys else "None found",
        "schema_glossary": schema_glossary,
        "retrieved_docs": retrieved_docs_text,
        "human_feedback": human_input or "None provided yet",
    }
    if has_verifier_feedback:
        invoke_args["verifier_feedback"] = verifier_feedback

    result: DocumentationOutput = chain.invoke(invoke_args)
    # Pass profiled_data so columns are ordered by DDL position, not alphabetically
    return _sort_columns_in_output(result, profiled_data=profiled_data)


def _process_batch(
    batch_tables: list,
    technical_analysis: str,
    full_profiled_data: dict,
    full_foreign_keys: dict,
    doc_vector_store: list,
    human_input: str,
    verifier_feedback: str,
    completed_tables: list | None = None
) -> DocumentationOutput:
    """
    Runs the full self-consistency pipeline (K samples + voting) for ONE
    batch of tables (a capped subset of a cluster). Slices the full
    profiled_data/foreign_keys down to just this batch's tables before
    calling the LLM, plus retrieves only the doc chunks relevant to it.

    completed_tables: list of TableDocumentation objects already produced
    in earlier batches of this same run. Used to build the schema glossary
    that helps the LLM resolve FK references and identify fact tables.
    """
    batch_profiled_data = {
        t: full_profiled_data[t] for t in batch_tables if t in full_profiled_data
    }
    batch_foreign_keys = {
        t: full_foreign_keys[t] for t in batch_tables if t in full_foreign_keys
    }

    schema_glossary = _build_cluster_glossary(completed_tables or [])

    query = _build_retrieval_query(batch_tables, batch_profiled_data)
    relevant_chunks = retrieve_relevant_chunks(query=query, store=doc_vector_store or [], top_k=RAG_TOP_K)
    retrieved_docs_text = format_chunks_for_prompt(relevant_chunks)
    print(f"    [RAG] Retrieved {len(relevant_chunks)} relevant doc chunk(s) for {batch_tables}")

    samples = []
    for i in range(SELF_CONSISTENCY_K):
        sample = _run_single_sample(
            technical_analysis=technical_analysis,
            profiled_data=batch_profiled_data,
            foreign_keys=batch_foreign_keys,
            schema_glossary=schema_glossary,
            retrieved_docs_text=retrieved_docs_text,
            human_input=human_input,
            verifier_feedback=verifier_feedback,
            temperature=0.7
        )
        samples.append(sample)
        print(f"    [self-consistency] Sample {i + 1}/{SELF_CONSISTENCY_K} done")

    return apply_self_consistency(samples)


def _synthesize_summary(batch_summaries: list[str]) -> str:
    """
    Synthesizes multiple per-batch summaries into one coherent schema-wide
    summary using a single cheap LLM call. Only invoked when there are
    multiple batches — single-batch outputs use their summary directly.
    """
    if len(batch_summaries) == 1:
        return batch_summaries[0]

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a data documentation editor. You will receive several 
        partial summaries of different table groups from the same database schema.
        Write ONE concise, coherent paragraph (3-5 sentences) that describes the 
        overall purpose and structure of the entire database schema.
        Do NOT list every table. Focus on the business domain, key entities, 
        and how they relate. Write in present tense."""),
        ("human", "Partial summaries to synthesize:\n\n{summaries}")
    ])
    chain = prompt | llm
    response = chain.invoke({"summaries": "\n\n".join(
        f"Batch {i+1}: {s}" for i, s in enumerate(batch_summaries)
    )})
    return response.content.strip()


def _keep_batch_tables(output: DocumentationOutput, batch_tables: list) -> tuple[DocumentationOutput, list[str]]:
    """
    A batch documents only its own tables (06/12). The prompt says so, but on the BIRD financial database a draft
    also documented tables of the next batch; the self-consistency vote by name keeps any table one draft wrote, so
    6 of 8 tables appeared twice with different meanings. Tables outside the batch are dropped here; each is
    documented in its own batch. Relationships are kept (deduplicated when the batches are merged).
    """
    own = {t.lower() for t in batch_tables}
    extra = [t.table_name for t in output.tables if t.table_name.lower() not in own]
    if extra:
        output.tables = [t for t in output.tables if t.table_name.lower() in own]
    return output, extra


def _dedupe_tables_and_relationships(tables: list, relationships: list) -> tuple[list, list]:
    """One entry per table (first kept) and per relationship (source, target) across batches."""
    seen, out_t = set(), []
    for t in tables:
        if t.table_name.lower() not in seen:
            seen.add(t.table_name.lower())
            out_t.append(t)
    keys, out_r = set(), []
    for r in relationships:
        k = (r.source_table.lower(), r.source_column.lower(), r.target_table.lower(), r.target_column.lower())
        if k not in keys:
            keys.add(k)
            out_r.append(r)
    return out_t, out_r


def _merge_batch_outputs(outputs: list) -> DocumentationOutput:
    """Combines the DocumentationOutput from each batch into one schema-wide result."""
    all_tables: list[TableDocumentation] = []
    all_relationships: list[ForeignKeyRelationship] = []
    summaries = []

    for output in outputs:
        all_tables.extend(output.tables)
        all_relationships.extend(output.relationships)
        summaries.append(output.overall_summary)
    all_tables, all_relationships = _dedupe_tables_and_relationships(all_tables, all_relationships)

    combined_summary = _synthesize_summary(summaries)
    requires_feedback = any(o.requires_human_feedback for o in outputs)

    return DocumentationOutput(
        tables=all_tables,
        overall_summary=combined_summary,
        requires_human_feedback=requires_feedback,
        relationships=all_relationships
    )


def doc_merger_agent(state: AgentState):
    """
    Agent 2: Merges technical DDL baseline with live database profiles,
    foreign keys, RAG-retrieved documentation context, human feedback, and
    any verifier-confirmed issues from a previous pass.

    Processing strategy: the Selector groups tables into FK-connected
    clusters, but in star schemas a single cluster can contain almost every
    table. To keep each LLM prompt small (and avoid the model running out of
    output budget and dropping columns), every cluster is further split into
    capped sub-batches of at most MAX_TABLES_PER_BATCH tables. Each batch is
    documented independently via K-sample self-consistency, then all batch
    outputs are merged into one schema-wide DocumentationOutput.

    Verifier integration with TARGETED RETRY: if this call is a re-run
    triggered by the verifier_node finding concrete issues, we only
    re-process the batches that actually contain an affected table (parsed
    from the issue strings). All other tables are preserved unchanged from
    the previous run. This avoids re-running the entire 20-table schema when
    only 1-2 tables have problems — a large time/token saving. The verifier
    issues are passed into the re-processed batches' prompts so the LLM
    directly addresses the confirmed problems.

    The same full human_input is passed to EVERY batch's LLM calls, so
    feedback about a relationship spanning two different batches (e.g.
    "table_1.col_X is the same entity as table_5.col_Y") can still be
    applied, even across the batch boundary.
    """
    iteration = state.get("feedback_iteration") or 0
    human_input = state.get("human_input", "")
    doc_vector_store = state.get("doc_vector_store", [])

    verifier_issues = state.get("verifier_issues") or []
    verifier_feedback = "\n".join(verifier_issues) if verifier_issues else ""

    clusters = state.get("table_clusters")
    if not clusters:
        clusters = [list(state["profiled_data"].keys())]

    # Enrich profiled_data: replace opaque FK placeholders with deterministic
    # '[FK → target_table.target_column]' hints so the LLM never has to guess
    # what a foreign-key column represents.
    enriched_profiled_data = _inject_fk_hints_into_profile(
        state["profiled_data"],
        state.get("foreign_keys", {})
    )

    # Flatten clusters into capped sub-batches so no single LLM call gets an
    # oversized cluster (common in star schemas where everything is connected).
    all_batches = []
    for cluster_tables in clusters:
        all_batches.extend(_split_cluster_into_batches(cluster_tables, MAX_TABLES_PER_BATCH))

    # Decide which batches to (re)process.
    is_verifier_retry = bool(verifier_issues)
    previous_output = state.get("structured_output")

    if is_verifier_retry and previous_output:
        affected_tables = _extract_tables_from_verifier_issues(verifier_issues)

        # Also force-retry any table that is present in profiled_data but was
        # absent from the previous output entirely (silently dropped tables).
        # The verifier flags these as "ENTIRELY MISSING", but even if the issue
        # string parsing misses them we still want them recovered.
        prev_documented = {t["table_name"] for t in previous_output.get("tables", [])}
        silently_missing = {
            t for t in state["profiled_data"] if t not in prev_documented
        }
        if silently_missing:
            print(f"  [doc_merger] Tables missing from previous output (force-retry): "
                  f"{silently_missing}")
            affected_tables |= silently_missing

        print(f"  [doc_merger] Verifier retry — affected tables: "
              f"{affected_tables if affected_tables else 'none parsed'}")

        batches_to_process = [
            b for b in all_batches if any(t in affected_tables for t in b)
        ]
        # Re-enrich for the retry pass too (state["profiled_data"] is unchanged,
        # but enriched_profiled_data already holds the FK hints; reassign to be explicit).
        enriched_profiled_data = _inject_fk_hints_into_profile(
            state["profiled_data"],
            state.get("foreign_keys", {})
        )
        # Safety fallback: if parsing found nothing, reprocess everything.
        if not batches_to_process:
            print("  [doc_merger] Could not map issues to specific batches — reprocessing all.")
            batches_to_process = all_batches
    else:
        batches_to_process = all_batches

    print(f"  [doc_merger] Processing {len(batches_to_process)}/{len(all_batches)} batch(es) "
          f"(<= {MAX_TABLES_PER_BATCH} tables each).")

    # Preserve prior results for tables we're NOT re-processing (retry only).
    if is_verifier_retry and previous_output:
        prev = DocumentationOutput(**previous_output)
        preserved_tables = {t.table_name: t for t in prev.tables}
        preserved_relationships = prev.relationships
        preserved_summary = prev.overall_summary
    else:
        preserved_tables = {}
        preserved_relationships = []
        preserved_summary = ""

    # Sequential processing: each batch gets the accumulated glossary of
    # tables resolved in earlier batches. This lets the LLM resolve FK
    # references like '[FK → table_1.column_1]' into real business meanings,
    # which is critical for identifying fact tables and their business process.
    batch_outputs = []
    completed_tables_so_far = []

    # Seed the glossary with tables already preserved from a previous run
    # (verifier retry path), so the LLM has full context even on a partial retry.
    if is_verifier_retry and previous_output:
        for t in preserved_tables.values():
            completed_tables_so_far.append(t)

    for i, batch_tables in enumerate(batches_to_process, 1):
        print(f"  [doc_merger] Batch {i}/{len(batches_to_process)}: {batch_tables} "
              f"(glossary: {len(completed_tables_so_far)} resolved tables)")
        batch_result = _process_batch(
            batch_tables=batch_tables,
            technical_analysis=state["technical_analysis"],
            full_profiled_data=enriched_profiled_data,
            full_foreign_keys=state.get("foreign_keys", {}),
            doc_vector_store=doc_vector_store,
            human_input=human_input,
            verifier_feedback=verifier_feedback,
            completed_tables=completed_tables_so_far
        )
        batch_result, extra = _keep_batch_tables(batch_result, batch_tables)
        if extra:
            print(f"  [doc_merger] tables outside batch {i} dropped (documented in their own batch): {extra}")
        batch_outputs.append(batch_result)
        # Accumulate resolved tables for next batch's glossary
        completed_tables_so_far.extend(batch_result.tables)

    fresh_result = _merge_batch_outputs(batch_outputs) if batch_outputs else None

    if is_verifier_retry and previous_output:
        # Overlay freshly re-processed tables onto the preserved set.
        if fresh_result:
            for t in fresh_result.tables:
                preserved_tables[t.table_name] = t
            # Merge any newly produced relationships, de-duplicated.
            existing_rel_keys = {
                (r.source_table, r.source_column, r.target_table, r.target_column)
                for r in preserved_relationships
            }
            for r in fresh_result.relationships:
                key = (r.source_table, r.source_column, r.target_table, r.target_column)
                if key not in existing_rel_keys:
                    preserved_relationships.append(r)
                    existing_rel_keys.add(key)

        result = DocumentationOutput(
            tables=list(preserved_tables.values()),
            overall_summary=preserved_summary,
            requires_human_feedback=any(
                col.needs_human_feedback
                for t in preserved_tables.values()
                for col in t.columns
            ),
            relationships=preserved_relationships
        )
    else:
        result = fresh_result

    # Completeness guard: every DB column must appear; unknowns go to the human.
    result, added_cols = _ensure_all_columns(
        result, state["profiled_data"], state.get("ddl_content")
    )
    if added_cols:
        print(f"  [doc_merger] {len(added_cols)} column(s) missing from LLM output "
              f"→ added as needs-feedback: {added_cols}")

    # Declared database FKs the LLM left out of 'relationships' are added deterministically.
    result, added_fks = _ensure_database_fks(result, state.get("foreign_keys", {}))
    if added_fks:
        print(f"  [doc_merger] {len(added_fks)} database FK(s) missing from LLM output → added: {added_fks}")
    # Profiler samples/statistics the LLM left out are copied in deterministically.
    result, filled = _ensure_profile_samples(result, enriched_profiled_data)
    if filled:
        print(f"  [doc_merger] {len(filled)} column(s) without samples in LLM output → profiler values copied")
    # Opaque columns (no meaning in the name, numbers/dates as values) always go to the data steward.
    result, opaque = _flag_opaque_columns(result)
    if opaque:
        print(f"  [doc_merger] {len(opaque)} opaque column(s) sent to the data steward: {opaque}")

    # Persistent data-steward overrides (25/11): answers already given and corrections made by a person survive
    # every regeneration. Answers given in this pass are captured first, then all overrides are applied.
    from core import overrides as _ov
    schema_name = os.path.basename(state["input_file_path"]).split(".")[0] if state.get("input_file_path") else "database"
    doc_dict = result.model_dump()
    captured = _ov.capture_feedback(schema_name, doc_dict, state.get("human_questions") or [], state.get("human_input", ""))
    applied = _ov.apply(doc_dict, _ov.load(schema_name))
    if captured or applied:
        print(f"  [doc_merger] steward overrides: {len(captured)} captured from feedback, {len(applied)} applied")
        result = DocumentationOutput.model_validate(doc_dict)

    questions = []
    for table in result.tables:
        for col in table.columns:
            if col.needs_human_feedback and col.feedback_question:
                questions.append(
                    f"Table '{table.table_name}', Column '{col.column_name}': {col.feedback_question}"
                )

    base_name = os.path.basename(state["input_file_path"]).split(".")[0] \
        if state["input_file_path"] else "database"
    output_path = os.path.join(OUTPUT_DIR, f"{base_name}_documentation.md")
    markdown_content = result.to_markdown()

    os.makedirs(OUTPUT_DIR, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(markdown_content)

    # Also export a structured JSON artifact — this is the machine-readable
    # "contract" that the separate Q&A project consumes (semantic catalog,
    # value hints, and relationships), so it never has to re-parse markdown
    # or re-infer meanings. The .md is for humans; the .json is for machines.
    json_output_path = os.path.join(OUTPUT_DIR, f"{base_name}_documentation.json")
    with open(json_output_path, "w", encoding="utf-8") as f:
        f.write(result.model_dump_json(indent=2))
    print(f"  [doc_merger] Exported structured JSON to {json_output_path}")
    # Best-practice questions for the data steward (25/11): how the data must be analysed, incl. columns that
    # contradict each other in the data. Written next to the documentation; answered with tools/steward.py.
    try:
        from core.steward_questions import generate as _bp
        from core.database import get_db_engine
        with get_db_engine().connect() as _c:
            bp = _bp(json.loads(result.model_dump_json()), _c)
        with open(os.path.join(OUTPUT_DIR, f"{base_name}_steward_questions.json"), "w", encoding="utf-8") as f:
            json.dump(bp, f, ensure_ascii=False, indent=2)
        print(f"  [doc_merger] {len(bp)} best-practice question(s) for the data steward")
    except Exception as e:
        print(f"  [doc_merger] best-practice questions skipped: {e}")

    return {
        "structured_output": result.model_dump(),
        "final_documentation": markdown_content,
        "output_file_path": output_path,
        "requires_human_feedback": result.requires_human_feedback,
        "human_questions": questions,
        "feedback_iteration": iteration
        # Note: verifier_issues is intentionally NOT cleared here —
        # the verifier_node will clear/update it after re-checking.
    }