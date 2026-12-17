from dataclasses import dataclass, field
from typing import List, Optional
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate

from qa.agents.sql_generator import SQLCandidate
from qa.agents.schema_linker import LinkedSchema
from qa.agents.sql_executor import execute_sql, ExecutionResult
from qa.agents.sql_lint import lint_sql
from qa.agents.sql_repair import add_missing_group_by, is_group_by_error

# Max fix attempts per candidate before giving up on it. TTL, same idea as
# the verifier loop in project 1.
MAX_FIX_ATTEMPTS = 2

EMPTY_RESULT_FEEDBACK = (
    "The query executed successfully but returned NO ROWS. Check, in this order: "
    "(1) every literal in WHERE exists EXACTLY in the CATEGORICAL VALUES list "
    "(same spelling and language, e.g. 'Κρήτη' not 'Crete', codes like 'WD'); "
    "(2) date filters compare values of the column's own type (integer date keys "
    "like 20260101 vs 'YYYY-MM-DD' strings) — prefer the date dimension's year/quarter/month; "
    "(3) you did not add a filter the question did not ask for; "
    "(4) the joins follow the listed join paths. Keep the meaning of the question unchanged."
)


def _schema_metadata(linked: LinkedSchema):
    """
    All documented columns + relationships for the linter. Prefers the full
    documentation (index bundle); falls back to the linked columns. Imported
    lazily because qa_workflow imports this module.
    """
    try:
        from qa.graph.qa_workflow import get_index_bundle
        doc = get_index_bundle().doc
        return doc.columns, doc.relationships
    except Exception:
        return linked.relevant_columns, linked.all_relationships


class FixedSQL(BaseModel):
    """Structured output from the LLM query-fixer."""
    reasoning: str = Field(description="What was wrong and how it was fixed")
    sql: str = Field(description="The corrected SQL SELECT query, no fences, no trailing semicolon")


@dataclass
class RefinedCandidate:
    """A candidate after execution + optional fixing."""
    sql: str
    strategy: str
    result: ExecutionResult
    fix_attempts: int = 0
    fix_history: List[str] = field(default_factory=list)

    @property
    def is_executable(self) -> bool:
        return self.result.success


def _fix_sql(
    question: str,
    linked: LinkedSchema,
    broken_sql: str,
    error_message: str,
) -> FixedSQL:
    """
    Asks an LLM to fix a failing query, given the DB's error message. This
    is grounded correction (external, checkable signal = the execution
    error), NOT naive self-review — the same principle as the documentation
    verifier. CHASE-SQL shows removing this query-fixer drops accuracy.
    """
    llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)
    structured_llm = llm.with_structured_output(FixedSQL)

    prompt = ChatPromptTemplate.from_messages([
        ("system", """You fix broken MySQL SELECT queries. You are given the original
        question, the focused schema context (valid tables/columns/joins), the failing SQL,
        and the exact database error message. Produce a corrected read-only SELECT query.

        RULES:
        - Fix the specific problem indicated by the error (unknown column, bad join, syntax,
          wrong function usage, wrong data type or wrong measure, etc.).
        - If the CATEGORICAL VALUES section lists the values of a column, use those exact values.
        - Use ONLY tables/columns from the provided context. If the error is an unknown
          column, find the correct column in the context.
        - Keep it a single read-only SELECT. No semicolon, no markdown fences."""),
        ("human", """Question: {question}

Focused schema context:
{context}

Failing SQL:
{broken_sql}

Database error:
{error}

Provide the corrected SQL.""")
    ])

    chain = prompt | structured_llm
    return chain.invoke({
        "question": question,
        "context": linked.to_prompt_context(),
        "broken_sql": broken_sql,
        "error": error_message,
    })


def refine_candidate(
    question: str,
    linked: LinkedSchema,
    candidate: SQLCandidate,
) -> RefinedCandidate:
    """
    Executes one candidate; if it fails OR returns empty results,
    iteratively fixes it using the DB error message or empty result
    feedback, up to MAX_FIX_ATTEMPTS.
    """
    # semantic aliasing (06/12): the generator and the fixer speak business aliases; lint, execution and the
    # returned SQL use the physical names
    A = linked.aliases() if hasattr(linked, "aliases") else None
    to_physical = A.to_physical if A else (lambda q: q)
    to_alias = A.to_alias if A else (lambda q: q)
    msg = A.text_to_alias if A else (lambda m: m)
    current_sql = to_physical(candidate.sql)
    fix_history = []

    columns, relationships = _schema_metadata(linked)

    for attempt in range(MAX_FIX_ATTEMPTS + 1):
        # Deterministic semantic checks before running the query (sql_lint.py).
        # On the last attempt the query runs as it is.
        if attempt < MAX_FIX_ATTEMPTS:
            issues = lint_sql(current_sql, question, columns, relationships)
            if issues:
                for i in issues:
                    print(f"    [refiner] Candidate ({candidate.strategy}) lint: {i[:90]}")
                fix_history.append("lint: " + " | ".join(issues))
                fixed = _fix_sql(question, linked, to_alias(current_sql),
                                 msg("The query is valid SQL but semantically wrong:\n- " + "\n- ".join(issues)))
                current_sql = to_physical(fixed.sql.strip())
                continue

        result = execute_sql(current_sql)
        if not result.success and is_group_by_error(result.error):
            # MySQL 1055 (07/12): the missing GROUP BY expressions are added deterministically, without an LLM attempt
            repaired = add_missing_group_by(current_sql)
            if repaired:
                fixed_result = execute_sql(repaired)
                if fixed_result.success:
                    print(f"    [refiner] Candidate ({candidate.strategy}) GROUP BY completed (MySQL 1055)")
                    fix_history.append("group by completed (MySQL 1055)")
                    current_sql, result = repaired, fixed_result

        if result.success and not result.is_empty():
            return RefinedCandidate(
                sql=current_sql,
                strategy=candidate.strategy,
                result=result,
                fix_attempts=attempt,
                fix_history=fix_history,
            )

        # Empty result — ask the fixer to re-check filters
        if result.success and result.is_empty() and attempt < MAX_FIX_ATTEMPTS:
            print(f"    [refiner] Candidate ({candidate.strategy}) returned "
                  f"empty result (attempt {attempt + 1}), trying alternative...")
            fix_history.append("empty result")
            fixed = _fix_sql(question, linked, to_alias(current_sql), EMPTY_RESULT_FEEDBACK)
            current_sql = to_physical(fixed.sql.strip())
            continue

        # SQL error — try to fix
        if not result.success and attempt < MAX_FIX_ATTEMPTS:
            print(f"    [refiner] Candidate ({candidate.strategy}) failed "
                  f"(attempt {attempt + 1}): {result.error[:70]}")
            fix_history.append(result.error or "unknown error")
            fixed = _fix_sql(question, linked, to_alias(current_sql), msg(result.error or ""))
            current_sql = to_physical(fixed.sql.strip())
            continue

        # Out of attempts
        if result.is_empty():
            print(f"    [refiner] Candidate ({candidate.strategy}) still empty "
                  f"after {MAX_FIX_ATTEMPTS} attempts.")
        else:
            print(f"    [refiner] Candidate ({candidate.strategy}) unfixable after "
                  f"{MAX_FIX_ATTEMPTS} attempts.")

        return RefinedCandidate(
            sql=current_sql,
            strategy=candidate.strategy,
            result=result,
            fix_attempts=attempt,
            fix_history=fix_history,
        )

    return RefinedCandidate(sql=current_sql, strategy=candidate.strategy, result=result)


def refine_all_candidates(
    question: str,
    linked: LinkedSchema,
    candidates: List[SQLCandidate],
) -> List[RefinedCandidate]:
    """
    Runs execution-guided refinement on every candidate. Returns all refined
    candidates (both executable and not) — the selection stage will pick the
    best executable one.
    """
    # Identical SQL (common: the three samples often agree word for word) is executed and repaired once and
    # the outcome is shared, so the selection vote is unchanged; distinct candidates run in parallel.
    import copy
    import re
    from concurrent.futures import ThreadPoolExecutor
    norm = lambda q: re.sub(r"\s+", " ", (q or "").strip().rstrip(";")).lower()
    unique = {}
    for c in candidates:
        unique.setdefault(norm(c.sql), c)
    with ThreadPoolExecutor(max_workers=max(1, len(unique))) as pool:
        done = dict(zip(unique, pool.map(lambda c: refine_candidate(question, linked, c), unique.values())))
    refined, used = [], set()
    for c in candidates:
        k = norm(c.sql)
        refined.append(done[k] if k not in used else copy.copy(done[k]))
        used.add(k)
    if len(unique) < len(candidates):
        print(f"  [refiner] {len(candidates) - len(unique)} duplicate candidate(s) reused, not re-executed.")

    executable = [r for r in refined if r.is_executable]
    print(f"  [refiner] {len(executable)}/{len(refined)} candidate(s) executable "
          f"after refinement.")
    return refined