import re
from typing import List
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from graph.state import AgentState
from models.schemas import DocumentationOutput

# --- Existing deterministic checks (unchanged) ---

_SEMANTIC_PATTERN_CHECKS = {
    "email": re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$"),
    "phone": re.compile(r"^[+\d][\d\s\-()]{5,}$"),
    "url": re.compile(r"^https?://"),
    "website": re.compile(r"^https?://"),
}


def _check_sample_consistency(result: DocumentationOutput) -> List[str]:
    """
    Deterministic check (no LLM): for columns whose inferred name or
    description mentions a recognizable concept (email, phone, url),
    verifies that the actual sample values look like that concept.
    """
    issues = []

    for table in result.tables:
        for col in table.columns:
            if not col.sample_values:
                continue

            combined_text = f"{col.inferred_business_name} {col.business_description}".lower()

            for keyword, pattern in _SEMANTIC_PATTERN_CHECKS.items():
                if keyword not in combined_text:
                    continue

                real_samples = [s for s in col.sample_values if not s.startswith("[")]
                if not real_samples:
                    continue

                matching = [s for s in real_samples if pattern.match(s.strip())]
                if not matching:
                    issues.append(
                        f"Table '{table.table_name}', Column '{col.column_name}': "
                        f"description mentions '{keyword}' but none of the sample values "
                        f"({real_samples}) match the expected '{keyword}' format. "
                        f"Re-examine this column's actual data type and samples."
                    )

    return issues


def _check_fk_validity(result: DocumentationOutput, declared_foreign_keys: dict) -> List[str]:
    """
    Deterministic check (no LLM): for every relationship tagged as
    relationship_source="database_fk", verifies it actually corresponds
    to an entry in state["foreign_keys"].
    """
    issues = []

    declared_set = set()
    for table_rels in declared_foreign_keys.values():
        for rel in table_rels:
            declared_set.add((
                rel.get("source_table"),
                rel.get("source_column"),
                rel.get("target_table"),
                rel.get("target_column"),
            ))

    for rel in result.relationships:
        if rel.relationship_source != "database_fk":
            continue

        key = (rel.source_table, rel.source_column, rel.target_table, rel.target_column)
        if key not in declared_set:
            issues.append(
                f"Relationship claims a database foreign key from "
                f"'{rel.source_table}.{rel.source_column}' to "
                f"'{rel.target_table}.{rel.target_column}', but this was not found in the "
                f"actual database foreign key metadata. Either correct the relationship_source "
                f"to 'human_feedback'/'inferred' if it's not a real DB constraint, or remove it "
                f"if it's not supported by any evidence."
            )

    return issues


def _check_schema_completeness(result: DocumentationOutput, profiled_data: dict) -> List[str]:
    """
    Deterministic check (no LLM): verifies that every table AND column present
    in profiled_data also appears in the final DocumentationOutput.

    Two-level check:
      1. Table-level: if an entire table is absent from the output, report it
         as a single high-priority issue (avoids flooding the issue list with
         one entry per missing column when a whole table was dropped).
      2. Column-level: for tables that ARE present, check every column too.
    """
    issues = []

    documented_tables = {table.table_name for table in result.tables}
    documented_columns = {
        (table.table_name, col.column_name)
        for table in result.tables
        for col in table.columns
    }

    for table_name, columns in profiled_data.items():
        if not isinstance(columns, dict):
            continue

        # Level 1 — entire table missing
        if table_name not in documented_tables:
            issues.append(
                f"Table '{table_name}' was found in the live database profile but is "
                f"ENTIRELY MISSING from the final documentation. Document this table "
                f"and ALL of its columns: {list(columns.keys())}."
            )
            continue  # no point checking individual columns if the table itself is absent

        # Level 2 — individual columns missing within a present table
        for col_name in columns.keys():
            if (table_name, col_name) not in documented_columns:
                issues.append(
                    f"Column '{col_name}' in table '{table_name}' was found in the live "
                    f"database profile but is MISSING from the final documentation. "
                    f"Make sure to include every profiled column."
                )

    return issues


# --- NEW: LLM-based grounded plausibility check ---

class ColumnPlausibilityIssue(BaseModel):
    table_name: str = Field(description="The table containing the implausible column")
    column_name: str = Field(description="The column with a plausibility issue")
    issue: str = Field(description="One short sentence explaining the specific contradiction between the data type/samples and the claimed business meaning")


class PlausibilityCheckOutput(BaseModel):
    issues: List[ColumnPlausibilityIssue] = Field(
        default_factory=list,
        description="Only columns where the claimed business meaning genuinely contradicts the data type or sample values. Leave empty if everything is plausible."
    )


def _check_semantic_plausibility(result: DocumentationOutput) -> List[str]:
    """
    LLM-based check, but GROUNDED (not naive self-correction): the model
    is shown ONLY column_name, data_type, sample_values, and the claimed
    inferred_business_name/business_description for each column — nothing
    about which run/sample produced it, and no instruction to "double
    check your own work". This is a fresh, narrow judgment task over
    concrete external facts (the live data type and samples), which is
    the verification pattern shown to actually help (vs. intrinsic
    self-correction, which often doesn't — Huang et al. 2024).

    Catches contradictions the deterministic regex checks can't express,
    e.g. a DECIMAL column with currency-like sample values being labeled
    "Employee Count" (a count should be an integer, not a monetary decimal).
    """
    # Build a flat list of columns to check, skipping ones with no real samples
    # (nothing concrete to verify plausibility against).
    columns_to_check = []
    for table in result.tables:
        for col in table.columns:
            real_samples = [s for s in col.sample_values if not s.startswith("[")]
            if real_samples:
                columns_to_check.append({
                    "table_name": table.table_name,
                    "column_name": col.column_name,
                    "data_type": col.data_type,
                    "sample_values": real_samples,
                    "claimed_name": col.inferred_business_name,
                    "claimed_description": col.business_description,
                })

    if not columns_to_check:
        return []

    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(PlausibilityCheckOutput)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You are a strict data-quality auditor. You will be shown a list of
        database columns, each with: its SQL data type, real sample values taken directly
        from the live database, and a CLAIMED business name/description for that column.

        Your ONLY job: return columns where the claimed business meaning is LOGICALLY
        IMPLAUSIBLE given the data type and sample values. 

        CRITICAL OUTPUT RULE: Only include a column in your output if it has a GENUINE
        CONTRADICTION. If a column is plausible/correct, DO NOT include it in the output
        at all — do not return explanations saying something "is plausible". An empty
        list means everything is fine, which is the expected normal result. Never echo
        back plausible columns.

        Examples of genuine contradictions to flag:
        - Claimed "Employee Count" but column is DECIMAL with values like "50000.00".
        - Claimed "Is Active flag" but column is VARCHAR with values like "Athens".
        - Claimed "Phone Number" but sample values are clearly URLs.

        Do NOT flag columns just because the name is generic or the description is brief."""),
        ("human", "Columns to audit:\n{columns}")
    ])

    chain = prompt | structured_llm
    result_check: PlausibilityCheckOutput = chain.invoke({"columns": str(columns_to_check)})

    issues = []
    for issue in result_check.issues:
        # Defensive: discard any "issue" that is actually confirming plausibility
        # (the model sometimes echoes plausible columns despite instructions).
        if "plausible" in issue.issue.lower() or "is correct" in issue.issue.lower():
            continue
        issues.append(
            f"Table '{issue.table_name}', Column '{issue.column_name}': {issue.issue}"
        )
    return issues


def verifier_node(state: AgentState):
    """
    Verifier Node — deterministic checks only (no LLM calls).

    Design rationale: follows the finding of Huang et al. (2024) and
    Kamoi et al. (2024) that naive LLM self-correction without external
    signal is unreliable and can degrade output quality. All checks here
    are grounded in concrete, programmatically-verifiable facts from the
    live database — not LLM judgment about the LLM's own output.

    Three checks are run:
      1. Sample-data consistency — regex: if a column is named/described
         as "email", "phone", or "url", its sample values must match the
         expected format. Catches type/name contradictions.
      2. FK validity — every relationship tagged relationship_source=
         "database_fk" must correspond to an actual FK constraint in the
         live DB metadata. Prevents hallucinated FK relationships from
         reaching the final documentation.
      3. Schema completeness — every column present in the live DB profile
         must appear in the final output. Catches silent column drops
         caused by LLM output truncation.

    Design decision — LLM plausibility check (see _check_semantic_plausibility
    above): an earlier version of this node also ran an LLM-based check that
    flagged columns whose claimed business meaning contradicted their data type
    and sample values (e.g. a DECIMAL column labeled "Employee Count"). This
    was removed after evaluation: it produced too many false positives on
    valid interpretations (e.g. date_key stored as INT 20180101, IBAN-format
    account numbers) and the signal-to-noise ratio did not justify the
    additional LLM call cost. The function is preserved above for reference.
    The three deterministic checks above proved more reliable for this use case.

    If issues are found, they are returned as verifier_issues and the graph
    routes back to doc_merger for a targeted retry (only affected tables are
    re-processed), up to MAX_VERIFIER_ITERATIONS times.
    """
    structured_output = state.get("structured_output")
    if not structured_output:
        return {"verifier_issues": []}

    result = DocumentationOutput(**structured_output)

    issues = []
    issues.extend(_check_sample_consistency(result))
    issues.extend(_check_fk_validity(result, state.get("foreign_keys", {})))
    issues.extend(_check_schema_completeness(result, state.get("profiled_data", {})))

    if issues:
        print(f"  [verifier] Found {len(issues)} issue(s):")
        for issue in issues:
            print(f"    - {issue}")
    else:
        print("  [verifier] No issues found. Documentation passed all checks.")

    return {"verifier_issues": issues}